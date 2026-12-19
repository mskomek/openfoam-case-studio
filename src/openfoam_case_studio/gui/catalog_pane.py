"""Dockable, searchable OpenFOAM command catalog."""

from __future__ import annotations

import wx

from . import i18n


class CatalogPane(wx.Panel):
    def __init__(self, parent, on_insert):
        super().__init__(parent)
        self._on_insert = on_insert
        self._commands = []
        self._visible = []
        self._labels = []
        self.search = wx.SearchCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.search.SetName(i18n.text("field.command_search"))
        self.search.SetDescriptiveText(i18n.text("field.command_search"))
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetName(i18n.text("access.catalog"))
        self.list.InsertColumn(0, i18n.text("catalog.command"))
        self.list.InsertColumn(1, i18n.text("catalog.category"))
        self.detail = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.insert_button = wx.Button(self, label=i18n.text("button.insert"))
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.search, 0, wx.EXPAND | wx.ALL, self.FromDIP(6))
        layout.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, self.FromDIP(6))
        layout.Add(self.detail, 1, wx.EXPAND | wx.ALL, self.FromDIP(6))
        layout.Add(self.insert_button, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(6))
        self.SetSizer(layout)
        self.search.Bind(wx.EVT_TEXT, self._filter)
        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._select)
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._insert)
        self.insert_button.Bind(wx.EVT_BUTTON, self._insert)
        self.detail_label = wx.StaticText(self, label="")
        self.GetSizer().Insert(2, self.detail_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(6))

    def set_commands(self, commands):
        self._commands = list(commands)
        self._filter()

    def set_language(self):
        self.search.SetName(i18n.text("field.command_search"))
        self.search.SetDescriptiveText(i18n.text("field.command_search"))
        self.list.SetName(i18n.text("access.catalog"))
        for index, key in enumerate(("catalog.command", "catalog.category")):
            column = wx.ListItem()
            column.SetId(index)
            column.SetText(i18n.text(key))
            self.list.SetColumn(index, column)
        self.insert_button.SetLabel(i18n.text("button.insert"))
        self.detail_label.SetLabel(i18n.text("catalog.select_hint"))

    def selected_command(self):
        index = self.list.GetFirstSelected()
        return self._visible[index] if 0 <= index < len(self._visible) else None

    def _filter(self, _event=None):
        query = self.search.GetValue().casefold()
        self._visible = [item for item in self._commands
                         if query in str(item.get("name", "")).casefold()
                         or query in str(item.get("category", "")).casefold()]
        self.list.DeleteAllItems()
        for row, item in enumerate(self._visible):
            index = self.list.InsertItem(row, str(item.get("name", "")))
            self.list.SetItem(index, 1, str(item.get("category", "")))
        self.list.SetColumnWidth(0, wx.LIST_AUTOSIZE_USEHEADER)
        self.list.SetColumnWidth(1, wx.LIST_AUTOSIZE_USEHEADER)
        self.detail.SetValue("")

    def _select(self, _event):
        item = self.selected_command()
        if item:
            self.detail.SetValue("\n".join((
                str(item.get("name", "")), str(item.get("category", "")),
                str(item.get("description", "")),
                f"{i18n.text('catalog.verification')}: {item.get('verification_status', 'unknown')}",
                f"{i18n.text('catalog.source')}: {item.get('source', '')}",
                f"{i18n.text('catalog.execution')}: {item.get('execution', '')}",
            )))

    def _insert(self, _event):
        item = self.selected_command()
        if item:
            self._on_insert(str(item.get("name", "")))
