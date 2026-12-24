"""Typed Insert Entry/Command dialog with live preview and draft fallback (W05)."""

from __future__ import annotations

import wx

from openfoam_case_studio.core.render.cli import render_cli_command
from openfoam_case_studio.core.render.dictionary import RenderError, render_dictionary
from openfoam_case_studio.core.render.safety import ValidationError, validate_value
from . import i18n


_SWITCH_VALUES = ("yes", "no")


class InsertEntryDialog(wx.Dialog):
    """Collect typed values for one registry entry; fail closed without evidence."""

    def __init__(self, parent, entry: dict, registry, *, edition: str, release: str,
                 target_file: str = ""):
        super().__init__(parent, title=i18n.text("dialog.insert_title"))
        self.SetName(i18n.text("dialog.insert_title"))
        self.entry, self.registry = entry, registry
        self.edition, self.release, self.target_file = edition, release, target_file
        self._specs: list[tuple[str, dict]] = []
        self._controls: dict[str, tuple] = {}
        self._rendered = ""
        self._draft = False
        self._validation_error = ""

        self.parameter_label = wx.StaticText(self, label=i18n.text("label.parameters"))
        self.parameters_panel = wx.Panel(self)
        self.parameters_sizer = wx.FlexGridSizer(0, 2, self.FromDIP(4), self.FromDIP(8))
        self.parameters_sizer.AddGrowableCol(1, 1)
        self.parameters_panel.SetSizer(self.parameters_sizer)
        self.draft_checkbox = wx.CheckBox(self, label=i18n.text("checkbox.draft"))
        self.preview_label = wx.StaticText(self, label=i18n.text("label.insert_preview"))
        self.preview = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.status = wx.StaticText(self, label="")
        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        self.ok_button = self.FindWindowById(wx.ID_OK)

        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.parameter_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(8))
        layout.Add(self.parameters_panel, 0, wx.EXPAND | wx.ALL, self.FromDIP(8))
        layout.Add(self.draft_checkbox, 0, wx.ALL, self.FromDIP(8))
        layout.Add(self.preview_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(8))
        layout.Add(self.preview, 1, wx.EXPAND | wx.ALL, self.FromDIP(8))
        layout.Add(self.status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(8))
        layout.Add(buttons, 0, wx.EXPAND | wx.ALL, self.FromDIP(8))
        self.SetSizer(layout)
        self._build_controls()
        self.draft_checkbox.Bind(wx.EVT_CHECKBOX, lambda _event: self._revalidate())
        self.SetMinSize(self.FromDIP(wx.Size(460, 360)))
        self.SetSizerAndFit(layout)
        self._revalidate()

    def _build_controls(self):
        command_line = self.entry.get("command_line") or {}
        if self.entry["kind"] in {"solver", "utility"} and command_line.get("options"):
            for option in command_line["options"]:
                spec = dict(option)
                if not spec.get("takes_value") and "value_type" not in spec:
                    spec["value_type"] = "switch"
                self._specs.append((option["flag"], spec))
                self._add_row(option["flag"], spec)
        elif self.entry["kind"] == "keyword":
            for param in self.entry.get("parameters", []):
                self._specs.append((param["name"], param))
                self._add_row(param["name"], param)
        if not self._specs:
            self.parameter_label.Hide()

    def _add_row(self, name: str, spec: dict):
        label = wx.StaticText(self.parameters_panel, label=name)
        value_type = spec.get("value_type", "word")
        choices = spec.get("choices") or []
        if value_type == "switch" and self.entry["kind"] == "keyword":
            # Three states: a plain check box could never write an explicit "no".
            control = wx.Choice(self.parameters_panel, choices=[
                i18n.text("choice.switch_unset"), *_SWITCH_VALUES])
            control.SetSelection(0)
            control.Bind(wx.EVT_CHOICE, lambda _event, key=name: self._revalidate())
        elif value_type == "switch":
            control = wx.CheckBox(self.parameters_panel)
            control.Bind(wx.EVT_CHECKBOX, lambda _event, key=name: self._revalidate())
        elif choices:
            control = wx.Choice(self.parameters_panel, choices=choices)
            control.Bind(wx.EVT_CHOICE, lambda _event, key=name: self._revalidate())
        else:
            control = wx.TextCtrl(self.parameters_panel)
            control.Bind(wx.EVT_TEXT, lambda _event, key=name: self._revalidate())
            if spec.get("default_value") is not None:
                control.SetValue(str(spec["default_value"]))
        control.SetName(name)
        self.parameters_sizer.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
        self.parameters_sizer.Add(control, 1, wx.EXPAND)
        self._controls[name] = (control, value_type)

    def _values(self) -> dict[str, str]:
        values: dict[str, str] = {}
        for name, (control, value_type) in self._controls.items():
            if value_type == "switch" and isinstance(control, wx.Choice):
                if control.GetSelection() > 0:
                    values[name] = _SWITCH_VALUES[control.GetSelection() - 1]
            elif value_type == "switch":
                if control.GetValue():
                    values[name] = "true"
            elif isinstance(control, wx.Choice):
                selection = control.GetSelection()
                if selection >= 0:
                    values[name] = control.GetString(selection)
            else:
                text = control.GetValue().strip()
                if text:
                    values[name] = text
        return values

    def _draft_text(self) -> str:
        return (f"// draft: {self.entry['key_path']} "
                f"({self.edition} {self.release}) - no exact-version evidence\n")

    def _render(self) -> str:
        values = self._values()
        for name, value in values.items():
            spec = dict(self._specs)[name]
            validate_value(value, spec.get("value_type", "word"),
                           choices=spec.get("choices") or None, label=name)
        if self.entry["kind"] in {"solver", "utility"} and self.entry.get("command_line"):
            options: dict[str, str | None] = {}
            for flag, spec in self._specs:
                if flag not in values:
                    continue
                options[flag] = values[flag] if spec.get("takes_value") else None
            return render_cli_command(self.edition, self.release, self.entry["key_path"],
                                      self.registry, options=options).text + "\n"
        return render_dictionary(self.edition, self.release, self.target_file,
                                 values, self.registry, include_header=False,
                                 include_defaults=False).text

    def _evidenced(self) -> bool:
        return (bool(self.entry.get("sources"))
                and self.entry.get("verification_status") in {"documented", "runtime_verified"})

    def _revalidate(self):
        draft = self.draft_checkbox.GetValue() or not self._evidenced()
        self._draft, self._rendered, self._validation_error = False, "", ""
        if draft:
            self._draft = True
            self._rendered = self._draft_text()
            self.preview.SetValue(self._rendered)
            self.status.SetLabel("")
            self.ok_button.Enable(True)
            return
        try:
            text = self._render()
        except (ValidationError, RenderError, ValueError) as exc:
            self._validation_error = str(exc)
            self.preview.SetValue("")
            self.status.SetLabel(self._validation_error)
            self.ok_button.Enable(False)
            return
        self._rendered = text
        self.preview.SetValue(text)
        self.status.SetLabel("")
        self.ok_button.Enable(True)

    def result(self) -> tuple[str, bool]:
        self._revalidate()
        return self._rendered, self._draft
