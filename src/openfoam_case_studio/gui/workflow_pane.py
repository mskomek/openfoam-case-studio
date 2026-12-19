"""Dockable Case Setup workflow with status, form, preview, and safe writes."""

from __future__ import annotations

from pathlib import Path

import wx

from openfoam_case_studio.core.case_io import safe_relative_path, write_case_file
from openfoam_case_studio.core.job_script import generate_script
from openfoam_case_studio.core.openfoam_core.safe_patch import sha256_bytes
from openfoam_case_studio.core.openfoam_v2312.jobs import JobDraft
from openfoam_case_studio.core.studio.patch_plan import PatchOp, PatchPlan, apply, preview
from . import i18n

STEPS = (
    ("workflow.geometry", "system/blockMeshDict", "FoamFile\n{ version 2.0; format ascii; class dictionary; object blockMeshDict; }\n\nvertices ();\nblocks ();\nboundary ();\n"),
    ("workflow.physics", "constant/transportProperties", "FoamFile\n{ version 2.0; format ascii; class dictionary; object transportProperties; }\n\ntransportModel Newtonian;\nnu [0 2 -1 0 0 0 0] 1e-05;\n"),
    ("workflow.boundary", "0/U", "FoamFile\n{ version 2.0; format ascii; class volVectorField; object U; }\n\ndimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\nboundaryField {}\n"),
    ("workflow.numerics", "system/fvSchemes", "FoamFile\n{ version 2.0; format ascii; class dictionary; object fvSchemes; }\n\nddtSchemes { default Euler; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; }\nlaplacianSchemes { default Gauss linear corrected; }\ninterpolationSchemes { default linear; }\nsnGradSchemes { default corrected; }\n"),
    ("workflow.solver", "system/controlDict", "FoamFile\n{ version 2.0; format ascii; class dictionary; object controlDict; }\n\napplication simpleFoam;\nstartFrom startTime;\nstopAt endTime;\nendTime 1000;\ndeltaT 1;\nwriteControl timeStep;\nwriteInterval 100;\n"),
    ("workflow.post", "system/functions", "functions\n{\n    // Add reviewed function-object settings here.\n}\n"),
    ("workflow.job", "Allrun.generated.sh", "#!/bin/bash\n# Draft only. Review the script before use.\ncd \"$(dirname \"$0\")\"\nblockMesh\nsimpleFoam\n"),
)
FORM_FIELDS = (
    (("form.length_x", "1"), ("form.length_y", "1"), ("form.length_z", "1"),
     ("form.cells_x", "10"), ("form.cells_y", "10"), ("form.cells_z", "10")),
    (("form.transport_model", "Newtonian"), ("form.viscosity", "1e-05")),
    (("form.patch_name", "inlet"), ("form.velocity", "(1 0 0)")),
    (("form.time_scheme", "Euler"),),
    (("form.solver", "simpleFoam"), ("form.end_time", "1000"),
     ("form.delta_t", "1"), ("form.write_interval", "100")),
    (("form.function_name", "sample"), ("form.function_type", "probes")),
    (("form.solver", "simpleFoam"), ("form.module", ""),
     ("form.ranks", "1"), ("form.walltime_min", "60")),
)


class WorkflowPane(wx.Panel):
    def __init__(self, parent, case_root: str | Path | None = None):
        super().__init__(parent)
        self.case_root = Path(case_root).resolve() if case_root else None
        self._diagnostics = []
        self._original: bytes | None = None
        self._plan: PatchPlan | None = None
        self.steps = wx.ListBox(self)
        self.steps.SetName(i18n.text("access.workflow_steps"))
        self.steps.SetMinSize(self.FromDIP(wx.Size(230, 180)))
        self.steps.SetMaxSize(self.FromDIP(wx.Size(235, -1)))
        self.path = wx.TextCtrl(self)
        self.form_panel = wx.Panel(self)
        self.form_sizer = wx.FlexGridSizer(0, 2, self.FromDIP(4), self.FromDIP(8))
        self.form_sizer.AddGrowableCol(1, 1)
        self.form_panel.SetSizer(self.form_sizer)
        self.form_controls = {}
        self.form_labels = []
        self.apply_fields_button = wx.Button(self, label=i18n.text("button.use_fields"))
        self.content = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_DONTWRAP)
        self.preview_text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP)
        self.preview_button = wx.Button(self, label=i18n.text("button.preview"))
        self.apply_button = wx.Button(self, label=i18n.text("button.apply"))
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
        right.Add(self.apply_fields_button, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(5))
        for label_key, control in (("workflow.contents", self.content),
                                   ("workflow.preview", self.preview_text)):
            label = wx.StaticText(self, label=i18n.text(label_key))
            self._labels.append((label, label_key))
            right.Add(label, 0,
                      wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(5))
            right.Add(control, 1 if control is not self.path else 0,
                      wx.EXPAND | wx.ALL, self.FromDIP(5))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.Add(self.preview_button, 0, wx.RIGHT, self.FromDIP(6))
        buttons.Add(self.apply_button)
        right.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(5))
        root = wx.BoxSizer(wx.HORIZONTAL)
        root.Add(left, 0, wx.EXPAND)
        root.Add(right, 1, wx.EXPAND)
        self.SetSizer(root)
        self.steps.Bind(wx.EVT_LISTBOX, self._select_step)
        self.apply_fields_button.Bind(wx.EVT_BUTTON, self._apply_form)
        self.preview_button.Bind(wx.EVT_BUTTON, self.build_preview)
        self.apply_button.Bind(wx.EVT_BUTTON, self.apply_changes)
        self.set_language()
        self.set_case(self.case_root)

    def set_case(self, case_root: str | Path | None):
        self.case_root = Path(case_root).resolve() if case_root else None
        self.refresh_status()
        if self.steps.GetSelection() == wx.NOT_FOUND:
            self.steps.SetSelection(0)
            self._select_step(None)

    def set_diagnostics(self, diagnostics):
        self._diagnostics = list(diagnostics)
        self.refresh_status()

    def set_language(self):
        self.steps.SetName(i18n.text("access.workflow_steps"))
        self.steps_label.SetLabel(i18n.text("workflow.steps"))
        for label, key in self._labels:
            label.SetLabel(i18n.text(key))
        self._fill_steps()
        self.preview_button.SetLabel(i18n.text("button.preview"))
        self.apply_button.SetLabel(i18n.text("button.apply"))
        self.apply_fields_button.SetLabel(i18n.text("button.use_fields"))
        for label, key in self.form_labels:
            label.SetLabel(i18n.text(key))

    def refresh_status(self):
        selection = self.steps.GetSelection()
        self._fill_steps()
        if selection != wx.NOT_FOUND:
            self.steps.SetSelection(selection)

    def _fill_steps(self):
        labels = []
        for key, relative, _content in STEPS:
            state = self._step_state(relative)
            labels.append(f"{i18n.text(key)}  ·  {i18n.text('workflow.status.' + state)}")
        self.steps.Set(labels)

    def _step_state(self, relative: str) -> str:
        if self.case_root is None or not (self.case_root / relative).is_file():
            return "empty"
        warning = any(Path(item.file).as_posix() == relative and item.severity in {"error", "warning"}
                      for item in self._diagnostics)
        return "warning" if warning else "ok"

    def _select_step(self, _event):
        index = self.steps.GetSelection()
        if index == wx.NOT_FOUND:
            return
        key, relative, content = STEPS[index]
        self._build_form(index)
        self.path.SetValue(relative)
        target = self.case_root / relative if self.case_root else None
        try:
            self._original = target.read_bytes() if target and target.is_file() and not target.is_symlink() else None
            current = self._original.decode("utf-8", "replace") if self._original is not None else content
        except OSError:
            self._original = None
            current = content
        self.content.SetValue(current)
        self.preview_text.Clear()
        self._plan = None

    def _build_form(self, index):
        self.form_sizer.Clear(True)
        self.form_controls.clear()
        self.form_labels.clear()
        for key, default in FORM_FIELDS[index]:
            label = wx.StaticText(self.form_panel, label=i18n.text(key))
            control = wx.TextCtrl(self.form_panel, value=default)
            self.form_sizer.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
            self.form_sizer.Add(control, 1, wx.EXPAND)
            self.form_labels.append((label, key))
            self.form_controls[key] = control
        self.form_panel.Layout()
        self.Layout()

    def _apply_form(self, _event=None):
        values = {key: control.GetValue().strip() for key, control in self.form_controls.items()}
        index = self.steps.GetSelection()
        if index == 0:
            lx, ly, lz = (values[f"form.length_{axis}"] for axis in "xyz")
            nx, ny, nz = (values[f"form.cells_{axis}"] for axis in "xyz")
            content = ("FoamFile\n{ version 2.0; format ascii; class dictionary; object blockMeshDict; }\n\n"
                       f"convertToMeters 1;\nvertices ((0 0 0) ({lx} 0 0) ({lx} {ly} 0) (0 {ly} 0) "
                       f"(0 0 {lz}) ({lx} 0 {lz}) ({lx} {ly} {lz}) (0 {ly} {lz}));\n"
                       f"blocks (hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1));\n"
                       "edges ();\nboundary ();\nmergePatchPairs ();\n")
        elif index == 1:
            model, viscosity = values["form.transport_model"], values["form.viscosity"]
            content = ("FoamFile\n{ version 2.0; format ascii; class dictionary; object transportProperties; }\n\n"
                       f"transportModel {model};\nnu [0 2 -1 0 0 0 0] {viscosity};\n")
        elif index == 2:
            patch, velocity = values["form.patch_name"], values["form.velocity"]
            content = ("FoamFile\n{ version 2.0; format ascii; class volVectorField; object U; }\n\n"
                       "dimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\n"
                       f"boundaryField {{ {patch} {{ type fixedValue; value uniform {velocity}; }} }}\n")
        elif index == 3:
            scheme = values["form.time_scheme"]
            content = ("FoamFile\n{ version 2.0; format ascii; class dictionary; object fvSchemes; }\n\n"
                       f"ddtSchemes {{ default {scheme}; }}\ngradSchemes {{ default Gauss linear; }}\n"
                       "divSchemes { default none; }\nlaplacianSchemes { default Gauss linear corrected; }\n"
                       "interpolationSchemes { default linear; }\nsnGradSchemes { default corrected; }\n")
        elif index == 4:
            content = ("FoamFile\n{ version 2.0; format ascii; class dictionary; object controlDict; }\n\n"
                       f"application {values['form.solver']};\nstartFrom startTime;\nstopAt endTime;\n"
                       f"endTime {values['form.end_time']};\ndeltaT {values['form.delta_t']};\n"
                       f"writeControl timeStep;\nwriteInterval {values['form.write_interval']};\n")
        elif index == 5:
            content = ("functions\n{\n"
                       f"    {values['form.function_name']} {{ type {values['form.function_type']}; "
                       "libs (\"libfieldFunctionObjects.so\"); writeControl writeTime; }\n}\n")
        else:
            try:
                draft = JobDraft(self.case_root.name if self.case_root else "case",
                                 values["form.solver"], values["form.module"],
                                 int(values["form.ranks"]), int(values["form.walltime_min"]))
                content = generate_script(draft).content
            except (ValueError, TypeError) as exc:
                wx.MessageBox(str(exc), i18n.text("workflow.title"), wx.OK | wx.ICON_WARNING, self)
                return
        self.content.SetValue(content)
        self.preview_text.Clear()
        self._plan = None

    def build_preview(self, _event=None):
        if self.case_root is None:
            return
        relative = self.path.GetValue().strip()
        safe = safe_relative_path(relative)
        target = self.case_root / safe
        self._original = target.read_bytes() if target.is_file() and not target.is_symlink() else None
        new_bytes = self.content.GetValue().encode("utf-8")
        action = "replace" if self._original is not None else "create"
        op = PatchOp(node_id=STEPS[self.steps.GetSelection()][0], tool="Case Studio form",
                     relpath=relative, action=action, new_bytes=new_bytes,
                     expected_sha256=sha256_bytes(self._original) if self._original is not None else None)
        self._plan = PatchPlan(node_order=[op.node_id], ops=[op])
        originals = {relative: self._original} if self._original is not None else {}
        self.preview_text.SetValue(preview(self._plan, originals))

    def apply_changes(self, _event=None):
        if self._plan is None:
            self.build_preview()
        if self.case_root is None or self._plan is None:
            return
        answer = wx.MessageBox(i18n.text("message.confirm_write"), i18n.text("workflow.title"),
                              wx.YES_NO | wx.ICON_QUESTION, self)
        if answer != wx.YES:
            return
        relative = self.path.GetValue().strip()
        current = {relative: self._original} if self._original is not None else {}
        changed = apply(self._plan, current)
        write_case_file(self.case_root, relative, changed[relative],
                        overwrite=self._original is not None,
                        expected_sha256=sha256_bytes(self._original) if self._original is not None else None)
        wx.MessageBox(i18n.text("message.saved"), i18n.text("app.title"),
                      wx.OK | wx.ICON_INFORMATION, self)
        self.set_case(self.case_root)
