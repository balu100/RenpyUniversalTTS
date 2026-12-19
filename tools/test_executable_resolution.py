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
from unittest.mock import Mock, patch


def namespace(os_module, system, game):
    source = (Path(__file__).resolve().parents[1] / "renpy_universal_tts.rpy").read_text(encoding="utf-8")
    block = re.search(r"^init 999 python:\n(.*?)(?=^init 2000 python:|\Z)", source, re.M | re.S)
    tree = ast.parse(textwrap.dedent(block.group(1)))
    names = {"universal_tts_to_text", "universal_tts_clean_text", "universal_tts_saved_windows_user_path",
             "universal_tts_possible_executable_paths", "universal_tts_resolve_executable",
             "universal_tts_find_curl_path", "universal_tts_find_ffplay_path", "universal_tts_ffplay_command"}
    tree.body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    config = SimpleNamespace(gamedir=game, basedir=os_module.path.dirname(game))
    log, tools = [], {}
    result = dict(text_type=str, string_types=(str,), os=os_module, sys=system, re=re, config=config,
                  _universal_tts_state=SimpleNamespace(), universal_tts_debug=log.append,
                  universal_tts_tools=lambda: tools, universal_tts_audio=dict,
                  universal_tts_raw_pcm_enabled=lambda: False, log=log, tools=tools)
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
        registry_modules = patch.dict(sys.modules, {"winreg": None, "_winreg": None})
        registry_modules.start()
        self.addCleanup(registry_modules.stop)
        self.ns = namespace(SimpleNamespace(name="nt", path=ntpath, pathsep=";", environ=env),
                            self.system, r"C:\Game\game")
        self.curl = self.ns["universal_tts_find_curl_path"]
        self.ffplay = self.ns["universal_tts_find_ffplay_path"]

    def registry(self, value=None, kind=1, legacy=False, error=None):
        module = SimpleNamespace(
            HKEY_CURRENT_USER=object(), KEY_QUERY_VALUE=1, REG_SZ=1, REG_EXPAND_SZ=2,
            OpenKey=Mock(return_value=object()), QueryValueEx=Mock(return_value=(value, kind), side_effect=error),
            CloseKey=Mock(), ExpandEnvironmentStrings=Mock(side_effect=lambda s: s))
        sys.modules["_winreg" if legacy else "winreg"] = module
        return module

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

    def test_stale_process_path_uses_saved_winget_bin_at_command_entry_point(self):
        bin_path = r"C:\Users\User\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg.Shared_v8\bin"
        exe = ntpath.join(bin_path, "ffplay.exe")
        registry = self.registry(bin_path)
        self.files.add(exe)
        before = dict(self.ns["os"].environ)
        command = self.ns["universal_tts_ffplay_command"]()
        self.assertEqual(command[0], exe)
        self.assertEqual(self.ns["os"].environ, before)
        self.assertIn("saved Windows user PATH", self.ns["log"][0])
        registry.OpenKey.assert_called_once_with(registry.HKEY_CURRENT_USER, "Environment", 0,
                                                registry.KEY_QUERY_VALUE)
        registry.QueryValueEx.assert_called_once_with(registry.OpenKey.return_value, "Path")
        registry.CloseKey.assert_called_once_with(registry.OpenKey.return_value)
        registry.ExpandEnvironmentStrings.assert_not_called()
        self.assertEqual(self.ffplay(), exe)
        self.assertEqual(registry.OpenKey.call_count, 1)

    def test_existing_candidates_and_explicit_paths_do_not_read_registry(self):
        inherited = r"C:\bin\ffplay.exe"
        saved = r"C:\User Bin"
        registry = self.registry(saved)
        self.files.update([inherited, ntpath.join(saved, "ffplay.exe")])
        self.assertEqual(self.ffplay(), inherited)
        self.ns["tools"]["ffplay_path"] = r"C:\Not installed\ffplay.exe"
        with self.assertRaisesRegex(OSError, "tools.ffplay_path"):
            self.ffplay()
        registry.OpenKey.assert_not_called()

    def test_legacy_registry_expands_string_and_skips_malformed_paths(self):
        value = r' ;relative;C:relative;\rooted;\\host\share;C:\%UNKNOWN%;"%LOCALAPPDATA%\tools"  '
        expanded_bin = r"C:\Users\User\AppData\Local\tools"
        registry = self.registry(value, kind=2, legacy=True)
        registry.ExpandEnvironmentStrings.side_effect = lambda text: text.replace(
            "%LOCALAPPDATA%", ntpath.dirname(expanded_bin))
        for directory in (r"relative", r"C:relative", r"\rooted", r"\\host\share", r"C:\%UNKNOWN%", expanded_bin):
            self.files.add(ntpath.join(directory, "ffplay.exe"))
        self.assertEqual(self.ffplay(), ntpath.join(expanded_bin, "ffplay.exe"))
        registry.ExpandEnvironmentStrings.assert_called_once_with(value)

    def test_missing_denied_or_malformed_saved_path_is_not_fatal(self):
        for value, kind, error in ((None, 1, OSError(2, "missing")),
                                   (None, 1, OSError(5, "denied")),
                                   ([r"C:\Packages"], 7, None),
                                   (r"C:\Packages", 7, None),
                                   (b"\x00bad", 1, None)):
            with self.subTest(value=value, kind=kind, error=error):
                registry = self.registry(value, kind, error=error)
                self.files.add(r"C:\Packages\ffplay.exe")
                with self.assertRaisesRegex(OSError, "tools.ffplay_path"):
                    self.ffplay()
                registry.CloseKey.assert_called_once_with(registry.OpenKey.return_value)
        registry = self.registry(r"C:\Packages")
        self.assertEqual(self.ffplay(), r"C:\Packages\ffplay.exe")
        registry.ExpandEnvironmentStrings.assert_not_called()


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
