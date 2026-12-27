"""Dialog to create a new OpenFOAM dictionary or case scaffold."""

from __future__ import annotations

from pathlib import Path

import wx

from openfoam_case_studio.core.document import safe_document_name
from . import i18n


class NewDocumentDialog(wx.Dialog):
    """Collect document kind, single-segment name, and an existing parent folder."""

    def __init__(self, parent, kind: str = "dictionary"):
        super().__init__(parent, title=i18n.text("dialog.new_document"), size=wx.Size(460, 230))
        self._result = None
        self.kind_choice = wx.Choice(
            self, choices=(i18n.text("new.kind_dictionary"), i18n.text("new.kind_case")))
        self.kind_choice.SetSelection(1 if kind == "case" else 0)
        self.name_field = wx.TextCtrl(self)
        self.name_field.SetName(i18n.text("dialog.new_name"))
        self.name_field.SetHint("myCase" if kind == "case" else "myDict")
        self.location_field = wx.TextCtrl(self)
        self.location_field.SetName(i18n.text("dialog.new_location"))
        root = getattr(parent, "_root", None)
        self.location_field.SetValue(str(root) if root else "")
        browse = wx.Button(self, label=i18n.text("label.browse"))
        ok_button = wx.Button(self, wx.ID_OK, i18n.text("button.create"))
        ok_button.SetDefault()
        cancel_button = wx.Button(self, wx.ID_CANCEL, i18n.text("button.close"))
        grid = wx.FlexGridSizer(3, 2, self.FromDIP(6), self.FromDIP(8))
        grid.AddGrowableCol(1)
        for label, control in ((i18n.text("dialog.new_type"), self.kind_choice),
                               (i18n.text("dialog.new_name"), self.name_field)):
            grid.Add(wx.StaticText(self, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(control, 1, wx.EXPAND)
        grid.Add(wx.StaticText(self, label=i18n.text("dialog.new_location")),
                 0, wx.ALIGN_CENTER_VERTICAL)
        location_row = wx.BoxSizer(wx.HORIZONTAL)
        location_row.Add(self.location_field, 1, wx.EXPAND | wx.RIGHT, self.FromDIP(6))
        location_row.Add(browse, 0)
        grid.Add(location_row, 1, wx.EXPAND)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.Add(ok_button, 0, wx.RIGHT, self.FromDIP(8))
        buttons.Add(cancel_button, 0)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(grid, 0, wx.EXPAND | wx.ALL, self.FromDIP(10))
        layout.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(10))
        self.SetSizer(layout)
        self.kind_choice.Bind(wx.EVT_CHOICE, self._kind_changed)
        browse.Bind(wx.EVT_BUTTON, self._browse)
        ok_button.Bind(wx.EVT_BUTTON, self._accept)
        self.name_field.SetFocus()

    def _kind_changed(self, _event):
        self.name_field.SetHint("myCase" if self.kind() == "case" else "myDict")

    def kind(self) -> str:
        return "case" if self.kind_choice.GetSelection() == 1 else "dictionary"

    def selection(self) -> tuple[str, str, Path]:
        name = safe_document_name(self.name_field.GetValue())
        raw = self.location_field.GetValue().strip()
        base = Path(raw).resolve(strict=True)
        if not base.is_dir():
            raise ValueError("location must be an existing directory")
        return self.kind(), name, base

    def result(self):
        return self._result

    def _browse(self, _event):
        with wx.DirDialog(self, i18n.text("dialog.new_location")) as dialog:
            if dialog.ShowModal() == wx.ID_OK:
                self.location_field.SetValue(dialog.GetPath())

    def _accept(self, _event):
        try:
            self._result = self.selection()
        except (OSError, ValueError):
            wx.MessageBox(i18n.text("message.invalid_name"), i18n.text("dialog.new_document"),
                          wx.OK | wx.ICON_ERROR, self)
            return
        self.EndModal(wx.ID_OK)
