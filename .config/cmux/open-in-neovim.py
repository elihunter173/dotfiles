#!/usr/bin/python3
"""Open a cmux file link in Neovim in the active workspace."""

import fcntl
import json
import os
import re
import shlex
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Optional, cast

CMUX = "/Applications/cmux.app/Contents/Resources/bin/cmux"
NVIM = "/usr/local/bin/nvim"
# This command runs from the cmux app, not from the terminal that has the link.
# Do not use stale caller IDs inherited by the app.
ENV = {
    k: v
    for k, v in os.environ.items()
    if k not in ("CMUX_WORKSPACE_ID", "CMUX_SURFACE_ID", "CMUX_TAB_ID")
}


def run(args: list[str], timeout: float = 5) -> str:
    return subprocess.run(
        args, env=ENV, capture_output=True, text=True, check=True, timeout=timeout
    ).stdout


def cmux(*args: str) -> dict[str, Any]:
    return cast(
        dict[str, Any],
        json.loads(run([CMUX, "--json", "--id-format", "both", *args])),
    )


def vim_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def parse_location(value: str) -> tuple[str, Optional[int], Optional[int]]:
    # A real filename with a numeric suffix takes priority over a location.
    if Path(value).exists():
        return str(Path(value).absolute()), None, None
    match = re.fullmatch(r"(.+?):([0-9]+)(?::([0-9]+))?", value)
    if match:
        path, line, column = match.groups()
        return str(Path(path).absolute()), max(1, int(line)), max(1, int(column or 1))
    return str(Path(value).absolute()), None, None


def servers() -> list[str]:
    # Include default and custom --listen sockets, including running editors
    # that were started before this launcher was installed.
    try:
        output = run(["/usr/sbin/lsof", "-a", "-U", "-c", "nvim", "-Fn"])
    except subprocess.CalledProcessError as error:
        # lsof returns 1 when no process matches.
        if error.returncode == 1:
            return []
        raise
    paths = set()
    for line in output.splitlines():
        if not line.startswith("n/"):
            continue
        path = line[1:]
        try:
            info = os.stat(path)
            if info.st_uid == os.getuid() and stat.S_ISSOCK(info.st_mode):
                paths.add(path)
        except OSError:
            pass
    return sorted(paths)


def find_editor(surfaces: dict[str, dict[str, Any]]) -> Optional[tuple[str, str]]:
    candidates: list[tuple[bool, str, str]] = []
    for server in servers():
        try:
            surface, uis = json.loads(
                run(
                    [
                        NVIM,
                        "--server",
                        server,
                        "--remote-expr",
                        "json_encode([$CMUX_SURFACE_ID, len(nvim_list_uis())])",
                    ],
                    timeout=2,
                )
            )
        except (subprocess.SubprocessError, ValueError):
            continue
        # Match current cmux membership, not the editor's original workspace.
        if surface in surfaces and uis:
            candidates.append(
                (not surfaces[surface].get("focused", False), server, surface)
            )
    if candidates:
        _, server, surface = sorted(candidates)[0]
        return server, surface
    return None


OPEN_LUA = """local p = _A
local b = vim.fn.bufadd(p[1])
vim.fn.bufload(b)
local wins = vim.fn.win_findbuf(b)
if #wins > 0 then
  vim.api.nvim_set_current_win(wins[1])
else
  -- Keep any unsaved buffer. Never use :edit! or force a buffer deletion.
  vim.cmd('hide buffer ' .. b)
end
vim.cmd('stopinsert')
if p[2] > 0 then
  local line = math.min(p[2], vim.api.nvim_buf_line_count(b))
  vim.fn.cursor(line, p[3])
  vim.cmd('normal! zvzz')
end
return true"""


def open_in_editor(
    server: str, path: str, line: Optional[int], column: Optional[int]
) -> None:
    payload = json.dumps([path, line or 0, column or 1], ensure_ascii=False)
    expression = (
        "luaeval("
        + vim_string("(function() " + OPEN_LUA + " end)()")
        + ", json_decode("
        + vim_string(payload)
        + "))"
    )
    run([NVIM, "--server", server, "--remote-expr", expression])


def open_link(value: str) -> None:
    path, line, column = parse_location(value)
    focused = cmux("identify", "--no-caller")["focused"]
    workspace = focused["workspace_id"]
    window = focused["window_id"]
    state = Path.home() / ".local/state/cmux"
    state.mkdir(parents=True, exist_ok=True)
    # Two rapid clicks must not create two editor tabs.
    with (state / ("nvim-open-" + workspace + ".lock")).open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        tree = cmux("tree", "--workspace", workspace, "--window", window)
        workspaces = [
            ws
            for win in tree["windows"]
            for ws in win["workspaces"]
            if ws["id"] == workspace
        ]
        if not workspaces:
            raise RuntimeError("The source workspace is no longer open")
        surfaces = {
            s["id"]: s
            for pane in workspaces[0]["panes"]
            for s in pane["surfaces"]
            if s["type"] == "terminal"
        }
        editor = find_editor(surfaces)
        if editor:
            server, surface = editor
            open_in_editor(server, path, line, column)
            cmux(
                "rpc",
                "surface.focus",
                json.dumps(
                    {
                        "surface_id": surface,
                        "workspace_id": workspace,
                        "window_id": window,
                    }
                ),
            )
            return

        # Use the user's usual Neovim configuration in a new terminal tab.
        # The +call argument is generated only from parsed integers.
        args = [NVIM]
        if line:
            args.append("+call cursor(%d,%d)" % (line, column or 1))
        args.extend(["--", path])
        command = (
            "cd -- "
            + shlex.quote(str(Path(path).parent))
            + " && exec "
            + shlex.join(args)
        )
        created = cmux(
            "new-surface",
            "--type",
            "terminal",
            "--workspace",
            workspace,
            "--window",
            window,
            "--pane",
            focused["pane_id"],
            "--command",
            command,
            "--focus",
            "true",
        )
        # Keep the creation lock until Neovim can accept another click.
        for _ in range(15):
            time.sleep(0.1)
            if find_editor({created["surface_id"]: {}}):
                return
        raise RuntimeError("The new Neovim tab did not start within the time limit")


def main() -> None:
    try:
        if len(sys.argv) != 2:
            raise ValueError("Expected one file path with an optional :line:column")
        open_link(sys.argv[1])
    except Exception as error:
        message = "Cannot open the file in Neovim: " + str(error)
        with Path(__file__).with_suffix(".log").open("a") as log:
            log.write(time.strftime("%Y-%m-%d %H:%M:%S ") + message + "\n")
        subprocess.run(
            [CMUX, "notify", "--title", "Neovim file link", "--body", message],
            env=ENV,
            capture_output=True,
            timeout=5,
        )
        # A nonzero exit would make cmux open the file in the system default app.


if __name__ == "__main__":
    main()
