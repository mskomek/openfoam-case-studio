"""Dialog for converting a document's encoding and line-ending style (HC1/HC2)."""

from __future__ import annotations

import wx

from openfoam_case_studio.core.text_encoding import DISPLAY_NAMES, EOL_STYLES
from . import i18n


class ConvertDialog(wx.Dialog):
    def __init__(self, parent, encoding: str, eol: str):
        super().__init__(parent, title=i18n.text("dialog.convert"))
        self.SetName(i18n.text("dialog.convert"))
        encodings = list(DISPLAY_NAMES)
        self.encoding_choice = wx.Choice(self, choices=[DISPLAY_NAMES[key] for key in encodings])
        self.encoding_choice.SetName(i18n.text("field.convert_encoding"))
        self.encoding_choice.SetSelection(encodings.index(encoding) if encoding in encodings else 0)
        self.eol_choice = wx.Choice(self, choices=EOL_STYLES)
        self.eol_choice.SetName(i18n.text("field.convert_eol"))
        self.eol_choice.SetSelection(EOL_STYLES.index(eol) if eol in EOL_STYLES else 0)
        row1 = wx.BoxSizer(wx.HORIZONTAL)
        row1.Add(wx.StaticText(self, label=i18n.text("field.convert_encoding")),
                 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, self.FromDIP(8))
        row1.Add(self.encoding_choice, 1, wx.EXPAND)
        row2 = wx.BoxSizer(wx.HORIZONTAL)
        row2.Add(wx.StaticText(self, label=i18n.text("field.convert_eol")),
                 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, self.FromDIP(8))
        row2.Add(self.eol_choice, 1, wx.EXPAND)
        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(row1, 0, wx.EXPAND | wx.ALL, self.FromDIP(8))
        sizer.Add(row2, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(8))
        sizer.Add(buttons, 0, wx.EXPAND | wx.ALL, self.FromDIP(8))
        self.SetSizerAndFit(sizer)

    def selection(self) -> tuple[str, str]:
        encodings = list(DISPLAY_NAMES)
        return (encodings[self.encoding_choice.GetSelection()],
                EOL_STYLES[self.eol_choice.GetSelection()])
