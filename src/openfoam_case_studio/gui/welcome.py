"""Start page with deduplicated, informative recent entries (G6)."""

from __future__ import annotations

from pathlib import Path

import wx

from . import i18n


class WelcomePanel(wx.Panel):
    def __init__(self, parent, on_open_file, on_open_folder, on_template, on_recent,
                 on_new_case=None, on_new_dictionary=None, on_remove_recent=None):
        super().__init__(parent)
        self._on_open_file = on_open_file
        self._on_open_folder = on_open_folder
        self._on_template = on_template
        self._on_recent = on_recent
        self._on_new_case = on_new_case or on_template
        self._on_new_dictionary = on_new_dictionary or on_template
        self._on_remove_recent = on_remove_recent
        root = wx.BoxSizer(wx.VERTICAL)
        self.heading = wx.StaticText(self, label=i18n.text("welcome.title"))
        self.heading.SetFont(self.heading.GetFont().Bold())
        self.subtitle = wx.StaticText(self, label=i18n.text("welcome.subtitle"))
        root.Add(self.heading, 0, wx.ALL, self.FromDIP(8))
        root.Add(self.subtitle, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(8))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.new_case = wx.Button(self, label=i18n.text("action.new_case"))
        self.new_dictionary = wx.Button(self, label=i18n.text("action.new_dictionary"))
        self.open_file = wx.Button(self, label=i18n.text("welcome.open_file"))
        self.open_folder = wx.Button(self, label=i18n.text("welcome.open_folder"))
        for button in (self.new_case, self.new_dictionary, self.open_file, self.open_folder):
            buttons.Add(button, 0, wx.RIGHT, self.FromDIP(8))
        root.Add(buttons, 0, wx.ALL, self.FromDIP(8))
        self.recent_label = wx.StaticText(self, label=i18n.text("welcome.recent"))
        self.recent = wx.ListBox(self)
        self.recent.SetName(i18n.text("welcome.recent"))
        self.empty_state = wx.StaticText(self, label=i18n.text("welcome.empty"))
        root.Add(self.recent_label, 0, wx.ALL, self.FromDIP(8))
        root.Add(self.recent, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(4))
        root.Add(self.empty_state, 0, wx.ALL, self.FromDIP(8))
        self.SetSizer(root)
        self.new_case.Bind(wx.EVT_BUTTON, lambda _event: self._on_new_case())
        self.new_dictionary.Bind(wx.EVT_BUTTON, lambda _event: self._on_new_dictionary())
        self.open_file.Bind(wx.EVT_BUTTON, lambda _event: self._on_open_file())
        self.open_folder.Bind(wx.EVT_BUTTON, lambda _event: self._on_open_folder())
        self.recent.Bind(wx.EVT_LISTBOX_DCLICK, self._open_recent)
        self.recent.Bind(wx.EVT_KEY_DOWN, self._on_key)
        self.recent.Bind(wx.EVT_CONTEXT_MENU, self._context)
        self._recent_paths: list[str] = []
        self.set_recent([])

    def set_recent(self, paths):
        seen: set[str] = set()
        self._recent_paths = []
        labels = []
        for raw in paths:
            path = Path(raw)
            key = str(path.resolve(strict=False))
            if key in seen:
                continue
            seen.add(key)
            self._recent_paths.append(str(path))
            kind = "DIR" if path.is_dir() else "FILE"
            mark = "" if path.exists() else f" [{i18n.text('welcome.missing')}]"
            labels.append(f"{path.name}  ({path.parent})  [{kind}]{mark}")
        self.recent.Set(labels)
        self.empty_state.Show(not labels)

    def set_language(self):
        self.heading.SetLabel(i18n.text("welcome.title"))
        self.subtitle.SetLabel(i18n.text("welcome.subtitle"))
        self.new_case.SetLabel(i18n.text("action.new_case"))
        self.new_dictionary.SetLabel(i18n.text("action.new_dictionary"))
        self.open_file.SetLabel(i18n.text("welcome.open_file"))
        self.open_folder.SetLabel(i18n.text("welcome.open_folder"))
        self.recent_label.SetLabel(i18n.text("welcome.recent"))
        self.empty_state.SetLabel(i18n.text("welcome.empty"))
        self.set_recent(self._recent_paths)

    def _open_recent(self, _event):
        index = self.recent.GetSelection()
        if 0 <= index < len(self._recent_paths):
            self._on_recent(self._recent_paths[index])

    def _remove_recent(self, _event=None):
        index = self.recent.GetSelection()
        if 0 <= index < len(self._recent_paths) and self._on_remove_recent:
            self._on_remove_recent(self._recent_paths[index])

    def _on_key(self, event):
        key = event.GetKeyCode()
        if key == wx.WXK_RETURN:
            self._open_recent(None)
        elif key == wx.WXK_DELETE:
            self._remove_recent()
        else:
            event.Skip()

    def _context(self, event):
        menu = wx.Menu()
        remove = menu.Append(wx.ID_DELETE, i18n.text("welcome.remove"))
        menu.Bind(wx.EVT_MENU, self._remove_recent, id=remove.GetId())
        self.PopupMenu(menu, event.GetPosition())
        menu.Destroy()


__all__ = ["WelcomePanel"]
