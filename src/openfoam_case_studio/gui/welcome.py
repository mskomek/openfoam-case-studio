"""Start page shown when no journal is open."""

from __future__ import annotations

from pathlib import Path

import wx

from . import i18n


class WelcomePanel(wx.Panel):
    def __init__(self, parent, on_open_file, on_open_folder, on_template, on_recent):
        super().__init__(parent)
        self._on_open_file = on_open_file
        self._on_open_folder = on_open_folder
        self._on_template = on_template
        self._on_recent = on_recent
        root = wx.BoxSizer(wx.VERTICAL)
        self.heading = wx.StaticText(self, label=i18n.text("welcome.title"))
        self.heading.SetFont(self.heading.GetFont().Bold())
        self.subtitle = wx.StaticText(self, label=i18n.text("welcome.subtitle"))
        root.Add(self.heading, 0, wx.ALL, self.FromDIP(8))
        root.Add(self.subtitle, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(8))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.open_file = wx.Button(self, label=i18n.text("welcome.open_file"))
        self.open_folder = wx.Button(self, label=i18n.text("welcome.open_folder"))
        self.new_template = wx.Button(self, label=i18n.text("action.new_template"))
        for button in (self.open_file, self.open_folder, self.new_template):
            buttons.Add(button, 0, wx.RIGHT, self.FromDIP(8))
        root.Add(buttons, 0, wx.ALL, self.FromDIP(8))
        self.recent_label = wx.StaticText(self, label=i18n.text("welcome.recent"))
        self.recent = wx.ListBox(self)
        self.recent.SetName(i18n.text("welcome.recent"))
        root.Add(self.recent_label, 0, wx.ALL, self.FromDIP(8))
        root.Add(self.recent, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(8))
        self.SetSizer(root)
        self.open_file.Bind(wx.EVT_BUTTON, lambda _event: self._on_open_file())
        self.open_folder.Bind(wx.EVT_BUTTON, lambda _event: self._on_open_folder())
        self.new_template.Bind(wx.EVT_BUTTON, lambda _event: self._on_template())
        self.recent.Bind(wx.EVT_LISTBOX_DCLICK, self._open_recent)
        self._recent_paths: list[str] = []
        self.set_recent([])

    def set_recent(self, paths):
        self._recent_paths = list(paths)
        self.recent.Set([Path(path).name for path in self._recent_paths])

    def set_language(self):
        self.heading.SetLabel(i18n.text("welcome.title"))
        self.subtitle.SetLabel(i18n.text("welcome.subtitle"))
        self.open_file.SetLabel(i18n.text("welcome.open_file"))
        self.open_folder.SetLabel(i18n.text("welcome.open_folder"))
        self.new_template.SetLabel(i18n.text("action.new_template"))
        self.recent_label.SetLabel(i18n.text("welcome.recent"))

    def _open_recent(self, _event):
        index = self.recent.GetSelection()
        if 0 <= index < len(self._recent_paths):
            self._on_recent(self._recent_paths[index])
