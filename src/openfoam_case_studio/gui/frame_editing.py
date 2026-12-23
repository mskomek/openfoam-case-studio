"""Text navigation and replacement actions for the main frame."""

from __future__ import annotations

import wx

from . import i18n


class FrameEditingMixin:
    def find_text(self):
        editor = self._active_editor()
        if editor:
            with wx.TextEntryDialog(self, i18n.text("dialog.find"), i18n.text("action.find")) as dialog:
                if dialog.ShowModal() == wx.ID_OK:
                    value = dialog.GetValue()
                    position = editor.FindText(editor.GetCurrentPos(), editor.GetTextLength(), value)
                    if position >= 0:
                        editor.SetSelection(position, position + len(value))

    def replace_text(self):
        editor = self._active_editor()
        if not editor:
            return
        with wx.TextEntryDialog(self, i18n.text("dialog.find"), i18n.text("action.replace")) as find:
            if find.ShowModal() != wx.ID_OK:
                return
            old = find.GetValue()
        with wx.TextEntryDialog(self, i18n.text("dialog.replace"), i18n.text("action.replace")) as replace:
            if replace.ShowModal() == wx.ID_OK and old:
                editor.SetText(editor.GetText().replace(old, replace.GetValue()))

    def goto_line(self):
        editor = self._active_editor()
        if editor:
            with wx.TextEntryDialog(self, i18n.text("dialog.goto"), i18n.text("action.goto")) as dialog:
                if dialog.ShowModal() == wx.ID_OK:
                    try:
                        editor.goto_line(int(dialog.GetValue()))
                    except ValueError:
                        return
