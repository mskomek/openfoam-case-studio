# W02 — Independent audit

- Context menu built on `EVT_TREE_ITEM_MENU` (cross-platform right-click / menu key); action IDs allocated with `menu.Append(wx.ID_ANY, ...)` so wx ID reference counting stays valid.
- Expansion memory uses label-path tuples and merges event-driven state with a pre-rebuild snapshot; verified that categories hidden by a query regain expanded state when the query is cleared.
- `wx.TreeItemId.GetID()` equality pitfall identified and removed from both `CaseTree._paths` and `CatalogPane._tree_commands`/`_tree_categories`; activation and selection verified by native wx events.
- Existing `catalog_pane.list` API retained, so previous tests and Insert command flow still pass.
- No High/Critical issues; result clean.
