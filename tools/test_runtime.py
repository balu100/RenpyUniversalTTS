"""Offline Ren'Py-hook regressions and loopback curl streaming, no TTS backend."""
import ast
import json
import re
import shutil
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]


def runtime():
    source = (ROOT / "renpy_universal_tts.rpy").read_text(encoding="utf-8")
    block = re.search(r"^init 999 python:\n(.*?)(?=^init 2000 python:)", source, re.M | re.S)
    statements = ast.parse(textwrap.dedent(block.group(1)))
    # Full module init except disk-based config startup and its summary; stubs
    # stand in for Ren'Py's native handler and main-thread event queue.
    fixture = json.loads((ROOT / "configs" / "kokoro.json").read_text())
    events, logs, native, ui = [], [], [], []
    cfg = SimpleNamespace(tts_function=native.append, interact_callbacks=[], periodic_callbacks=[],
                          quit_callbacks=[], gamedir=None, basedir=None)
    renpy = SimpleNamespace(log=logs.append, invoke_in_main_thread=lambda fn, state: events.append((fn, state)),
                            game=SimpleNamespace(preferences=SimpleNamespace(self_voicing=True)),
                            show_screen=lambda *a, **k: ui.append(("show", k["message"])),
                            hide_screen=lambda *a: ui.append(("hide", None)), restart_interaction=lambda: None,
                            invoke_in_thread=lambda fn, state: threading.Thread(target=fn, args=(state,), daemon=True).start())
    skipped = {"universal_tts_load_config", "universal_tts_debug"}
    body = [node for node in statements.body if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Name) and node.value.func.id in skipped)
            and not (isinstance(node, ast.FunctionDef) and node.name == "universal_tts_debug")]
    # Set fixture config before the hook installers, but after their globals.
    for i, node in enumerate(body):
        if isinstance(node, ast.ClassDef) and node.name == "UniversalTTSState":
            break
    body.insert(i, ast.parse("UNIVERSAL_TTS_CONFIG = fixture").body[0])
    namespace = {"config": cfg, "renpy": renpy, "fixture": fixture, "universal_tts_debug": logs.append}
    exec(compile(ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])), "universal_tts", "exec"), namespace)
    return namespace, cfg, renpy, events, logs, native, ui


class HookTests(unittest.TestCase):
    def setUp(self):
        self.ns, self.cfg, self.renpy, self.events, self.logs, self.native, self.ui = runtime()
        self.state = self.ns["_universal_tts_state"]

    def tearDown(self):
        self.ns["universal_tts_shutdown"]()

    def queue_result(self, text, failure, fallback=True):
        self.state.active_id += 1
        self.ns["universal_tts_publish_result"](self.state, self.state.active_id, text, (failure, fallback))

    def drain(self):
        while self.events:
            fn, state = self.events.pop(0)
            fn(state)

    def test_legacy_exit_registers_once_and_targets_current_handler(self):
        import atexit
        from unittest.mock import patch
        del self.cfg.quit_callbacks
        self.renpy.session = {}
        events = []
        with patch.object(atexit, "register", side_effect=events.append):
            self.ns["universal_tts_register_shutdown"]()
            self.ns["universal_tts_register_shutdown"]()
        self.assertEqual(len(events), 1)
        events[0]()
        self.assertTrue(self.state.shutdown)

    def test_native_modes_are_forwarded_unchanged(self):
        for mode in ("clipboard", "debug", "screenreader", False):
            self.renpy.game.preferences.self_voicing = mode
            self.cfg.tts_function("Original " + str(mode))
        self.assertEqual(self.native, ["Original clipboard", "Original debug", "Original screenreader", "Original False"])

    def test_fallback_once_per_outage_and_reset(self):
        self.queue_result("Original text!", "Server offline.")
        self.drain()
        self.queue_result("Next line.", "Server offline.")
        self.drain()
        self.assertEqual(self.native, ["Server offline. Using built-in speech. Original text!", "Next line."])
        self.assertEqual([x[0] for x in self.ui], ["show"])
        self.queue_result("Recovered", None, False)
        self.drain()
        self.queue_result("Again", "Server busy.")
        self.drain()
        self.assertEqual(self.native[-1], "Server busy. Using built-in speech. Again")
        self.assertEqual([x[0] for x in self.ui], ["show", "hide", "show"])

    def test_after_player_start_does_not_repeat_and_old_results_do_not_play(self):
        self.queue_result("Already playing", "Stream ended.", False)
        self.drain()
        self.queue_result("Stale text", "Server offline.")
        self.state.active_id += 1
        self.drain()
        self.assertEqual(self.native, [])
        self.assertEqual([event[0] for event in self.ui], ["show"])

    def test_advancing_retries_and_stops_native_then_shutdown_stops_worker(self):
        def simulate(state, text, speaker, request_id):
            calls.append(text)
            return ("Server offline.", True) if len(calls) == 1 else (None, False)
        calls = []
        self.ns["universal_tts_stream_to_ffplay"] = simulate
        def wait_event():
            until = time.monotonic() + 2
            while not self.events and time.monotonic() < until:
                time.sleep(0.01)
            self.assertTrue(self.events)
        self.cfg.tts_function("secret line")
        wait_event()
        self.drain()
        self.cfg.tts_function("next")
        self.assertEqual(self.native[-1], "")
        wait_event()
        self.drain()
        self.assertEqual(calls, ["secret line", "next"])
        self.assertNotIn("secret line", "\n".join(self.logs))
        self.ns["universal_tts_shutdown"]()
        self.assertTrue(self.state.worker_stopped.is_set())


class Fixture(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/wrong-format":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(b"<html>not audio</html>")
        elif self.path == "/empty":
            self.send_response(204)
            self.end_headers()
        elif self.path == "/redirect":
            self.send_response(307)
            self.send_header("Location", "/audio")
            self.end_headers()
        elif self.path == "/audio":
            self.send_response(200)
            self.send_header("Content-Type", "audio/pcm")
            self.end_headers()
            self.wfile.write(bytes(640))
            self.wfile.flush()
            if not self.player_has_data.wait(2):
                self.server.error = "PCM did not reach player before HTTP response finished"
            self.wfile.write(bytes(640))
        else:
            self.send_response(503)
            self.end_headers()


@unittest.skipUnless(shutil.which("curl"), "curl executable not installed")
class StreamingTests(unittest.TestCase):
    def test_streams_before_body_completion_and_filters_errors(self):
        ns, _, _, _, _, _, _ = runtime()
        state = ns["_universal_tts_state"]
        player_started = []
        audio_handler = type("AudioFixture", (Fixture,), {})
        audio_handler.player_has_data = threading.Event()
        with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), audio_handler) as server:
            marker = Path(tmp) / "player-started"
            server.error = None
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            watcher = threading.Thread(target=lambda: self.watch(marker, audio_handler.player_has_data), daemon=True)
            thread.start()
            watcher.start()
            def player():
                player_started.append(True)
                return [sys.executable, "-c", "import pathlib,sys; sys.stdin.buffer.read(640); "
                        "pathlib.Path(sys.argv[1]).touch(); sys.stdin.buffer.read()", str(marker)]
            ns["universal_tts_ffplay_command"] = player
            try:
                def stream(path):
                    ns["UNIVERSAL_TTS_CONFIG"]["openai"]["url"] = "http://127.0.0.1:%s/%s" % (server.server_port, path)
                    return ns["universal_tts_stream_to_ffplay"](state, "fixture", None, 0)
                for path in ("wrong-format", "empty", "unavailable"):
                    error, safe = stream(path)
                    self.assertTrue(error)
                    self.assertTrue(safe)
                self.assertEqual(player_started, [])
                self.assertEqual(stream("redirect"), (None, False))
                self.assertEqual(player_started, [True])
                self.assertIsNone(server.error)
            finally:
                server.shutdown()

    @staticmethod
    def watch(marker, event):
        until = time.monotonic() + 4
        while not marker.exists() and time.monotonic() < until:
            time.sleep(0.01)
        if marker.exists():
            event.set()


if __name__ == "__main__":
    unittest.main()
