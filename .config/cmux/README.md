# cmux

Link `~/.config/cmux` to this directory. Run `cmux reload-config` after a
settings change.

Cmd-click opens a local file in Neovim in the active workspace. The launcher
reuses an editor in that workspace, or creates a terminal tab. It keeps source
line and column numbers and does not discard unsaved buffers.

The launcher uses `/usr/bin/python3`, `/usr/local/bin/nvim`, and the cmux app CLI.
Keep `open-in-neovim.py` executable. `cmux.json` sets its full path as the
preferred editor.

## Checks

Run from this directory:

```sh
uvx black --check .
uvx ruff check .
uvx 'mypy==1.19.1' .
/usr/bin/python3 -m unittest discover -v
(cd ~ && cmux config check)
```

Run the cmux config check from your home directory so cmux does not also read
the global file as a project-local config.

To format, run `uvx black .`. Mypy is pinned because newer versions do not
support the Python 3.9 target used by the system interpreter.
