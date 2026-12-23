# W02 — Project Tree and Command/Dictionary Browser context menu

Status: PASS (native wx evidence from this round)

## Implemented
- `src/openfoam_case_studio/gui/tree_support.py`: shared `TreeContextMenu` (`EVT_TREE_ITEM_MENU`, localized Expand All / Collapse All / dynamic Expand Node or Collapse Node) and `TreeExpansionMemory` (expanded-key memory across repopulations, even when filtering temporarily hides a branch).
- `src/openfoam_case_studio/gui/project_tree.py`: context menu attached to `CaseTree.tree`; expansion state captured and restored on rescan/filter change; fixed `_paths`/`_activate` lookup to key by `wx.TreeItemId` rather than non-equal `GetID()` wrappers so activating a file opens it.
- `src/openfoam_case_studio/gui/catalog_pane.py`: added a category/command `wx.TreeCtrl` to the Command/Dictionary Browser with the same context menu, expansion memory, category selection filtering, and command activation; flat list, detail pane, and Insert button behaviour preserved.
- EN/TR keys added to both locale files with exact parity.

## Tests (native wx)
- `tests/test_gui_documents_and_trees.py` (W02 cases): context-menu labels in EN/TR, `EVT_TREE_ITEM_MENU` dispatch, `EVT_MENU` action dispatch, Expand All / Collapse All / Expand Node / Collapse Node on both trees, expansion preservation through case-tree filter rescans and catalog query filtering, category selection filtering, language update of catalog root label, and file activation via the case tree.
- Targeted and full-suite counts as in `W01/WAVE_REPORT.md`: 9 new tests pass; full suite 168 passed; Ruff clean.

## Open notes
Command/Dictionary Browser now has both a hierarchical category tree and the existing flat result list; W14 may replace the combined view with the final workflow/catalog browser.
