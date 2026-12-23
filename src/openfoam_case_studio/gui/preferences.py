"""Small preference dialog and wx.Config persistence helpers."""

from __future__ import annotations

import wx

from . import i18n

DEFAULTS = {"theme": "system", "font_size": 11, "auto_lint": False, "debounce_ms": 700}


def read_preferences(config, prefix="preferences"):
    return {
        "theme": config.Read(f"{prefix}/theme", DEFAULTS["theme"]),
        "font_size": config.ReadInt(f"{prefix}/font_size", DEFAULTS["font_size"]),
        "auto_lint": config.ReadBool(f"{prefix}/auto_lint", DEFAULTS["auto_lint"]),
        "debounce_ms": config.ReadInt(f"{prefix}/debounce_ms", DEFAULTS["debounce_ms"]),
    }


def write_preferences(config, values, prefix="preferences"):
    config.Write(f"{prefix}/theme", values["theme"])
    config.WriteInt(f"{prefix}/font_size", int(values["font_size"]))
    config.WriteBool(f"{prefix}/auto_lint", bool(values["auto_lint"]))
    config.WriteInt(f"{prefix}/debounce_ms", int(values["debounce_ms"]))


CATALOG_KEYS = ("view", "edition", "release", "category")


def read_catalog_preferences(config, prefix="catalog"):
    """Read persisted browser view/filter state without changing core preferences."""
    return {key: config.Read(f"{prefix}/{key}", "") for key in CATALOG_KEYS}


def write_catalog_preferences(config, values, prefix="catalog"):
    for key in CATALOG_KEYS:
        config.Write(f"{prefix}/{key}", str(values.get(key, "")))


class PreferencesDialog(wx.Dialog):
    def __init__(self, parent, values):
        super().__init__(parent, title=i18n.text("dialog.preferences"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.values = dict(values)
        root = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(0, 2, self.FromDIP(8), self.FromDIP(10))
        grid.AddGrowableCol(1, 1)
        self.language = wx.Choice(self, choices=[i18n.text("language.english"),
                                                i18n.text("language.turkish")])
        self.language.SetSelection(1 if i18n.language() == "tr" else 0)
        self.theme = wx.Choice(self, choices=[i18n.text(f"theme.{key}")
                                             for key in ("system", "light", "dark")])
        self.theme.SetSelection(("system", "light", "dark").index(values["theme"]))
        self.font_size = wx.SpinCtrl(self, min=8, max=28, initial=int(values["font_size"]))
        self.auto_lint = wx.CheckBox(self, label=i18n.text("preferences.auto_lint"))
        self.auto_lint.SetValue(bool(values["auto_lint"]))
        self.debounce = wx.SpinCtrl(self, min=100, max=5000,
                                    initial=int(values["debounce_ms"]), inc=100)
        for label_key, control in (("preferences.language", self.language),
                                   ("preferences.theme", self.theme),
                                   ("preferences.font_size", self.font_size),
                                   ("preferences.debounce", self.debounce)):
            grid.Add(wx.StaticText(self, label=i18n.text(label_key)), 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(control, 1, wx.EXPAND)
        root.Add(grid, 1, wx.EXPAND | wx.ALL, self.FromDIP(12))
        root.Add(self.auto_lint, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(12))
        root.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0,
                 wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(10))
        self.SetSizerAndFit(root)

    def selected(self):
        return {
            "language": "tr" if self.language.GetSelection() == 1 else "en",
            "theme": ("system", "light", "dark")[self.theme.GetSelection()],
            "font_size": self.font_size.GetValue(),
            "auto_lint": self.auto_lint.GetValue(),
            "debounce_ms": self.debounce.GetValue(),
        }
