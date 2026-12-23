"""Dockable, searchable OpenFOAM command catalog with a category tree."""

from __future__ import annotations

import wx

from . import i18n
from .tree_support import TreeContextMenu, TreeExpansionMemory, tree_path


class CatalogPane(wx.Panel):
    def __init__(self, parent, on_insert, on_insert_with_edit=None):
        super().__init__(parent)
        self._on_insert = on_insert
        self._on_insert_with_edit = on_insert_with_edit
        self._commands = []
        self._matched = []
        self._visible = []
        self._category_filter: str | None = None
        self._tree_commands = {}
        self._tree_categories = {}
        self._updating_tree = False
        self.search = wx.SearchCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.search.SetName(i18n.text("field.command_search"))
        self.search.SetDescriptiveText(i18n.text("field.command_search"))
        self.tree = wx.TreeCtrl(self, style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT)
        self.tree.SetName(i18n.text("access.catalog_tree"))
        self.context_menu = TreeContextMenu(self.tree)
        self.expansion = TreeExpansionMemory(self.tree)
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetName(i18n.text("access.catalog"))
        self.list.InsertColumn(0, i18n.text("catalog.command"))
        self.list.InsertColumn(1, i18n.text("catalog.category"))
        self.detail_label = wx.StaticText(self, label=i18n.text("catalog.select_hint"))
        self.detail = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.insert_button = wx.Button(self, label=i18n.text("button.insert"))
        self.insert_edit_button = wx.Button(self, label=i18n.text("button.insert_with_edit"))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.AddStretchSpacer(1)
        buttons.Add(self.insert_button, 0, wx.RIGHT, self.FromDIP(6))
        buttons.Add(self.insert_edit_button)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.search, 0, wx.EXPAND | wx.ALL, self.FromDIP(6))
        layout.Add(self.tree, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, self.FromDIP(6))
        layout.Add(self.detail_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(6))
        layout.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, self.FromDIP(6))
        layout.Add(self.detail, 1, wx.EXPAND | wx.ALL, self.FromDIP(6))
        layout.Add(buttons, 0, wx.EXPAND | wx.ALL, self.FromDIP(6))
        self.SetSizer(layout)
        self.search.Bind(wx.EVT_TEXT, self._filter)
        self.tree.Bind(wx.EVT_TREE_SEL_CHANGED, self._tree_selected)
        self.tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._tree_activated)
        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._select)
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._insert)
        self.insert_button.Bind(wx.EVT_BUTTON, self._insert)
        self.insert_edit_button.Bind(wx.EVT_BUTTON, self._insert_with_edit)

    def set_commands(self, commands):
        self._commands = list(commands)
        self._filter()

    def set_language(self):
        self.search.SetName(i18n.text("field.command_search"))
        self.search.SetDescriptiveText(i18n.text("field.command_search"))
        self.tree.SetName(i18n.text("access.catalog_tree"))
        root = self.tree.GetRootItem()
        if root.IsOk():
            self.tree.SetItemText(root, i18n.text("catalog.all_categories"))
        self.list.SetName(i18n.text("access.catalog"))
        for index, key in enumerate(("catalog.command", "catalog.category")):
            column = wx.ListItem()
            column.SetId(index)
            column.SetText(i18n.text(key))
            self.list.SetColumn(index, column)
        self.insert_button.SetLabel(i18n.text("button.insert"))
        self.insert_edit_button.SetLabel(i18n.text("button.insert_with_edit"))
        self.detail_label.SetLabel(i18n.text("catalog.select_hint"))

    def selected_command(self):
        index = self.list.GetFirstSelected()
        return self._visible[index] if 0 <= index < len(self._visible) else None

    def _filter(self, _event=None):
        query = self.search.GetValue().casefold()
        self._matched = [item for item in self._commands
                         if query in str(item.get("name", "")).casefold()
                         or query in str(item.get("category", "")).casefold()]
        categories = {str(item.get("category", "")) for item in self._matched}
        if self._category_filter is not None and self._category_filter not in categories:
            self._category_filter = None
        self._populate_tree()
        self._refresh_list()

    def _populate_tree(self):
        expanded = self.expansion.capture()
        was_empty = not self.tree.GetRootItem().IsOk()
        selected = tree_path(self.tree, self.tree.GetSelection())
        self._updating_tree = True
        try:
            self.tree.DeleteAllItems()
            self._tree_commands.clear()
            self._tree_categories.clear()
            root = self.tree.AddRoot(i18n.text("catalog.all_categories"))
            categories: dict[str, wx.TreeItemId] = {}
            for item in self._matched:
                category = str(item.get("category", ""))
                if category not in categories:
                    categories[category] = self.tree.AppendItem(root, category)
                node = self.tree.AppendItem(categories[category], str(item.get("name", "")))
                self._tree_commands[node] = item
            for category, node in categories.items():
                self._tree_categories[node] = category
            self.expansion.apply(expanded)
            if was_empty:
                self.tree.Expand(root)
                self.expansion.keys.add(tree_path(self.tree, root))
            target = self._find_tree_item(selected)
            if target.IsOk():
                self.tree.SelectItem(target)
            elif self._category_filter in categories:
                self.tree.SelectItem(categories[self._category_filter])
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

    def _refresh_list(self, select_name: str | None = None):
        self._visible = [item for item in self._matched
                         if self._category_filter is None
                         or str(item.get("category", "")) == self._category_filter]
        self.list.DeleteAllItems()
        for row, item in enumerate(self._visible):
            index = self.list.InsertItem(row, str(item.get("name", "")))
            self.list.SetItem(index, 1, str(item.get("category", "")))
        self.list.SetColumnWidth(0, wx.LIST_AUTOSIZE_USEHEADER)
        self.list.SetColumnWidth(1, wx.LIST_AUTOSIZE_USEHEADER)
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

    def _tree_selected(self, event):
        if self._updating_tree:
            return
        item = event.GetItem()
        if not item.IsOk():
            return
        if item in self._tree_commands:
            command = self._tree_commands[item]
            self._category_filter = str(command.get("category", ""))
            self._refresh_list(select_name=str(command.get("name", "")))
        elif item in self._tree_categories:
            self._category_filter = self._tree_categories[item]
            self._refresh_list()
        elif tree_path(self.tree, item) == ():
            self._category_filter = None
            self._refresh_list()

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
