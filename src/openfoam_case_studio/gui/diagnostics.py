"""Sortable severity table, filters, width persistence, and report actions."""

from __future__ import annotations

from pathlib import Path

import wx

from . import i18n
from .details import _severity_colour
from .diagnostic_i18n import localize_message
from .reports import to_json, to_markdown, to_sarif

WIDTHS = (82, 180, 150, 62, 520)


class DiagnosticsPane(wx.Panel):
    def __init__(self, parent, on_activate):
        super().__init__(parent)
        self.on_activate = on_activate
        self._items, self._visible = [], []
        self._sort_column, self._ascending = 0, True
        bar = wx.BoxSizer(wx.HORIZONTAL)
        self.filter_label = wx.StaticText(self, label=i18n.text("label.filter"))
        self.filter = wx.Choice(self, choices=[])
        self.filter.SetName(i18n.text("label.filter"))
        self.search = wx.SearchCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.search.SetName(i18n.text("label.search"))
        self.search.SetDescriptiveText(i18n.text("label.search"))
        self.summary = wx.StaticText(self, label="")
        for control, proportion in ((self.filter_label, 0),
                                    (self.filter, 0), (self.search, 1), (self.summary, 0)):
            bar.Add(control, proportion, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, self.FromDIP(7))
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_NONE)
        self.list.SetName(i18n.text("access.diagnostics"))
        size = self.FromDIP(16)
        self._severity_images = wx.ImageList(size, size)
        self._severity_icons = {level: self._severity_images.Add(wx.ArtProvider.GetBitmap(
            art, wx.ART_OTHER, wx.Size(size, size))) for level, art in (
                ("error", wx.ART_ERROR), ("warning", wx.ART_WARNING),
                ("info", wx.ART_INFORMATION))}
        self.list.AssignImageList(self._severity_images, wx.IMAGE_LIST_SMALL)
        self.empty_state = wx.StaticText(self, label=i18n.text("diagnostics.empty"))
        self.empty_state.SetName(i18n.text("access.diagnostics"))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(bar, 0, wx.EXPAND | wx.ALL, self.FromDIP(6))
        root.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(6))
        root.Add(self.empty_state, 1, wx.EXPAND | wx.ALL, self.FromDIP(12))
        self.SetSizer(root)
        self.filter.Bind(wx.EVT_CHOICE, self.refresh)
        self.search.Bind(wx.EVT_TEXT, self.refresh)
        self.list.Bind(wx.EVT_LIST_ITEM_SELECTED, self._select)
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, self._activate)
        self.list.Bind(wx.EVT_LIST_COL_CLICK, self._sort)
        self.list.Bind(wx.EVT_LIST_COL_END_DRAG, self._save_widths)
        self.list.Bind(wx.EVT_CONTEXT_MENU, self._context)
        self.list.Bind(wx.EVT_KEY_DOWN, self._on_key)
        self.list.Bind(wx.EVT_MOTION, self._on_motion)
        self.Bind(wx.EVT_SIZE, self._fit_message_column)
        self._set_columns()
        self.set_language()
        self._load_widths()

    def _config(self):
        return wx.Config("OpenFoamCaseStudio")

    def _set_columns(self):
        keys = ("diag.severity", "diag.file", "diag.rule", "diag.line", "diag.message")
        while self.list.GetColumnCount():
            self.list.DeleteColumn(0)
        for index, key in enumerate(keys):
            self.list.InsertColumn(index, i18n.text(key))
        self._load_widths()

    def _load_widths(self):
        config = self._config()
        if self.list.GetColumnCount():
            for index, width in enumerate(WIDTHS):
                self.list.SetColumnWidth(index, config.ReadInt(f"diagnostics/width_{index}",
                                                                 self.FromDIP(width)))

    def _save_widths(self, _event=None):
        config = self._config()
        for index in range(self.list.GetColumnCount()):
            config.WriteInt(f"diagnostics/width_{index}", self.list.GetColumnWidth(index))

    def set_language(self):
        self.filter_label.SetLabel(i18n.text("label.filter"))
        self.search.SetName(i18n.text("label.search"))
        self.search.SetDescriptiveText(i18n.text("label.search"))
        self.empty_state.SetLabel(i18n.text("diagnostics.empty"))
        self.filter.Clear()
        for key in ("filter.all", "filter.error", "filter.warning", "filter.info"):
            self.filter.Append(i18n.text(key))
        self.filter.SetSelection(0)
        self._set_columns()
        self.refresh()

    def set_diagnostics(self, items):
        self._items = list(items)
        self.refresh()

    def counts(self):
        return {level: sum(item.severity == level for item in self._items)
                for level in ("error", "warning", "info")}

    def refresh(self, _event=None):
        selected = self.filter.GetSelection()
        levels = {1: "error", 2: "warning", 3: "info"}
        query = self.search.GetValue().casefold()
        self._visible = [item for item in self._items
                         if (selected not in levels or item.severity == levels[selected])
                         and (not query or query in localize_message(item.message).casefold()
                              or query in item.message.casefold()
                              or query in item.rule_id.casefold() or query in item.file.casefold())]
        self._visible.sort(key=lambda item: _sort_value(item, self._sort_column),
                           reverse=not self._ascending)
        self.list.DeleteAllItems()
        for row, item in enumerate(self._visible):
            values = (i18n.text(f"severity.{item.severity}"), Path(item.file).name,
                      item.rule_id, str(item.line), localize_message(item.message))
            index = self.list.InsertItem(row, values[0], self._severity_icons.get(item.severity, -1))
            for column, value in enumerate(values[1:], 1):
                self.list.SetItem(index, column, value)
            self.list.SetItemTextColour(index, _severity_colour(item.severity))
        counts = self.counts()
        self.summary.SetLabel(i18n.summary(counts))
        self.empty_state.Show(not self._visible)
        self.list.Show(bool(self._visible))
        self.Layout()

    def selected(self):
        index = self.list.GetFirstSelected()
        return self._visible[index] if index != -1 and index < len(self._visible) else None

    def _fit_message_column(self, event):
        """G4: give Message the remaining width while keeping user-set column widths."""
        count = self.list.GetColumnCount()
        if count == 5:
            used = sum(self.list.GetColumnWidth(index) for index in range(4))
            target = max(self.FromDIP(220), self.list.GetClientSize().width - used)
            if target != self.list.GetColumnWidth(4):
                self.list.SetColumnWidth(4, target)
        event.Skip()

    def _on_key(self, event):
        """G5: F8 / Shift+F8 move between diagnostics."""
        if not self._visible:
            event.Skip()
            return
        key = event.GetKeyCode()
        if key == wx.WXK_F8 and not event.HasModifiers():
            current = self.list.GetFirstSelected()
            next_row = (current + 1) % len(self._visible)
            self.list.Select(next_row)
            self.list.EnsureVisible(next_row)
            self.on_activate(self._visible[next_row], False)
        elif key == wx.WXK_F8 and event.ShiftDown():
            current = self.list.GetFirstSelected()
            prev_row = (current - 1) % len(self._visible)
            self.list.Select(prev_row)
            self.list.EnsureVisible(prev_row)
            self.on_activate(self._visible[prev_row], False)
        else:
            event.Skip()

    def _on_motion(self, event):
        """G4: full text tooltip for truncated Rule/Message cells."""
        row, column = self.list.HitTest(event.GetPosition())
        if 0 <= row < len(self._visible) and 0 <= column < 5:
            item = self._visible[row]
            texts = (i18n.text(f"severity.{item.severity}"), Path(item.file).name,
                     item.rule_id, str(item.line), localize_message(item.message))
            self.list.SetToolTip(wx.ToolTip(texts[column]))
        else:
            self.list.SetToolTip(None)
        event.Skip()

    def _sort(self, event):
        column = event.GetColumn()
        self._ascending = not self._ascending if column == self._sort_column else True
        self._sort_column = column
        self.refresh()

    def _select(self, _event):
        self.on_activate(self.selected(), False)

    def _activate(self, _event):
        self.on_activate(self.selected(), True)

    def _context(self, event):
        menu = wx.Menu()
        menu.Append(wx.ID_COPY, i18n.text("button.copy"))
        menu.Append(wx.ID_SAVE, i18n.text("button.export"))
        menu.Bind(wx.EVT_MENU, self.copy_selected, id=wx.ID_COPY)
        menu.Bind(wx.EVT_MENU, self.export_report, id=wx.ID_SAVE)
        self.PopupMenu(menu, event.GetPosition())
        menu.Destroy()

    def copy_selected(self, _event=None):
        item = self.selected()
        if item and wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(
                f"{item.rule_id}: {localize_message(item.message)}"))
            wx.TheClipboard.Close()

    def export_report(self, _event=None):
        if not self._items:
            return
        dlg = wx.FileDialog(self, i18n.text("dialog.export"),
                            wildcard="JSON|*.json|Markdown|*.md|SARIF|*.sarif",
                            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dlg.ShowModal() == wx.ID_OK:
            path = Path(dlg.GetPath())
            data = (to_markdown(self._items) if path.suffix.lower() == ".md" else
                    to_sarif(self._items) if path.suffix.lower() == ".sarif" else to_json(self._items))
            path.write_text(data, encoding="utf-8")
        dlg.Destroy()


def _sort_value(item, column):
    return (item.severity, Path(item.file).name, item.rule_id,
            int(item.line or 0), localize_message(item.message).casefold())[column]
