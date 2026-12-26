"""Localized rule details card and case summary placeholder."""

from __future__ import annotations

import wx

from . import i18n
from .diagnostic_i18n import localize_fix, localize_message
from .reports import allowed_documentation_url


class RuleDetailsPane(wx.Panel):
    def __init__(self, parent, on_open_docs, on_apply_fix):
        super().__init__(parent)
        self._open_docs, self._apply_fix = on_open_docs, on_apply_fix
        self._diagnostic = None
        root = wx.BoxSizer(wx.VERTICAL)
        self.placeholder = wx.StaticText(self, label="")
        self.placeholder.SetName(i18n.text("access.details"))
        self.card = wx.Panel(self)
        card = wx.BoxSizer(wx.VERTICAL)
        self.badge = wx.StaticText(self.card, label="")
        self.badge.SetName(i18n.text("access.severity"))
        self.rule = wx.StaticText(self.card, label="")
        self.title = wx.StaticText(self.card, label="")
        self.message = wx.StaticText(self.card, label="")
        self.explanation_label = wx.StaticText(self.card, label=i18n.text("details.explanation"))
        self.explanation = wx.StaticText(self.card, label="")
        self.fix_label = wx.StaticText(self.card, label=i18n.text("details.suggested_fix"))
        self.fix = wx.TextCtrl(self.card, style=wx.TE_MULTILINE | wx.TE_READONLY)
        for control in (self.badge, self.rule, self.title, self.message,
                        self.explanation_label, self.explanation, self.fix_label, self.fix):
            card.Add(control, 1 if control is self.fix else 0,
                     wx.EXPAND | wx.ALL, self.FromDIP(5))
        actions = wx.BoxSizer(wx.VERTICAL)
        self.copy_button = wx.Button(self.card, label=i18n.text("button.copy_fix"))
        self.apply_button = wx.Button(self.card, label=i18n.text("button.apply_fix"))
        self.docs_button = wx.Button(self.card, label=i18n.text("button.open_docs"))
        for button in (self.copy_button, self.apply_button, self.docs_button):
            button.SetName(button.GetLabel())
        if self._diagnostic is not None:
            self.show_diagnostic(self._diagnostic)
        for button in (self.copy_button, self.apply_button, self.docs_button):
            actions.Add(button, 0, wx.EXPAND | wx.BOTTOM, self.FromDIP(4))
        card.Add(actions, 0, wx.ALL, self.FromDIP(5))
        self.card.SetSizer(card)
        root.Add(self.placeholder, 1, wx.EXPAND | wx.ALL, self.FromDIP(12))
        root.Add(self.card, 1, wx.EXPAND)
        self.SetSizer(root)
        self.copy_button.Bind(wx.EVT_BUTTON, self.copy_fix)
        self.apply_button.Bind(wx.EVT_BUTTON, self._apply_selected_fix)
        self.docs_button.Bind(wx.EVT_BUTTON, self._open_selected_docs)
        self.Bind(wx.EVT_SIZE, self._on_resize)
        self.show_summary({"error": 0, "warning": 0, "info": 0}, "")

    def _wrap_width(self) -> int:
        return max(self.FromDIP(180), self.GetClientSize().width - self.FromDIP(24))

    def _on_resize(self, event):
        width = self._wrap_width()
        for control in (self.placeholder, self.badge, self.rule, self.title,
                        self.message, self.explanation):
            if control.GetLabel():
                control.Wrap(width)
        self.Layout()
        event.Skip()

    def show_summary(self, counts, context):
        self._diagnostic = None
        self.card.Hide()
        self.placeholder.SetLabel(
            f"{context}\n\n{i18n.summary(counts, prefix='details')}"
            f"\n\n{i18n.text('details.select_hint')}"
        )
        self.placeholder.Wrap(self._wrap_width())
        self.placeholder.Show()
        self.copy_button.Disable()
        self.apply_button.Disable()
        self.docs_button.Disable()
        self.Layout()

    def show_diagnostic(self, item):
        self._diagnostic = item
        self.card.Hide()
        self.placeholder.Hide()
        for control in (self.badge, self.rule, self.title, self.message, self.explanation):
            control.SetLabel("")
        self.fix.ChangeValue("")
        severity = getattr(item, "severity", "info")
        severity = getattr(severity, "value", severity)
        code = getattr(item, "rule_id", getattr(item, "code", ""))
        message = localize_message(getattr(item, "message", ""))
        source = getattr(item, "source_url", "")
        self.badge.SetLabel(i18n.text(f"severity.{severity}"))
        self.badge.SetForegroundColour(_severity_colour(severity))
        self.rule.SetLabel(str(code))
        title = str(getattr(item, "source_title", "") or getattr(item, "title", "")
                    or message.split(".", 1)[0] or code)
        # O8: avoid showing the same wording twice as title and message.
        def _plain(text: str) -> str:
            return " ".join(text.strip(" .!?:").lower().split())
        self.title.SetLabel("" if _plain(title) == _plain(message) else title)
        self.message.SetLabel(message)
        self.explanation.SetLabel(i18n.text(f"rule.{code}.summary")
                                  or getattr(item, "explanation", "") or message)
        fix_text = localize_fix(getattr(item, "suggested_fix", "") or "")
        self.fix.ChangeValue(fix_text)
        self.fix.SetMinSize(wx.Size(-1, self.FromDIP(56)))
        self.fix.SetMaxSize(wx.Size(-1, self.FromDIP(180)))
        for control in (self.badge, self.rule, self.title, self.message, self.explanation):
            control.Wrap(self._wrap_width())
        self.copy_button.Enable(bool(fix_text))
        self.apply_button.Enable(bool(getattr(item, "safe_fix", None)))
        self.apply_button.SetToolTip(wx.ToolTip(
            i18n.text("details.fix_disabled") if not getattr(item, "safe_fix", None)
            else i18n.text("button.apply_fix")))
        self.docs_button.Enable(bool(allowed_documentation_url(source)))
        for control in (self.badge, self.rule, self.title, self.message, self.explanation):
            control.InvalidateBestSize()
        self.card.Show()
        self.card.Layout()
        self.Layout()
        for control in self.card.GetChildren():
            control.Refresh()

    def set_language(self):
        self.explanation_label.SetLabel(i18n.text("details.explanation"))
        self.fix_label.SetLabel(i18n.text("details.suggested_fix"))
        self.copy_button.SetLabel(i18n.text("button.copy_fix"))
        self.apply_button.SetLabel(i18n.text("button.apply_fix"))
        self.docs_button.SetLabel(i18n.text("button.open_docs"))
        for button in (self.copy_button, self.apply_button, self.docs_button):
            button.SetName(button.GetLabel())
        if self._diagnostic is not None:
            self.show_diagnostic(self._diagnostic)

    def copy_fix(self, _event=None):
        if self.fix.GetValue() and wx.TheClipboard.Open():
            wx.TheClipboard.SetData(wx.TextDataObject(self.fix.GetValue()))
            wx.TheClipboard.Close()

    def _apply_selected_fix(self, _event=None):
        if self._diagnostic is not None and getattr(self._diagnostic, "safe_fix", None):
            self._apply_fix(self._diagnostic, self._diagnostic.safe_fix)

    def _open_selected_docs(self, _event=None):
        if self._diagnostic is not None:
            self._open_docs(self._diagnostic)


def _severity_colour(severity):
    colours = {"error": wx.Colour(135, 20, 20),
               "warning": wx.Colour(105, 62, 0),
               "info": wx.Colour(55, 55, 55)}
    if severity in colours:
        return colours[severity]
    return wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
