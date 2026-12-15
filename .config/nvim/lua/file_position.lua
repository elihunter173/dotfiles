-- Treat existing files opened as path:line[:column] (or path::column) as locations.
-- BufEnter covers command-line arguments, :edit, and other ways of opening files.
vim.api.nvim_create_autocmd("BufEnter", {
  -- The `:edit` below runs inside this autocmd, so without `nested = true` the
  -- events it triggers (BufRead -> FileType) are suppressed: no syntax, no LSP
  -- (see :h autocmd-nested).
  nested = true,
  callback = function(args)
    local name = args.file
    -- An actual file with colons in its name should still open normally.
    if name == "" or vim.uv.fs_stat(name) then
      return
    end

    local path, line, column = name:match("^(.*):(%d+):(%d+)$")
    if not path then
      path, column = name:match("^(.*)::(%d+)$")
    end
    if not path then
      path, line = name:match("^(.*):(%d+)$")
    end
    if not path or path == "" or vim.fn.filereadable(path) ~= 1 then
      return
    end

    vim.cmd("edit " .. vim.fn.fnameescape(path))
    local row = math.max(1, math.min(tonumber(line) or 1, vim.api.nvim_buf_line_count(0)))
    local col = math.max(0, (tonumber(column) or 1) - 1)
    vim.api.nvim_win_set_cursor(0, { row, col })
  end,
})
