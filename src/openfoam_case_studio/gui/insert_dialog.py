"""Typed Insert Entry/Command dialog with live preview and draft fallback (W05)."""

from __future__ import annotations

import wx

from openfoam_case_studio.core.render.cli import render_cli_command
from openfoam_case_studio.core.render.dictionary import RenderError, render_dictionary
from openfoam_case_studio.core.render.safety import ValidationError, validate_value
from . import i18n
from .insert_dialog_model import (
    build_entry_header,
    can_copy_preview,
    default_choice_index,
    format_custom_cli_command,
    format_custom_cli_options,
    format_custom_dictionary_entry,
    format_spec_hint,
    initial_control_value,
    is_custom_choice_value,
    placeholder_for_type,
    spec_tooltip,
)


_SWITCH_VALUES = ("yes", "no")


class InsertEntryDialog(wx.Dialog):
    """Collect typed values for one registry entry; fail closed without evidence."""

    def __init__(self, parent, entry: dict, registry, *, edition: str, release: str,
                 target_file: str = ""):
        super().__init__(parent, title=i18n.text("dialog.insert_title"),
                         style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.SetName(i18n.text("dialog.insert_title"))
        self.entry, self.registry = entry, registry
        self.edition, self.release, self.target_file = edition, release, target_file
        self._specs: list[tuple[str, dict]] = []
        self._controls: dict[str, tuple] = {}
        self.custom_args: wx.TextCtrl | None = None
        self._rendered = ""
        self._draft = False
        self._validation_error = ""
        self._custom_value_used = False

        header_info = build_entry_header(entry, edition=edition, release=release,
                                         target_file=target_file)
        self.header_label = wx.StaticText(self, label=header_info.title)
        header_font = self.header_label.GetFont()
        header_font.MakeBold()
        self.header_label.SetFont(header_font)
        context_text = header_info.context_text(target_label=i18n.text("label.target_file"))
        self.context_label = wx.StaticText(self, label=context_text)
        if context_text:
            self.context_label.Wrap(self.FromDIP(460))
        else:
            self.context_label.Hide()

        self.parameter_label = wx.StaticText(self, label=i18n.text("label.parameters"))
        self.parameters_panel = wx.ScrolledWindow(self, style=wx.VSCROLL)
        self.parameters_panel.SetScrollRate(0, 12)
        self.parameters_sizer = wx.FlexGridSizer(0, 2, self.FromDIP(6), self.FromDIP(8))
        self.parameters_sizer.AddGrowableCol(1, 1)
        self.parameters_panel.SetSizer(self.parameters_sizer)
        self.draft_checkbox = wx.CheckBox(self, label=i18n.text("checkbox.draft"))
        self.preview_label = wx.StaticText(self, label=i18n.text("label.insert_preview"))
        self.preview = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.preview.SetFont(wx.Font(wx.FontInfo(10).Family(wx.FONTFAMILY_TELETYPE)))
        self.status = wx.StaticText(self, label="")

        self.reset_button = wx.Button(self, label=i18n.text("button.reset"))
        self.copy_button = wx.Button(self, label=i18n.text("button.copy"))
        buttons = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        self.ok_button = self.FindWindowById(wx.ID_OK)
        if self.ok_button is not None:
            self.ok_button.SetDefault()

        action_bar = wx.BoxSizer(wx.HORIZONTAL)
        action_bar.Add(self.reset_button, 0, wx.RIGHT, self.FromDIP(6))
        action_bar.Add(self.copy_button, 0, wx.RIGHT, self.FromDIP(6))
        action_bar.AddStretchSpacer(1)
        action_bar.Add(buttons, 0)

        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.header_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(8))
        if context_text:
            layout.Add(self.context_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(4))
        layout.Add(self.parameter_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(8))
        layout.Add(self.parameters_panel, 1, wx.EXPAND | wx.ALL, self.FromDIP(8))
        layout.Add(self.draft_checkbox, 0, wx.ALL, self.FromDIP(8))
        layout.Add(self.preview_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(8))
        layout.Add(self.preview, 1, wx.EXPAND | wx.ALL, self.FromDIP(8))
        layout.Add(self.status, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(8))
        layout.Add(action_bar, 0, wx.EXPAND | wx.ALL, self.FromDIP(8))
        self.SetSizer(layout)
        self._build_controls()
        self.draft_checkbox.Bind(wx.EVT_CHECKBOX, lambda _event: self._revalidate())
        self.reset_button.Bind(wx.EVT_BUTTON, self._on_reset)
        self.copy_button.Bind(wx.EVT_BUTTON, self._on_copy)
        self.SetMinSize(self.FromDIP(wx.Size(500, 400)))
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
            if self._evidenced() and self.entry["kind"] in {"solver", "utility"}:
                self._add_custom_args_row()
                self.parameters_panel.FitInside()
                self.parameters_panel.SetMinSize(self.FromDIP(wx.Size(-1, 64)))
            else:
                self.parameter_label.Hide()
                self.parameters_panel.Hide()
                self.reset_button.Enable(False)
        else:
            self.parameters_panel.FitInside()
            self.parameters_panel.SetMinSize(self.FromDIP(wx.Size(-1, 120)))

    def _add_custom_args_row(self):
        label = wx.StaticText(self.parameters_panel, label=i18n.text("label.custom_args"))
        control = wx.TextCtrl(self.parameters_panel)
        control.SetName("custom_args")
        control.SetHint(i18n.text("hint.custom_args"))
        control.Bind(wx.EVT_TEXT, lambda _event: self._revalidate())
        self.parameters_sizer.Add(label, 0, wx.ALIGN_TOP | wx.TOP, self.FromDIP(3))
        self.parameters_sizer.Add(control, 1, wx.EXPAND)
        self.custom_args = control

    def _add_row(self, name: str, spec: dict):
        label = wx.StaticText(self.parameters_panel, label=name)
        value_type = spec.get("value_type", "word")
        choices = spec.get("choices") or []
        hint_text = format_spec_hint(
            spec,
            required_text=i18n.text("hint.required"),
            optional_text=i18n.text("hint.optional"),
            default_label=i18n.text("hint.default"),
            units_label=i18n.text("hint.units"),
        )
        tooltip = spec_tooltip(spec, hint=hint_text)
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
            control = wx.ComboBox(self.parameters_panel, choices=choices, style=wx.CB_DROPDOWN)
            default_idx = default_choice_index(choices, spec)
            if default_idx is not None:
                control.SetSelection(default_idx)
            control.Bind(wx.EVT_COMBOBOX, lambda _event, key=name: self._revalidate())
            control.Bind(wx.EVT_TEXT, lambda _event, key=name: self._revalidate())
        else:
            control = wx.TextCtrl(self.parameters_panel)
            placeholder = placeholder_for_type(value_type, spec)
            if placeholder:
                control.SetHint(placeholder)
            control.Bind(wx.EVT_TEXT, lambda _event, key=name: self._revalidate())
            if spec.get("default_value") is not None:
                control.SetValue(str(spec["default_value"]))
        control.SetName(name)
        if tooltip:
            label.SetToolTip(tooltip)
            control.SetToolTip(tooltip)
        field_box = wx.BoxSizer(wx.VERTICAL)
        field_box.Add(control, 0, wx.EXPAND)
        if hint_text:
            hint_label = wx.StaticText(self.parameters_panel, label=hint_text)
            hint_font = hint_label.GetFont()
            if hint_font.GetPointSize() > 8:
                hint_font.SetPointSize(hint_font.GetPointSize() - 1)
                hint_label.SetFont(hint_font)
            hint_label.SetForegroundColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_GRAYTEXT))
            field_box.Add(hint_label, 0, wx.TOP, self.FromDIP(2))
        self.parameters_sizer.Add(label, 0, wx.ALIGN_TOP | wx.TOP, self.FromDIP(3))
        self.parameters_sizer.Add(field_box, 1, wx.EXPAND)
        self._controls[name] = (control, value_type)

    def _on_reset(self, _event=None):
        self.reset_controls()

    def reset_controls(self):
        """Restore all parameter controls to their initial documented defaults or unset state."""
        spec_map = dict(self._specs)
        for name, (control, value_type) in self._controls.items():
            initial = initial_control_value(spec_map[name], entry_kind=self.entry["kind"])
            if value_type == "switch" and isinstance(control, wx.Choice):
                control.SetSelection(int(initial))
            elif value_type == "switch":
                control.SetValue(bool(initial))
            elif isinstance(control, wx.ComboBox):
                if initial is None:
                    control.SetValue("")
                else:
                    control.SetSelection(int(initial))
            elif isinstance(control, wx.Choice):
                control.SetSelection(wx.NOT_FOUND if initial is None else int(initial))
            else:
                control.SetValue(str(initial))
        if self.custom_args is not None:
            self.custom_args.SetValue("")
        self.draft_checkbox.SetValue(False)
        self._revalidate()

    def _on_copy(self, _event=None):
        self.copy_preview()

    def copy_preview(self) -> bool:
        """Copy the current valid preview text to the system clipboard."""
        if not can_copy_preview(self._rendered, self._validation_error):
            return False
        if wx.TheClipboard.Open():
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(self._rendered))
            finally:
                wx.TheClipboard.Close()
            self.status.SetLabel(i18n.text("status.preview_copied"))
            return True
        return False

    def _values(self) -> dict[str, str]:
        values: dict[str, str] = {}
        for name, (control, value_type) in self._controls.items():
            if value_type == "switch" and isinstance(control, wx.Choice):
                if control.GetSelection() > 0:
                    values[name] = _SWITCH_VALUES[control.GetSelection() - 1]
            elif value_type == "switch":
                if control.GetValue():
                    values[name] = "true"
            elif isinstance(control, wx.ComboBox):
                text = control.GetValue().strip()
                if text:
                    values[name] = text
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
        self._custom_value_used = False
        if self.custom_args is not None:
            return format_custom_cli_command(self.entry["key_path"], self.custom_args.GetValue())
        values = self._values()
        spec_map = dict(self._specs)
        validated: dict[str, str] = {}
        for name, value in values.items():
            spec = spec_map[name]
            value_type = spec.get("value_type", "word")
            if is_custom_choice_value(value, spec):
                validated[name] = validate_value(value, value_type, choices=None, label=name)
                if value_type != "path" and ".." in validated[name]:
                    raise ValidationError(
                        f"{name} must not contain path traversal ('..'): {value!r}"
                    )
                self._custom_value_used = True
            else:
                validated[name] = validate_value(value, value_type,
                                                 choices=spec.get("choices") or None, label=name)
        if self.entry["kind"] in {"solver", "utility"} and self.entry.get("command_line"):
            options: dict[str, str | None] = {}
            for flag, spec in self._specs:
                if flag not in validated:
                    continue
                options[flag] = validated[flag] if spec.get("takes_value") else None
            if self._custom_value_used:
                return format_custom_cli_options(self.entry["key_path"], options)
            return render_cli_command(self.edition, self.release, self.entry["key_path"],
                                      self.registry, options=options).text + "\n"
        if self._custom_value_used:
            return "".join(
                format_custom_dictionary_entry(
                    name, validated[name], value_type=spec_map[name].get("value_type", "word")
                )
                for name, _spec in self._specs
                if name in validated
            )
        return render_dictionary(self.edition, self.release, self.target_file,
                                 validated, self.registry, include_header=False,
                                 include_defaults=False).text

    def _evidenced(self) -> bool:
        return (bool(self.entry.get("sources"))
                and self.entry.get("verification_status") in {"documented", "runtime_verified"})

    def _revalidate(self):
        draft = self.draft_checkbox.GetValue() or not self._evidenced()
        self._draft, self._rendered, self._validation_error = False, "", ""
        self._custom_value_used = False
        if draft:
            self._draft = True
            self._rendered = self._draft_text()
            self.preview.SetValue(self._rendered)
            self.status.SetLabel("")
            self.ok_button.Enable(True)
            self.copy_button.Enable(can_copy_preview(self._rendered, self._validation_error))
            return
        try:
            text = self._render()
        except (ValidationError, RenderError, ValueError) as exc:
            self._validation_error = str(exc)
            self.preview.SetValue("")
            self.status.SetLabel(self._validation_error)
            self.ok_button.Enable(False)
            self.copy_button.Enable(False)
            return
        self._rendered = text
        self.preview.SetValue(text)
        self.status.SetLabel(
            i18n.text("status.custom_value_hint") if self._custom_value_used else ""
        )
        self.ok_button.Enable(True)
        self.copy_button.Enable(can_copy_preview(self._rendered, self._validation_error))

    def result(self) -> tuple[str, bool]:
        self._revalidate()
        return self._rendered, self._draft
