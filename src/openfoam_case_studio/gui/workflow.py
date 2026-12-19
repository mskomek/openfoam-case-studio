"""Guided dictionary forms with preview and guarded safe-patch writes."""

from __future__ import annotations

from pathlib import Path

import wx

from openfoam_case_studio.core.case_io import safe_relative_path, write_case_file
from openfoam_case_studio.core.openfoam_core.safe_patch import sha256_bytes
from openfoam_case_studio.core.studio.patch_plan import PatchOp, PatchPlan, apply, preview
from . import i18n

STEP_KEYS = ("workflow.geometry", "workflow.physics", "workflow.boundary",
             "workflow.numerics", "workflow.solver", "workflow.post")
STEP_CONTENT = (
    ("system/blockMeshDict", "FoamFile\n{ version 2.0; format ascii; class dictionary; object blockMeshDict; }\n\nvertices ();\nblocks ();\nboundary ();\n"),
    ("constant/transportProperties", "FoamFile\n{ version 2.0; format ascii; class dictionary; object transportProperties; }\n\ntransportModel Newtonian;\nnu [0 2 -1 0 0 0 0] 1e-05;\n"),
    ("0/U", "FoamFile\n{ version 2.0; format ascii; class volVectorField; object U; }\n\ndimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\nboundaryField {}\n"),
    ("system/fvSchemes", "FoamFile\n{ version 2.0; format ascii; class dictionary; object fvSchemes; }\n\nddtSchemes { default Euler; }\ngradSchemes { default Gauss linear; }\ndivSchemes { default none; }\nlaplacianSchemes { default Gauss linear corrected; }\ninterpolationSchemes { default linear; }\nsnGradSchemes { default corrected; }\n"),
    ("system/controlDict", "FoamFile\n{ version 2.0; format ascii; class dictionary; object controlDict; }\n\napplication simpleFoam;\nstartFrom startTime;\nstopAt endTime;\nendTime 1000;\ndeltaT 1;\nwriteControl timeStep;\nwriteInterval 100;\n"),
    ("system/functions", "functions\n{\n    // Add reviewed function-object settings here.\n}\n"),
)


class WorkflowDialog(wx.Dialog):
    def __init__(self, parent, case_root: str | Path):
        super().__init__(parent, title=i18n.text("workflow.title"), size=wx.Size(850, 680))
        self.case_root = Path(case_root).resolve()
        self._original: bytes | None = None
        self._plan: PatchPlan | None = None
        root = wx.BoxSizer(wx.VERTICAL)
        self.step = wx.Choice(self, choices=[i18n.text(key) for key in STEP_KEYS])
        self.step.SetSelection(0)
        self.target = wx.TextCtrl(self)
        self.content = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_DONTWRAP)
        self.preview_text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP)
        labels = ("workflow.step", "workflow.path", "workflow.contents", "workflow.preview")
        for label_key, control in zip(labels, (self.step, self.target, self.content, self.preview_text)):
            label = i18n.text(label_key)
            root.Add(wx.StaticText(self, label=label), 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(8))
            root.Add(control, 1 if control in (self.content, self.preview_text) else 0,
                     wx.EXPAND | wx.ALL, self.FromDIP(6))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        preview_button = wx.Button(self, label=i18n.text("button.preview"))
        write_button = wx.Button(self, label=i18n.text("button.apply"))
        close_button = wx.Button(self, wx.ID_CANCEL, i18n.text("button.close"))
        buttons.Add(preview_button, 0, wx.RIGHT, self.FromDIP(8))
        buttons.Add(write_button, 0, wx.RIGHT, self.FromDIP(8))
        buttons.Add(close_button)
        root.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(8))
        self.SetSizer(root)
        self.step.Bind(wx.EVT_CHOICE, self._select_step)
        preview_button.Bind(wx.EVT_BUTTON, self.build_preview)
        write_button.Bind(wx.EVT_BUTTON, self.apply_changes)
        self._select_step(None)

    def _select_step(self, _event):
        index = self.step.GetSelection()
        target, content = STEP_CONTENT[index]
        self.target.SetValue(target)
        self.content.SetValue(content)
        self._plan = None
        self.preview_text.Clear()

    def build_preview(self, _event=None):
        relative = self.target.GetValue().strip()
        safe_path = safe_relative_path(relative)
        path = self.case_root / safe_path
        self._original = path.read_bytes() if path.is_file() and not path.is_symlink() else None
        new_bytes = self.content.GetValue().encode("utf-8")
        action = "replace" if self._original is not None else "create"
        op = PatchOp(node_id=STEP_KEYS[self.step.GetSelection()], tool="Case Studio form",
                     relpath=relative, action=action, new_bytes=new_bytes,
                     expected_sha256=sha256_bytes(self._original) if self._original is not None else None)
        self._plan = PatchPlan(node_order=[op.node_id], ops=[op])
        originals = {relative: self._original} if self._original is not None else {}
        self.preview_text.SetValue(preview(self._plan, originals))

    def apply_changes(self, _event=None):
        if self._plan is None:
            self.build_preview()
        if not self._plan:
            return
        answer = wx.MessageBox(i18n.text("message.confirm_write"), i18n.text("workflow.title"),
                              wx.YES_NO | wx.ICON_QUESTION, self)
        if answer != wx.YES:
            return
        relative = self.target.GetValue().strip()
        current = {relative: self._original} if self._original is not None else {}
        changed = apply(self._plan, current)
        write_case_file(self.case_root, relative, changed[relative],
                        overwrite=self._original is not None,
                        expected_sha256=sha256_bytes(self._original) if self._original is not None else None)
        wx.MessageBox(i18n.text("message.saved"), i18n.text("app.title"), wx.OK | wx.ICON_INFORMATION, self)
        self.EndModal(wx.ID_OK)
