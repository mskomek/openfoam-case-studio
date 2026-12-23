# W01 — Independent audit

- Toolbar order checked both by `_tool_items` key sequence and by `wx.ToolBar.GetToolPos`; File menu order checked by label index; EN/TR key parity covered by the architecture/i18n test.
- Atomic write and path-traversal/symlink guards verified by negative tests; no temporary files left after success or failure.
- Dirty guard verified for Cancel (no write, still dirty), Yes (atomic save, clean), No (discard, buffer untouched), plus notebook close veto.
- wx `TreeItemId.GetID()` wrapper identity issue was found and fixed in the tree path maps during W02; dictionary/case creation paths are unaffected.
- No High/Critical issues; result clean.
