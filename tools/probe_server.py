"""Make one speech request from a config and report first-byte streaming timing."""

import argparse
import http.client
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

try:
    from .check_config import runtime_namespace
except ImportError:
    from check_config import runtime_namespace


def _positive_integer(value, name):
    try:
        integer = int(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{name} must be a positive integer") from None
    if not 0 < integer <= 2**31 - 1:
        raise ValueError(f"{name} is outside the positive 32-bit integer range")
    return integer


def _override_openai_voice(data, voice, speaker):
    if not isinstance(data, dict):
        raise ValueError("config must be a JSON object")
    namespace = runtime_namespace(data)
    request_type = namespace["universal_tts_request_type"]()
    if request_type in ("chatterbox", "chatterbox_tts", "tts"):
        raise ValueError("--voice is only for OpenAI-compatible requests; for Chatterbox, set the voice in the config")
    if speaker is None:
        data["default_voice"] = voice
        return
    voices = data.setdefault("voices", {})
    if not isinstance(voices, dict):
        raise ValueError("voices must be a JSON object")
    profile = namespace["universal_tts_lookup_by_speaker"](voices, speaker)
    if speaker not in voices:
        speaker = next((name for name in voices if namespace["universal_tts_clean_text"](name) == speaker), speaker)
    profile = dict(profile) if isinstance(profile, dict) else {}
    profile["voice"] = voice
    voices[speaker] = profile


def probe(data, text, speaker=None):
    namespace = runtime_namespace(data)
    errors = namespace["universal_tts_validate_config"](data)
    if errors:
        raise ValueError("; ".join(errors))
    payload, url, _ = namespace["universal_tts_request_payload"](text, speaker)
    request = urllib.request.Request(url, data=json.dumps(payload, ensure_ascii=True).encode("ascii"),
                                     headers={"Content-Type": "application/json"}, method="POST")
    started = time.perf_counter()
    with urllib.request.urlopen(request, timeout=data.get("network", {}).get("request_timeout", 120)) as response:
        content_type = response.headers.get("Content-Type", "")
        mime_type = content_type.partition(";")[0].strip().lower()
        if (mime_type.startswith("text/") or
                mime_type in ("application/json", "application/xml", "application/xhtml+xml") or
                mime_type.endswith(("+json", "+xml"))):
            raise ValueError(f"Expected audio, got Content-Type {content_type or '(missing)'}")
        sample_rate = response.headers.get("X-Sample-Rate")
        rate = _positive_integer(sample_rate, "X-Sample-Rate") if sample_rate is not None else None
        sample_format = response.headers.get("X-Sample-Format")
        if sample_format is not None and not sample_format.strip():
            raise ValueError("X-Sample-Format must not be empty")
        first = response.read(1)
        first_at = time.perf_counter()
        if not first:
            raise ValueError("Server returned empty audio")
        audio = first + response.read()
        finished = time.perf_counter()
        result = {"http_status": response.status, "content_type": content_type,
                  "first_audio_byte_ms": round((first_at - started) * 1000, 1),
                  "total_response_ms": round((finished - started) * 1000, 1), "audio_bytes": len(audio),
                  "x_sample_rate": sample_rate, "x_sample_format": sample_format}
    if payload.get("response_format", payload.get("output_format")) == "pcm":
        settings = data.get("audio", {})
        effective_format = sample_format or settings.get("sample_format", "s16le")
        if effective_format.strip().lower() == "s16le" and settings.get("channel_layout", "mono") == "mono":
            rate = rate if rate is not None else _positive_integer(settings.get("sample_rate", 24000), "audio.sample_rate")
            if len(audio) % 2:
                raise ValueError("Incomplete 16-bit mono PCM sample")
            duration = len(audio) / (2 * rate)
            result["audio_seconds"] = round(duration, 3)
            result["client_rtf"] = round((finished - started) / duration, 3)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("--voice", help="Override an OpenAI-compatible voice ID in memory, without editing the config")
    parser.add_argument("--speaker")
    parser.add_argument("--text", default="Hello. This is a short streaming test.")
    args = parser.parse_args()
    try:
        data = json.loads(args.config.read_text(encoding="utf-8-sig"))
        if args.voice:
            _override_openai_voice(data, args.voice, args.speaker)
        result = probe(data, args.text, args.speaker)
    except (OSError, ValueError, http.client.HTTPException, urllib.error.URLError) as exc:
        print("Probe failed: %s" % exc)
        return 1
    print(json.dumps(result, indent=2))
    print("First byte is not audible onset; this check does not measure cloning quality.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
