"""Regression tests for the actual mod's tool lookup; no TTS server needed."""
import ast
import ntpath
import os
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


def namespace(os_module, system, game):
    source = (Path(__file__).resolve().parents[1] / "renpy_universal_tts.rpy").read_text(encoding="utf-8")
    block = re.search(r"^init 999 python:\n(.*?)(?=^init 2000 python:|\Z)", source, re.M | re.S)
    tree = ast.parse(textwrap.dedent(block.group(1)))
    names = {"universal_tts_to_text", "universal_tts_possible_executable_paths",
             "universal_tts_resolve_executable", "universal_tts_find_curl_path", "universal_tts_find_ffplay_path"}
    tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    config = SimpleNamespace(gamedir=game, basedir=os_module.path.dirname(game))
    log, tools = [], {}
    result = dict(text_type=str, os=os_module, sys=system, config=config, _universal_tts_state=SimpleNamespace(),
                  universal_tts_debug=log.append, universal_tts_tools=lambda: tools, log=log, tools=tools)
    exec(compile(tree, "renpy_universal_tts.rpy", "exec"), result)
    return result


class WindowsResolution(unittest.TestCase):
    def setUp(self):
        env = {"PATH": r';relative;C:\bin;"C:\ff mpeg";C:\Windows\System32', "SystemRoot": r"C:\Windows",
               "LOCALAPPDATA": r"C:\Users\User\AppData\Local"}
        self.system = SimpleNamespace(maxsize=2**31 - 1)
        self.files = set()
        self.lookup = patch.object(ntpath, "isfile", side_effect=lambda name: ntpath.normcase(name) in
                                  {ntpath.normcase(f) for f in self.files})
        self.lookup.start()
        self.addCleanup(self.lookup.stop)
        self.ns = namespace(SimpleNamespace(name="nt", path=ntpath, pathsep=";", environ=env),
                            self.system, r"C:\Game\game")
        self.curl = self.ns["universal_tts_find_curl_path"]
        self.ffplay = self.ns["universal_tts_find_ffplay_path"]

    def test_explicit_and_config_relative_do_not_fall_back(self):
        self.files.add(r"C:\bin\ffplay.exe")
        self.ns["tools"]["ffplay_path"] = r"C:\Other\ffplay.exe"
        with self.assertRaises(OSError):
            self.ffplay()
        self.ns["UNIVERSAL_TTS_CONFIG_PATH"] = r"C:\Game\game\mod\config.json"
        self.ns["tools"]["ffplay_path"] = r"tools\ffplay"
        self.files.add(r"C:\Game\game\mod\tools\ffplay.exe")
        self.assertEqual(self.ffplay(), r"C:\Game\game\mod\tools\ffplay.exe")

    def test_no_current_directory_and_real_path_order(self):
        self.files.update([r"ffplay.exe", r"relative\ffplay.exe"])
        with self.assertRaises(OSError):
            self.ffplay()
        self.files.add(r"C:\ff mpeg\ffplay.exe")
        self.assertEqual(self.ffplay(), r"C:\ff mpeg\ffplay.exe")
        self.files.remove(r"C:\ff mpeg\ffplay.exe")
        self.files.update([r"C:\bin\ffplay.exe", r"C:\Game\game\ffplay.exe"])
        self.assertEqual(self.ffplay(), r"C:\Game\game\ffplay.exe")

    def test_sysnative_only_for_32bit_with_actual_file(self):
        native = r"C:\Windows\Sysnative\curl.exe"
        self.files.add(native)
        self.assertEqual(self.curl(), native)
        self.ns["_universal_tts_state"] = SimpleNamespace()
        self.system.maxsize = 2**63 - 1
        with self.assertRaises(OSError):
            self.curl()
        self.files.add(r"C:\Windows\System32\curl.exe")
        self.assertEqual(self.curl(), r"C:\Windows\System32\curl.exe")

    def test_winget_link_optional_not_required(self):
        location = r"C:\Users\User\AppData\Local\Microsoft\WinGet\Links\ffplay.exe"
        self.files.add(location)
        self.assertEqual(self.ffplay(), location)
        self.files.remove(location)
        with self.assertRaisesRegex(OSError, "tools.ffplay_path"):
            self.ffplay()


@unittest.skipIf(os.name == "nt", "POSIX executable fixtures")
class PosixResolution(unittest.TestCase):
    def test_launch_real_executable_without_shell(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            game, bin_dir = root / "game", root / "tools with spaces"
            game.mkdir()
            bin_dir.mkdir()
            (game / "ffplay").mkdir()  # A directory is not an executable.
            exe = bin_dir / "ffplay"
            exe.write_text("#!/bin/sh\nprintf done", encoding="ascii")
            with patch.dict(os.environ, {"PATH": str(bin_dir)}):
                ns = namespace(os, sys, str(game))
                with self.assertRaises(OSError):
                    ns["universal_tts_find_ffplay_path"]()
                exe.chmod(0o755)
                path = ns["universal_tts_find_ffplay_path"]()
                self.assertEqual(str(exe), path)
                self.assertEqual(subprocess.check_output([path]), b"done")


if __name__ == "__main__":
    unittest.main()
