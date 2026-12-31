"""Dockable, searchable OpenFOAM browser with workflow/tree/A-Z views (W14)."""

from __future__ import annotations

import wx

from openfoam_case_studio.core.ontology import (
    build_search_index, filter_index, group_records, stage_label,
)
from . import i18n
from .catalog_filters import CatalogFilterBar
from .catalog_helpers import format_catalog_count, is_record_verified
from .tree_support import TreeContextMenu, TreeExpansionMemory, tree_path


class CatalogPane(wx.Panel):
    def __init__(self, parent, on_insert, on_insert_with_edit=None,
                 initial_state=None, on_state_change=None):
        super().__init__(parent)
        self._on_insert = on_insert
        self._on_insert_with_edit = on_insert_with_edit
        self._on_state_change = on_state_change
        self._records: list[dict] = []
        self._search_index = ()
        self._filtered_cache: dict[tuple, list[dict]] = {}
        self._filtered: list[dict] = []
        self._visible: list[dict] = []
        self._group_filter: str | None = None
        self._legacy_grouping = False
        self._tree_commands: dict = {}
        self._tree_groups: dict = {}
        self._updating_tree = False
        self._synced_context: tuple[str, str] | None = None
        self._user_filter_override = bool(
            initial_state and (initial_state.get("edition") or initial_state.get("release"))
        )
        self.filters = CatalogFilterBar(self, self._on_filters_changed)
        if initial_state:
            self.filters.set_state(initial_state)
        self.search = wx.SearchCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.search.ShowCancelButton(True)
        self._search_timer = wx.Timer(self)
        self.search.SetName(i18n.text("field.command_search"))
        self.search.SetDescriptiveText(i18n.text("field.command_search"))
        self.verified_only = wx.CheckBox(self, label=i18n.text("catalog.verified_only"))
        self.verified_only.SetValue(False)
        self.verified_only.SetName(i18n.text("access.catalog_verified_only"))
        self.count_label = wx.StaticText(self, label="")
        self.tree = wx.TreeCtrl(self, style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT)
        self.tree.SetName(i18n.text("access.catalog_tree"))
        self.context_menu = TreeContextMenu(self.tree)
        self.expansion = TreeExpansionMemory(self.tree)
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetName(i18n.text("access.catalog"))
        for index, key in enumerate(("catalog.command", "catalog.category", "catalog.edition_release")):
            self.list.InsertColumn(index, i18n.text(key))
        self.detail_label = wx.StaticText(self, label=i18n.text("catalog.select_hint"))
        self.detail = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.insert_button = wx.Button(self, label=i18n.text("button.insert"))
        self.insert_edit_button = wx.Button(self, label=i18n.text("button.insert_with_edit"))
        self.insert_button.SetName(i18n.text("button.insert"))
        self.insert_edit_button.SetName(i18n.text("button.insert_with_edit"))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer(1)
        buttons.Add(self.insert_button, 0, wx.RIGHT, self.FromDIP(6))
        buttons.Add(self.insert_edit_button)
        filter_row = wx.BoxSizer(wx.HORIZONTAL)
        filter_row.Add(self.verified_only, 0, wx.ALIGN_CENTER_VERTICAL)
        filter_row.AddStretchSpacer(1)
        filter_row.Add(self.count_label, 0, wx.ALIGN_CENTER_VERTICAL)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.filters, 0, wx.EXPAND | wx.TOP | wx.LEFT | wx.RIGHT, self.FromDIP(6))
        layout.Add(self.search, 0, wx.EXPAND | wx.ALL, self.FromDIP(6))
        layout.Add(filter_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(6))
        layout.Add(self.tree, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, self.FromDIP(6))
        layout.Add(self.detail_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(6))
        layout.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, self.FromDIP(6))
        layout.Add(self.detail, 1, wx.EXPAND | wx.ALL, self.FromDIP(6))
        layout.Add(buttons, 0, wx.EXPAND | wx.ALL, self.FromDIP(6))
        self.SetSizer(layout)
        self.search.Bind(wx.EVT_TEXT, self._queue_filter)
        self.search.Bind(wx.EVT_TEXT_ENTER, self._filter)
        self.search.Bind(wx.EVT_SEARCHCTRL_CANCEL_BTN, self._clear_search)
        self.verified_only.Bind(wx.EVT_CHECKBOX, self._filter)
        self.Bind(wx.EVT_TIMER, self._filter, self._search_timer)
        self.tree.Bind(wx.EVT_TREE_SEL_CHANGED, self._tree_selected)
        self.tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._tree_activated)
        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._select)
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._insert)
        self.insert_button.Bind(wx.EVT_BUTTON, self._insert)
        self.insert_edit_button.Bind(wx.EVT_BUTTON, self._insert_with_edit)

    def set_records(self, records: list[dict]):
        self._search_timer.Stop()
        self._legacy_grouping = False
        self._records = list(records)
        self._rebuild_search_index()
        categories = sorted({str(item.get("category", "")) for item in self._records
                             if item.get("category")})
        self.filters.set_categories(categories)
        self._refresh()

    def set_commands(self, commands):
        """Legacy command-list entry point; keeps category-tree compatibility."""
        self._legacy_grouping = True
        records = []
        for item in commands or []:
            record = dict(item)
            record.setdefault("category", str(record.get("category", "") or "Unclassified"))
            record.setdefault("edition", "")
            record.setdefault("release", "")
            record.setdefault("stage_id", "Unclassified")
            record.setdefault("branch", "Unclassified")
            record.setdefault("stage_order", 99)
            record.setdefault("target_file", "")
            record.setdefault("unclassified", True)
            record.setdefault("source_url", str(record.get("source_url")
                                                or record.get("url") or record.get("source") or ""))
            record.setdefault("description", str(record.get("description", "")))
            record.setdefault("parameters", [])
            records.append(record)
        self._records = records
        self._rebuild_search_index()
        self.filters.set_categories(sorted({str(item.get("category", ""))
                                            for item in records if item.get("category")}))
        self._refresh()

    def set_language(self):
        state = self.filters.state()
        self.filters.set_language()
        self.filters.set_state(state)
        self.search.SetName(i18n.text("field.command_search"))
        self.search.SetDescriptiveText(i18n.text("field.command_search"))
        self.verified_only.SetLabel(i18n.text("catalog.verified_only"))
        self.verified_only.SetName(i18n.text("access.catalog_verified_only"))
        self.tree.SetName(i18n.text("access.catalog_tree"))
        self.list.SetName(i18n.text("access.catalog"))
        for index, key in enumerate(("catalog.command", "catalog.category", "catalog.edition_release")):
            column = wx.ListItem()
            column.SetId(index)
            column.SetText(i18n.text(key))
            if index < self.list.GetColumnCount():
                self.list.SetColumn(index, column)
            else:
                self.list.InsertColumn(index, i18n.text(key))
        self.insert_button.SetLabel(i18n.text("button.insert"))
        self.insert_edit_button.SetLabel(i18n.text("button.insert_with_edit"))
        self.insert_button.SetName(i18n.text("button.insert"))
        self.insert_edit_button.SetName(i18n.text("button.insert_with_edit"))
        self.detail_label.SetLabel(i18n.text("catalog.select_hint"))
        self._refresh(select_name=self.selected_name())

    @property
    def _category_filter(self):
        """Legacy compatibility alias for the tree category/group filter."""
        return self._group_filter

    @_category_filter.setter
    def _category_filter(self, value):
        self._group_filter = value

    def selected_name(self) -> str | None:
        index = self.list.GetFirstSelected()
        return str(self._visible[index].get("name", "")) if 0 <= index < len(self._visible) else None

    def selected_command(self):
        index = self.list.GetFirstSelected()
        return self._visible[index] if 0 <= index < len(self._visible) else None

    def sync_release(self, edition: str, release: str, *, force: bool = False) -> bool:
        """Align Distribution and Release filters with the active case/toolbar release."""
        if self._user_filter_override and not force:
            return False
        target_release = f"{edition}:{release}" if edition and release else ""
        state = self.filters.state()
        state["edition"] = edition
        state["release"] = target_release
        self.filters.set_state(state)
        self._synced_context = (edition, target_release)
        self._group_filter = None
        self._refresh(select_name=self.selected_name())
        return True

    def _on_filters_changed(self, state):
        pair = (state.get("edition", ""), state.get("release", ""))
        if self._synced_context is not None:
            if pair != self._synced_context:
                self._user_filter_override = True
        elif any(pair):
            self._user_filter_override = True
        self._group_filter = None
        if self._on_state_change:
            self._on_state_change(state)
        self._refresh()

    def _queue_filter(self, _event=None):
        self._search_timer.StartOnce(150)

    def _filter(self, _event=None):
        self._search_timer.Stop()
        self._refresh(select_name=self.selected_name())

    def _clear_search(self, _event=None):
        self.search.SetValue("")
        self._search_timer.Stop()
        self._refresh(select_name=self.selected_name())

    def _rebuild_search_index(self):
        self._search_index = build_search_index(self._records)
        self._filtered_cache.clear()

    def _group_label(self, view: str, key: str) -> str:
        if key == "Unclassified":
            return i18n.text("catalog.unclassified")
        if view == "workflow":
            stage = stage_by_id_safe(key)
            return f"{stage['order']} · {stage_label(key, i18n.language())}" if stage else key
        return key

    def _refresh(self, select_name: str | None = None):
        state = self.filters.state()
        view = state["view"]
        query = self.search.GetValue().strip()
        verified_only = self.verified_only.GetValue()
        cache_key = (
            view,
            state["edition"],
            state["release"],
            state["category"],
            query,
            verified_only,
        )
        cached = self._filtered_cache.get(cache_key)
        if cached is None:
            cached = filter_index(self._search_index, view=view, edition=state["edition"],
                                  release=state["release"], category=state["category"],
                                  query=query)
            if verified_only:
                cached = [item for item in cached if is_record_verified(item)]
            if len(self._filtered_cache) >= 32:
                self._filtered_cache.clear()
            self._filtered_cache[cache_key] = cached
        self._filtered = cached
        if self._group_filter is not None:
            if self._legacy_grouping:
                keys = {self._group_field(view, item) for item in self._filtered}
            else:
                keys = {key for key, _items in group_records(self._filtered, view)}
            if self._group_filter not in keys:
                self._group_filter = None
        self._populate_tree(view)
        self._visible = [item for item in self._filtered
                         if self._group_filter is None
                         or self._group_field(view, item) == self._group_filter]
        self.count_label.SetLabel(
            format_catalog_count(
                len(self._visible),
                len(self._records),
                i18n.text("catalog.match_count"),
            )
        )
        self.list.DeleteAllItems()
        for row, item in enumerate(self._visible):
            index = self.list.InsertItem(row, str(item.get("name", "")))
            self.list.SetItem(index, 1, str(item.get("category", "")))
            edition = str(item.get("edition", ""))
            release = str(item.get("release", ""))
            label = (f"{i18n.text('catalog.edition_' + edition)} {release}"
                     if edition else i18n.text("status.unknown"))
            self.list.SetItem(index, 2, label)
        for column in range(3):
            self.list.SetColumnWidth(column, wx.LIST_AUTOSIZE_USEHEADER)
        self.detail.SetValue("")
        self.detail_label.SetLabel(i18n.text("catalog.select_hint"))
        self.detail_label.Show()
        self.Layout()
        if select_name is not None:
            for row, item in enumerate(self._visible):
                if str(item.get("name", "")) == select_name:
                    self.list.Select(row)
                    self._show_detail(item)
                    break

    def _group_field(self, view: str, item: dict) -> str:
        if self._legacy_grouping:
            return str(item.get("category") or "Unclassified")
        if view == "workflow":
            return str(item.get("stage_id") or "Unclassified")
        if view == "dictionary":
            return str(item.get("branch") or "Unclassified")
        name = str(item.get("name", ""))
        return name[0].upper() if name and name[0].isalpha() else "Unclassified"

    def _populate_tree(self, view: str):
        expanded = self.expansion.capture()
        was_empty = not self.tree.GetRootItem().IsOk()
        selected = tree_path(self.tree, self.tree.GetSelection())
        self._updating_tree = True
        try:
            self.tree.DeleteAllItems()
            self._tree_commands.clear()
            self._tree_groups.clear()
            root = self.tree.AddRoot(i18n.text("catalog.all_categories"))
            if self._legacy_grouping:
                categories = sorted({self._group_field(view, item) for item in self._filtered})
                groups = [(key, [item for item in self._filtered
                                 if self._group_field(view, item) == key])
                          for key in categories]
            elif view == "az":
                keys = sorted({self._group_field(view, item) for item in self._filtered
                               if self._group_field(view, item) != "Unclassified"})
                groups = [(key, [item for item in self._filtered
                                 if self._group_field(view, item) == key])
                          for key in keys]
                leftovers = [item for item in self._filtered
                             if self._group_field(view, item) == "Unclassified"]
                if leftovers:
                    groups.append(("Unclassified", leftovers))
            else:
                groups = group_records(self._filtered, view)
            group_nodes: dict[str, wx.TreeItemId] = {}
            for key, items in groups:
                node = self.tree.AppendItem(root, self._group_label(view, key))
                group_nodes[key] = node
                self._tree_groups[node] = key
                for item in items:
                    child = self.tree.AppendItem(node, str(item.get("name", "")))
                    self._tree_commands[child] = item
            self.expansion.apply(expanded)
            if was_empty:
                self.tree.Expand(root)
                self.expansion.keys.add(tree_path(self.tree, root))
            target = self._find_tree_item(selected)
            if target.IsOk():
                self.tree.SelectItem(target)
            elif self._group_filter in group_nodes:
                self.tree.SelectItem(group_nodes[self._group_filter])
            else:
                self.tree.SelectItem(root)
        finally:
            self._updating_tree = False

    def _find_tree_item(self, path: tuple[str, ...]):
        item = self.tree.GetRootItem()
        for part in path:
            child, cookie = self.tree.GetFirstChild(item)
            found = wx.TreeItemId()
            while child.IsOk():
                if self.tree.GetItemText(child) == part:
                    found = child
                    break
                child, cookie = self.tree.GetNextChild(item, cookie)
            if not found.IsOk():
                return wx.TreeItemId()
            item = found
        return item

    def _tree_selected(self, event):
        if self._updating_tree:
            return
        item = event.GetItem()
        if not item.IsOk():
            return
        if item in self._tree_commands:
            record = self._tree_commands[item]
            self._group_filter = self._group_field(self.filters.state()["view"], record)
            self._refresh(select_name=str(record.get("name", "")))
        elif item in self._tree_groups:
            self._group_filter = self._tree_groups[item]
            self._refresh()
        elif tree_path(self.tree, item) == ():
            self._group_filter = None
            self._refresh()

    def _tree_activated(self, event):
        item = event.GetItem()
        if not item.IsOk():
            return
        if item in self._tree_commands:
            self._on_insert(str(self._tree_commands[item].get("name", "")))
        else:
            self.tree.Toggle(item)

    def _select(self, _event):
        item = self.selected_command()
        if item:
            self._show_detail(item)

    def _show_detail(self, item):
        status = str(item.get("verification_status", "unknown"))
        plain = (i18n.text("catalog.verified_draft") if status in {"draft-only", "unverified"}
                 else i18n.text("catalog.verified_documented")
                 if status in {"documented", "runtime_verified", "source-inventory"} else status)
        lines = [
            f"{str(item.get('name', ''))} — {str(item.get('category', ''))}",
            str(item.get("description", "")),
            f"{i18n.text('catalog.verification')}: {plain}",
        ]
        params = item.get("parameters")
        if isinstance(params, list) and params:
            lines.append(f"{i18n.text('catalog.parameters')}: " + ", ".join(str(p) for p in params))
        elif isinstance(params, dict) and params:
            lines.append(f"{i18n.text('catalog.parameters')}: " + ", ".join(str(k) for k in params))
        source = str(item.get("source_url") or item.get("url") or item.get("source", ""))
        if source:
            lines.append(f"{i18n.text('catalog.source')}: {source}")
        if item.get("execution"):
            lines.append(f"{i18n.text('catalog.execution')}: {item['execution']}")
        self.detail.SetValue("\n".join(lines))
        self.detail_label.SetLabel(str(item.get("name", "")))
        self.detail_label.Show()
        self.Layout()

    def _insert(self, _event):
        item = self.selected_command()
        if item:
            self._on_insert(str(item.get("name", "")))

    def _insert_with_edit(self, _event):
        item = self.selected_command()
        if item and self._on_insert_with_edit:
            self._on_insert_with_edit(str(item.get("name", "")))


def stage_by_id_safe(stage_id: str):
    from openfoam_case_studio.core.ontology import stage_by_id
    return stage_by_id(stage_id)
