"""Dockable Case Setup workflow with readiness, starter cases and safe writes."""

from __future__ import annotations

import re
from pathlib import Path

import wx

from openfoam_case_studio.core.case_io import (
    read_text_info, safe_relative_path, write_case_file,
)
from openfoam_case_studio.core.openfoam_core.safe_patch import sha256_bytes
from openfoam_case_studio.core.studio.run_prep import build_allrun, validate_module
from openfoam_case_studio.core.studio.form_sync import (
    FORM_FIELDS, STEPS, apply_form_values, load_form_values,
)
from openfoam_case_studio.core.studio.patch_plan import PatchPlan, preview
from openfoam_case_studio.core.studio.readiness import case_readiness
from openfoam_case_studio.core.studio.starter_cases import (
    build_starter_case, default_patches, parse_mesh_patches, sync_field_patches,
    top_list_body,
)
from openfoam_case_studio.core.text_encoding import encode_text
from openfoam_case_studio.core.version_facts import SUPPORTED, solver_spec
from . import i18n
from .workflow_batch import WorkflowBatchMixin

_STARTER = build_starter_case("simpleFoam")
STEP_CONTENT = tuple(_STARTER[relative] for _key, relative in STEPS)


class WorkflowPane(WorkflowBatchMixin, wx.ScrolledWindow):
    def __init__(self, parent, case_root: str | Path | None = None):
        super().__init__(parent, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.SetScrollRate(0, self.FromDIP(12))
        self.Bind(wx.EVT_SIZE, self._on_size)
        self.case_root = Path(case_root).resolve() if case_root else None
        self._diagnostics = []
        self._original: bytes | None = None
        self._encoding, self._eol = "utf-8", "LF"
        self._plan: PatchPlan | None = None
        self._step_content = lambda index: STEP_CONTENT[index]
        self._readiness = {}
        self._mesh_patches: list | None = None
        self.steps = wx.ListBox(self)
        self.steps.SetName(i18n.text("access.workflow_steps"))
        self._steps_ideal_width = self.FromDIP(210)
        self.steps.SetMinSize(self.FromDIP(wx.Size(180, 180)))
        self.steps.SetMaxSize(self.FromDIP(wx.Size(270, -1)))
        self.path = wx.TextCtrl(self)
        self.form_panel = wx.Panel(self)
        self.form_sizer = wx.FlexGridSizer(0, 2, self.FromDIP(4), self.FromDIP(8))
        self.form_sizer.AddGrowableCol(1, 1)
        self.form_panel.SetSizer(self.form_sizer)
        self.form_controls = {}
        self.form_labels = []
        self.apply_fields_button = wx.Button(self, label=i18n.text("button.use_fields"))
        self.starter_button = wx.Button(self, label=i18n.text("button.load_starter"))
        self.hint = wx.StaticText(self, label="")
        self.hint.SetName(i18n.text("access.workflow_hint"))
        self.content = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_DONTWRAP)
        self.preview_text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP)
        self.preview_button = wx.Button(self, label=i18n.text("button.preview"))
        self.preview_all_button = wx.Button(self, label=i18n.text("button.preview_all"))
        self.apply_button = wx.Button(self, label=i18n.text("button.apply"))
        self.apply_all_button = wx.Button(self, label=i18n.text("button.apply_all"))
        self._labels = []
        self.path_label = wx.StaticText(self, label=i18n.text("workflow.path"))
        self._labels.append((self.path_label, "workflow.path"))
        left = wx.BoxSizer(wx.VERTICAL)
        self.steps_label = wx.StaticText(self, label=i18n.text("workflow.steps"))
        left.Add(self.steps_label, 0, wx.ALL, self.FromDIP(5))
        left.Add(self.steps, 1, wx.EXPAND | wx.ALL, self.FromDIP(5))
        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(self.path_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(5))
        right.Add(self.path, 0, wx.EXPAND | wx.ALL, self.FromDIP(5))
        right.Add(self.form_panel, 0, wx.EXPAND | wx.ALL, self.FromDIP(5))
        form_buttons = wx.WrapSizer(wx.HORIZONTAL)
        form_buttons.Add(self.starter_button, 0, wx.RIGHT | wx.BOTTOM, self.FromDIP(6))
        form_buttons.Add(self.apply_fields_button, 0, wx.BOTTOM, self.FromDIP(6))
        right.Add(form_buttons, 0, wx.EXPAND | wx.ALL, self.FromDIP(5))
        right.Add(self.hint, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(5))
        for label_key, control in (("workflow.contents", self.content),
                                   ("workflow.preview", self.preview_text)):
            label = wx.StaticText(self, label=i18n.text(label_key))
            self._labels.append((label, label_key))
            right.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(5))
            control.SetMinSize(self.FromDIP(wx.Size(-1, 110)))
            right.Add(control, 1, wx.EXPAND | wx.ALL, self.FromDIP(5))
        buttons = wx.WrapSizer(wx.HORIZONTAL)
        buttons.Add(self.preview_button, 0, wx.RIGHT, self.FromDIP(6))
        buttons.Add(self.preview_all_button, 0, wx.RIGHT, self.FromDIP(6))
        buttons.Add(self.apply_button, 0, wx.RIGHT, self.FromDIP(6))
        buttons.Add(self.apply_all_button, 0)
        right.Add(buttons, 0, wx.EXPAND | wx.ALL, self.FromDIP(5))
        root = wx.BoxSizer(wx.HORIZONTAL)
        root.Add(left, 0, wx.EXPAND)
        root.Add(right, 1, wx.EXPAND)
        self.SetSizer(root)
        self.SetAutoLayout(False)  # _fit_contents() keeps the column inside the visible width
        self.steps.Bind(wx.EVT_LISTBOX, self._select_step)
        self.apply_fields_button.Bind(wx.EVT_BUTTON, self._apply_form)
        self.starter_button.Bind(wx.EVT_BUTTON, self.load_starter_case)
        self.preview_button.Bind(wx.EVT_BUTTON, self.build_preview)
        self.preview_all_button.Bind(wx.EVT_BUTTON, self.preview_all)
        self.apply_button.Bind(wx.EVT_BUTTON, self.apply_changes)
        self.apply_all_button.Bind(wx.EVT_BUTTON, self.apply_all)
        self.apply_button.Enable(False)
        self.apply_button.SetToolTip(wx.ToolTip(i18n.text("workflow.apply_disabled")))
        self.set_language()
        self.set_case(self.case_root)

    def _context(self) -> tuple[str, str]:
        frame = self.GetTopLevelParent()
        raw = getattr(frame, "active_release", None)
        if callable(raw):
            try:
                label = str(raw())
            except Exception:
                label = "ESI v2312"
        else:
            label = "ESI v2312"
        lower = label.lower()
        edition = "foundation" if "foundation" in lower else "esi"
        token = label.split()[-1].strip()
        if (edition, token) in SUPPORTED:
            return edition, token
        return ("foundation", "12") if edition == "foundation" else ("esi", "v2312")

    def set_case(self, case_root: str | Path | None):
        self.case_root = Path(case_root).resolve() if case_root else None
        self._readiness = case_readiness(self.case_root, edition=self._context()[0],
                                         release=self._context()[1]) if self.case_root else {}
        if self.case_root:
            block = self.case_root / "system" / "blockMeshDict"
            if block.is_file():
                try:
                    found = parse_mesh_patches(read_text_info(block).text)
                    if found:
                        self._mesh_patches = found
                except (OSError, ValueError):
                    pass
        self.refresh_status()
        if self.steps.GetSelection() == wx.NOT_FOUND:
            self.steps.SetSelection(0)
            self._select_step(None)

    def _on_size(self, event):
        event.Skip()
        self._fit_contents()

    def _fit_contents(self):
        """Use exactly the visible width and scroll only vertically."""
        sizer = self.GetSizer()
        if sizer is None:
            return
        for _pass in range(2):  # the scrollbar may appear and take some of the width
            width, height = self.GetClientSize()
            if width > 0:
                target_steps = min(
                    self._steps_ideal_width,
                    max(self.FromDIP(160), width - self.FromDIP(240)),
                )
                self.steps.SetMinSize(wx.Size(target_steps, self.FromDIP(180)))
            self.SetVirtualSize(width, max(height, sizer.GetMinSize().height))
            sizer.SetDimension(self.CalcScrolledPosition(0, 0), self.GetVirtualSize())

    def set_diagnostics(self, diagnostics):
        self._diagnostics = list(diagnostics)
        self.refresh_status()

    def set_language(self):
        self.steps.SetName(i18n.text("access.workflow_steps"))
        self.hint.SetName(i18n.text("access.workflow_hint"))
        self.steps_label.SetLabel(i18n.text("workflow.steps"))
        for label, key in self._labels:
            label.SetLabel(i18n.text(key))
        self._fill_steps()
        self.preview_button.SetLabel(i18n.text("button.preview"))
        self.preview_all_button.SetLabel(i18n.text("button.preview_all"))
        self.apply_button.SetLabel(i18n.text("button.apply"))
        self.apply_all_button.SetLabel(i18n.text("button.apply_all"))
        self.apply_button.SetToolTip(wx.ToolTip(i18n.text("workflow.apply_disabled")))
        self.apply_fields_button.SetLabel(i18n.text("button.use_fields"))
        self.starter_button.SetLabel(i18n.text("button.load_starter"))
        for label, key in self.form_labels:
            label.SetLabel(i18n.text(key))
        self._show_hint()

    def refresh_status(self):
        selection = self.steps.GetSelection()
        if self.case_root:
            edition, release = self._context()
            self._readiness = case_readiness(self.case_root, edition=edition, release=release)
        self._fill_steps()
        if selection != wx.NOT_FOUND:
            self.steps.SetSelection(selection)
        self._show_hint()

    def _fill_steps(self):
        icons = {"ok": "[OK]", "warning": "[!]", "empty": "[ ]"}
        labels = []
        for key, relative in STEPS:
            state = self._step_state(relative)
            status = f"{icons[state]} {i18n.text('workflow.status.' + state)}"
            labels.append(f"{i18n.text(key)} · {status}")
        self.steps.Set(labels)
        widest = max((self.steps.GetTextExtent(label)[0] for label in labels), default=0)
        self._steps_ideal_width = max(
            self.FromDIP(180),
            min(self.FromDIP(265), widest + self.FromDIP(26)),
        )
        self._fit_contents()

    def _step_state(self, relative: str) -> str:
        if self.case_root is None:
            return "empty"
        key = next((step_key for step_key, rel in STEPS if rel == relative), "")
        item = self._readiness.get(key)
        has_diag = any(Path(d.file).as_posix() == relative
                       and d.severity in {"error", "warning"} for d in self._diagnostics)
        if has_diag and (item is None or item.state == "ready"):
            return "warning"
        return {"missing": "empty", "warning": "warning", "ready": "ok"}.get(
            item.state if item else "missing", "empty")

    def _show_hint(self):
        index = self.steps.GetSelection()
        if index == wx.NOT_FOUND:
            self.hint.SetLabel("")
            return
        key = STEPS[index][0]
        item = self._readiness.get(key)
        if item is None:
            self.hint.SetLabel("")
        elif item.state == "ready":
            self.hint.SetLabel(i18n.text("workflow.ready_hint"))
        else:
            reasons = "; ".join(item.reasons[:3])
            self.hint.SetLabel(i18n.text("workflow.needs_hint").format(reasons=reasons))
        self.hint.Wrap(max(200, self.hint.GetSize().width))

    def _select_step(self, _event):
        index = self.steps.GetSelection()
        if index == wx.NOT_FOUND:
            return
        key, relative = STEPS[index]
        self.path.SetValue(relative)
        target = self.case_root / relative if self.case_root else None
        self._original = None
        self._encoding, self._eol = "utf-8", "LF"
        current = STEP_CONTENT[index]
        if target and target.is_file() and not target.is_symlink():
            try:
                info = read_text_info(target)
                self._original = target.read_bytes()
                self._encoding, self._eol = info.encoding, info.eol
                current = info.text
            except (OSError, ValueError):
                self._original = None
                current = STEP_CONTENT[index]
        self.content.SetValue(current)
        self._build_form(index, current)
        self.preview_text.Clear()
        self._plan = None
        self._show_hint()

    def _build_form(self, index, text: str = ""):
        values = load_form_values(index, text)
        if index == 2 and self._mesh_patches:
            values["form.patch_name"] = self._mesh_patches[0].name
        self.form_sizer.Clear(True)
        self.form_controls.clear()
        self.form_labels.clear()
        for key, _default in FORM_FIELDS[index]:
            label = wx.StaticText(self.form_panel, label=i18n.text(key))
            control = wx.TextCtrl(self.form_panel, value=values[key])
            if any(token in key for token in ("length", "cells", "ranks", "time", "viscosity", "velocity")):
                control.Bind(wx.EVT_TEXT, self._validate_numeric)
            self.form_sizer.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
            self.form_sizer.Add(control, 1, wx.EXPAND)
            self.form_labels.append((label, key))
            self.form_controls[key] = control
        self.form_panel.Layout()
        self._fit_contents()

    def _validate_numeric(self, event=None):
        """O5: inline feedback for numeric form entries while typing."""
        control = event.GetEventObject() if event else None
        if control is None:
            return
        value = control.GetValue().strip()
        label = next((key for key, item in self.form_controls.items() if item is control), "")
        positive = not any(token in label for token in ("velocity", "viscosity"))
        number = r"\d+(?:\.\d+)" if positive else r"-?\d+(?:\.\d+)?"
        suffix = r"(?:\s+" + number + r"){0,2}" if "velocity" in label else ""
        ok = bool(re.fullmatch(number + suffix, value))
        control.SetBackgroundColour(wx.NullColour if ok else wx.Colour(255, 235, 235))
        control.Refresh()
        self.hint.SetLabel("" if ok else i18n.text("workflow.invalid_number"))
        event.Skip()

    def _apply_form(self, _event=None):
        values = {key: control.GetValue().strip() for key, control in self.form_controls.items()}
        index = self.steps.GetSelection()
        base = self._content_base()
        if index == 6:
            content = self._new_step_content(index, values)
        elif base:
            content = apply_form_values(index, base, values, load_form_values(index, base))
        else:
            content = self._new_step_content(index, values)
        if index == 0:
            found = parse_mesh_patches(content)
            if found:
                self._mesh_patches = found
        elif index == 2 and self._mesh_patches:
            body = top_list_body(content, "boundaryField", opening="{", closing="}")
            missing = [patch.name for patch in self._mesh_patches
                       if not re.search(rf"(?m)^\s*{re.escape(patch.name)}\s*\{{", body)]
            if missing:
                edition, release = self._context()
                spec = solver_spec(self._selected_solver(edition), edition=edition, release=release)
                if spec is not None:
                    content = sync_field_patches(content, self._mesh_patches, "U", spec,
                                                 inlet_velocity=values.get("form.velocity", "(1 0 0)"))
        self.content.SetValue(content)
        self.preview_text.Clear()
        self._plan = None

    def _selected_solver(self, edition: str) -> str:
        target = self.case_root / "system" / "controlDict" if self.case_root else None
        if target and target.is_file():
            try:
                text = read_text_info(target).text
            except (OSError, ValueError):
                text = ""
            key = "solver" if edition == "foundation" else "application"
            match = re.search(rf"(?m)^\s*{key}\s+(\S+)\s*;", text)
            if match:
                return match.group(1)
        return "incompressibleFluid" if edition == "foundation" else "simpleFoam"

    def _content_base(self) -> str:
        if self._original is not None and self.case_root is not None:
            try:
                return read_text_info(self.case_root / safe_relative_path(self.path.GetValue().strip())).text
            except (OSError, ValueError):
                return self._original.decode(self._encoding, "replace")
        return self.content.GetValue()

    def _new_step_content(self, index, values):
        if index == 6:
            edition, release = self._context()
            try:
                return build_allrun(edition, release, values["form.solver"],
                                    int(values["form.ranks"]),
                                    module=validate_module(values["form.module"]))
            except (ValueError, TypeError) as exc:
                wx.MessageBox(str(exc), i18n.text("workflow.title"), wx.OK | wx.ICON_WARNING, self)
                return ""
        # Steps 0-5 start from the complete, self-consistent v2312 starter case
        # and patch only the edited form entries (HO1).
        base = STEP_CONTENT[index]
        return apply_form_values(index, base, values, load_form_values(index, base))

    def load_starter_case(self, _event=None):
        """Populate a complete small case for the active solver before editing."""
        if self.case_root is None:
            return
        edition, release = self._context()
        solver = self._selected_solver(edition)
        if solver_spec(solver, edition=edition, release=release) is None:
            solver = "incompressibleFluid" if edition == "foundation" else "simpleFoam"
        patches = self._mesh_patches or default_patches()
        files = build_starter_case(solver, edition=edition, release=release, patches=patches)
        answer = wx.MessageBox(i18n.text("message.confirm_starter").format(solver=solver),
                               i18n.text("workflow.title"),
                               wx.YES_NO | wx.ICON_QUESTION, self)
        if answer != wx.YES:
            return
        for relative, text in files.items():
            target = self.case_root / relative
            original = target.read_bytes() if target.is_file() and not target.is_symlink() else None
            write_case_file(self.case_root, relative, encode_text(text, "utf-8", "LF"),
                            overwrite=original is not None,
                            expected_sha256=sha256_bytes(original) if original else None)
        frame = self.GetTopLevelParent()
        if hasattr(frame, "SetStatusText"):
            frame.SetStatusText(i18n.text("status.starter_loaded").format(solver=solver), 0)
        # The old findings describe files that were just replaced.
        self.set_diagnostics([])
        self._after_write()
        self._select_step(None)

    def _after_write(self):
        """Show files written by this pane in the case tree and in the step states."""
        self.set_case(self.case_root)
        tree = getattr(self.GetTopLevelParent(), "case_tree", None)
        if tree is not None:
            tree.scan(self.case_root, announce=False)

    def build_preview(self, _event=None):
        """O3 step 2 / HO7: preview the current step and enable Apply."""
        if self.case_root is None:
            return
        index = self.steps.GetSelection()
        op, original, relative = self._patch_for(index, self.content.GetValue())
        self._plan = PatchPlan(node_order=[op.node_id], ops=[op])
        originals = {relative: original} if original is not None else {}
        self.preview_text.SetValue(
            self._warnings_text(self.content.GetValue(), relative)
            + preview(self._plan, originals))
        self.apply_button.Enable(True)
        self.apply_button.SetToolTip(wx.ToolTip(i18n.text("button.apply")))

    def apply_changes(self, _event=None):
        """HO7: one confirmation, then status-bar report (no second dialog)."""
        if self._plan is None:
            self.build_preview()
        if self.case_root is None or self._plan is None:
            return
        answer = wx.MessageBox(i18n.text("message.confirm_write"), i18n.text("workflow.title"),
                               wx.YES_NO | wx.ICON_QUESTION, self)
        if answer != wx.YES:
            return
        current = {self._plan.ops[0].relpath: self._original} if self._original is not None else {}
        self._write_plan(self._plan, current)
        self._after_write()
