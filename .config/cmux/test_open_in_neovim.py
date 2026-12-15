"""Unit tests for the cmux Neovim launcher."""

import importlib.util
import json
import os
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "open_in_neovim", Path(__file__).with_name("open-in-neovim.py")
)
assert SPEC is not None and SPEC.loader is not None
opener = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(opener)


class LauncherTests(unittest.TestCase):
    def test_locations(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "it's a $file `name`.go")
            self.assertEqual(opener.parse_location(path), (path, None, None))
            self.assertEqual(opener.parse_location(path + ":12"), (path, 12, 1))
            self.assertEqual(opener.parse_location(path + ":12:3"), (path, 12, 3))
            self.assertEqual(opener.parse_location(path + ":0:0"), (path, 1, 1))
            literal = Path(path + ":12")
            literal.touch()
            self.assertEqual(
                opener.parse_location(str(literal)), (str(literal), None, None)
            )

    def test_no_servers(self) -> None:
        with patch.object(
            opener, "run", side_effect=subprocess.CalledProcessError(1, "lsof")
        ):
            self.assertEqual(opener.servers(), [])

    def test_server_errors_are_not_ignored(self) -> None:
        with patch.object(
            opener, "run", side_effect=subprocess.CalledProcessError(2, "lsof")
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                opener.servers()

    def test_servers_use_helper_and_filter_files(self) -> None:
        info = SimpleNamespace(st_uid=os.getuid(), st_mode=stat.S_IFSOCK)
        with (
            patch.object(
                opener, "run", return_value="p123\nn/tmp/editor.sock\nn->peer\n"
            ) as run,
            patch.object(opener.os, "stat", return_value=info),
        ):
            self.assertEqual(opener.servers(), ["/tmp/editor.sock"])
            run.assert_called_once_with(
                ["/usr/sbin/lsof", "-a", "-U", "-c", "nvim", "-Fn"]
            )

    def test_only_reuse_workspace_editors_with_a_ui(self) -> None:
        replies = [
            json.dumps(["other", 1]),
            json.dumps(["here", 0]),
            json.dumps(["here", 1]),
        ]
        with (
            patch.object(
                opener, "servers", return_value=["other", "headless", "editor"]
            ),
            patch.object(opener, "run", side_effect=replies),
        ):
            self.assertEqual(opener.find_editor({"here": {}}), ("editor", "here"))

    def test_focused_editor_has_priority(self) -> None:
        with (
            patch.object(opener, "servers", return_value=["a.sock", "b.sock"]),
            patch.object(opener, "run", side_effect=['["a", 1]', '["b", 1]']),
        ):
            self.assertEqual(
                opener.find_editor({"a": {}, "b": {"focused": True}}),
                ("b.sock", "b"),
            )

    def test_vim_string_quoting(self) -> None:
        self.assertEqual(opener.vim_string("it's $a `file`"), "'it''s $a `file`'")


if __name__ == "__main__":
    unittest.main()
