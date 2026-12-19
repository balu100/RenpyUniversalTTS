import contextlib
import io
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import check_config, probe_server


ROOT = Path(__file__).resolve().parents[1]


def load_config(name):
    return json.loads((ROOT / "configs" / name).read_text(encoding="utf-8"))


class MockResponse(io.BytesIO):
    status = 200

    def __init__(self, data, **headers):
        super().__init__(data)
        self.headers = headers


class ConfigTests(unittest.TestCase):
    def test_all_shipped_configs_validate_and_build_requests(self):
        paths = [ROOT / "renpy_universal_tts_config.json", *sorted((ROOT / "configs").glob("*.json"))]
        for path in paths:
            data = json.loads(path.read_text(encoding="utf-8"))
            namespace = check_config.runtime_namespace(data)
            self.assertEqual(namespace["universal_tts_validate_config"](data), [], path)
            speakers = data.get("voices", data.get("chatterbox", {}).get("profiles", {}))
            for speaker in (None, "(unmapped)", *speakers):
                with self.subTest(path=path.name, speaker=speaker):
                    payload, url, _ = namespace["universal_tts_request_payload"]("Test speech", speaker)
                    self.assertTrue(url.startswith("http"))
                    self.assertEqual(payload.get("input", payload.get("text")), "Test speech")
                    if "voice_mode" in payload:
                        self.assertEqual("reference_audio_filename" in payload, payload["voice_mode"] == "clone")
                        self.assertEqual("predefined_voice_id" in payload, payload["voice_mode"] == "predefined")

    def test_stock_chatterbox_presets_use_stock_url_and_wav(self):
        for filename, reference_key, voice in (
            ("chatterbox_predefined_wav.json", "predefined_voice_id", "Emily.wav"),
            ("chatterbox_clone_wav.json", "reference_audio_filename", "Gianna.wav"),
        ):
            with self.subTest(filename=filename):
                data = load_config(filename)
                namespace = check_config.runtime_namespace(data)
                payload, url, _ = namespace["universal_tts_request_payload"]("Test speech", None)
                self.assertEqual(url, "http://127.0.0.1:8004/tts")
                self.assertEqual(payload["output_format"], "wav")
                self.assertIs(payload["stream"], True)
                self.assertEqual(payload[reference_key], voice)

    def test_extras_cannot_bypass_type_validation(self):
        data = load_config("kokoro.json")
        data["openai"]["extra_body"] = {"stream": "no", "stream_format": " SSE "}
        data["voices"]["Bob"] = {"extra_body": {"speed": "very fast"}}
        errors = check_config.runtime_validator()(data)
        self.assertIn("openai.extra_body.stream must be true or false", errors)
        self.assertTrue(any("openai.extra_body.stream_format" in error for error in errors))
        self.assertTrue(any("voices.Bob.extra_body.speed" in error for error in errors))

    def test_well_typed_overrides_keep_their_precedence(self):
        data = load_config("kokoro.json")
        data["openai"]["extra_body"] = {"stream": False, "speed": 0.9, "seed": 42}
        data["voices"]["Bob"] = {"extra_body": {"speed": 1.2}}
        namespace = check_config.runtime_namespace(data)
        self.assertEqual(namespace["universal_tts_validate_config"](data), [])
        payload, _, _ = namespace["universal_tts_request_payload"]("Test speech", "Bob")
        self.assertEqual((payload["stream"], payload["speed"], payload["seed"]), (False, 1.2, 42))


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config("kokoro.json")

    def probe(self, body, **headers):
        with patch("urllib.request.urlopen", return_value=MockResponse(body, **headers)):
            return probe_server.probe(self.config, "Test speech")

    def test_rejects_text_without_reading_response_body(self):
        for mime in ("text/html", "text/event-stream; charset=utf-8", "application/problem+JSON",
                     "application/xml", "application/json"):
            with self.subTest(mime=mime):
                response = MockResponse(b"not audio", **{"Content-Type": mime})
                with patch.object(response, "read", wraps=response.read) as read:
                    with patch("urllib.request.urlopen", return_value=response):
                        with self.assertRaisesRegex(ValueError, "Expected audio"):
                            probe_server.probe(self.config, "Test speech")
                    read.assert_not_called()

    def test_uses_reported_pcm_rate_and_supports_generic_binary(self):
        for mime in ("audio/pcm; charset=binary", "application/octet-stream", ""):
            with self.subTest(mime=mime):
                result = self.probe(bytes(48_000), **{"Content-Type": mime, "X-Sample-Rate": "48000",
                                                    "X-Sample-Format": "s16le"})
                self.assertEqual(result["audio_bytes"], 48_000)
                self.assertEqual(result["audio_seconds"], 0.5)
                self.assertIn("client_rtf", result)

    def test_no_pcm_estimate_for_different_sample_format(self):
        result = self.probe(bytes(12), **{"Content-Type": "audio/pcm", "X-Sample-Format": "s24le"})
        self.assertNotIn("audio_seconds", result)
        self.assertNotIn("client_rtf", result)

    def test_rejects_bad_sample_rates(self):
        for rate in ("", "0", "-1", "nan", "inf", "1.5", "2147483648"):
            with self.subTest(rate=rate):
                with self.assertRaisesRegex(ValueError, "X-Sample-Rate"):
                    self.probe(bytes(2), **{"Content-Type": "audio/pcm", "X-Sample-Rate": rate})

    def test_rejects_empty_and_incomplete_pcm(self):
        with self.assertRaisesRegex(ValueError, "empty audio"):
            self.probe(b"", **{"Content-Type": "audio/pcm"})
        with self.assertRaisesRegex(ValueError, "Incomplete .* PCM sample"):
            self.probe(bytes(1), **{"Content-Type": "audio/pcm"})

    def test_cli_rejects_voice_override_for_native_chatterbox(self):
        argv = ["probe_server.py", str(ROOT / "configs/chatterbox_predefined_wav.json"),
                "--voice", "some_voice.wav", "--speaker", "Bob"]
        with patch.object(sys, "argv", argv), patch("urllib.request.urlopen") as request:
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(probe_server.main(), 1)
            self.assertIn("--voice is only for OpenAI-compatible requests", out.getvalue())
            request.assert_not_called()

    def test_cli_applies_openai_voice_override(self):
        argv = ["probe_server.py", str(ROOT / "configs/breeze.json"), "--voice", "test_voice",
                "--speaker", "ExampleName2"]
        response = MockResponse(bytes(2), **{"Content-Type": "audio/pcm"})
        with patch.object(sys, "argv", argv), patch("urllib.request.urlopen", return_value=response) as request:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(probe_server.main(), 0)
            payload = json.loads(request.call_args.args[0].data)
        self.assertEqual(payload["voice"], "test_voice")
        self.assertEqual(payload["cfg_scale"], 2.5)
        self.assertIn("instructions", payload)


if __name__ == "__main__":
    unittest.main()
