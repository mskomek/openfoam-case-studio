"""Local script-draft generator. It saves a file and never runs it."""

from __future__ import annotations

from pathlib import Path

import wx

from openfoam_case_studio.core.job_script import generate_script
from openfoam_case_studio.core.openfoam_v2312.jobs import JobDraft
from . import i18n


class JobScriptDialog(wx.Dialog):
    def __init__(self, parent, case_root: str | Path):
        super().__init__(parent, title=i18n.text("job.title"), size=wx.Size(650, 520))
        self.case_root = Path(case_root)
        self.case_path = wx.TextCtrl(self, value=self.case_root.name)
        self.solver = wx.Choice(self, choices=["simpleFoam", "icoFoam", "pimpleFoam", "chtMultiRegionSimpleFoam"])
        self.solver.SetSelection(0)
        self.module = wx.TextCtrl(self, value="")
        self.ranks = wx.SpinCtrl(self, min=1, max=512, initial=1)
        self.walltime = wx.SpinCtrl(self, min=1, max=10080, initial=60)
        self.preview = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP)
        root = wx.BoxSizer(wx.VERTICAL)
        for label_key, control in (("job.case", self.case_path), ("job.solver", self.solver),
                                   ("job.module", self.module), ("job.ranks", self.ranks),
                                   ("job.walltime", self.walltime), ("workflow.preview", self.preview)):
            root.Add(wx.StaticText(self, label=i18n.text(label_key)), 0, wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(8))
            root.Add(control, 1 if control is self.preview else 0,
                     wx.EXPAND | wx.ALL, self.FromDIP(6))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        preview_button = wx.Button(self, label=i18n.text("button.preview"))
        save_button = wx.Button(self, label=i18n.text("job.save"))
        close_button = wx.Button(self, wx.ID_CANCEL, i18n.text("button.close"))
        for button in (preview_button, save_button, close_button):
            buttons.Add(button, 0, wx.RIGHT, self.FromDIP(8))
        root.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(8))
        self.SetSizer(root)
        preview_button.Bind(wx.EVT_BUTTON, self.build_preview)
        save_button.Bind(wx.EVT_BUTTON, self.save_draft)

    def build_preview(self):
        draft = JobDraft(self.case_path.GetValue(), self.solver.GetStringSelection(),
                         self.module.GetValue(), self.ranks.GetValue(), self.walltime.GetValue())
        self.preview.SetValue(generate_script(draft).content)

    def save_draft(self, _event=None):
        try:
            self.build_preview()
        except ValueError as exc:
            wx.MessageBox(str(exc), i18n.text("job.title"), wx.OK | wx.ICON_ERROR, self)
            return
        dlg = wx.FileDialog(self, i18n.text("job.save"), defaultFile="Allrun.generated.sh",
                            wildcard="Shell script|*.sh|All files|*.*",
                            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT)
        if dlg.ShowModal() == wx.ID_OK:
            Path(dlg.GetPath()).write_text(self.preview.GetValue(), encoding="utf-8", newline="")
            self.EndModal(wx.ID_OK)
        dlg.Destroy()
