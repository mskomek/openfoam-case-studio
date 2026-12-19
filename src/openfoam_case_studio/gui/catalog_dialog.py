"""Search and insert commands from the bundled v2312 catalog."""

from __future__ import annotations

import wx

from . import i18n


class CatalogDialog(wx.Dialog):
    def __init__(self, parent, commands):
        super().__init__(parent, title=i18n.text("dialog.commands"), size=wx.Size(700, 560))
        self.commands = list(commands)
        self.filtered = []
        self.search = wx.SearchCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.search.SetName(i18n.text("field.command_search"))
        self.list = wx.ListBox(self)
        self.list.SetName("OpenFOAM v2312 command catalog")
        self.insert_button = wx.Button(self, label=i18n.text("button.insert"))
        close_button = wx.Button(self, wx.ID_CANCEL, i18n.text("button.close"))
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(self.insert_button, 0, wx.RIGHT, self.FromDIP(8))
        row.Add(close_button)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(self.search, 0, wx.EXPAND | wx.ALL, self.FromDIP(8))
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, self.FromDIP(8))
        root.Add(row, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(8))
        self.SetSizer(root)
        self.search.Bind(wx.EVT_TEXT, self._filter)
        self.list.Bind(wx.EVT_LISTBOX_DCLICK, self._accept)
        self.insert_button.Bind(wx.EVT_BUTTON, self._accept)
        self._filter(None)

    def _filter(self, _event):
        query = self.search.GetValue().casefold()
        self.filtered = [item for item in self.commands
                         if query in str(item.get("name", "")).casefold()
                         or query in str(item.get("category", "")).casefold()]
        self.list.Set([str(item.get("name", "")) for item in self.filtered])

    def _accept(self, _event):
        if self.list.GetSelection() != wx.NOT_FOUND:
            self.EndModal(wx.ID_OK)

    def selected_command(self) -> str:
        index = self.list.GetSelection()
        if index == wx.NOT_FOUND or index >= len(self.filtered):
            return ""
        return str(self.filtered[index].get("name", ""))
