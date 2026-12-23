"""HC4: one Prepare-to-run view with honest checks and save-together drafts."""

from __future__ import annotations

from pathlib import Path

import wx

from openfoam_case_studio.core.case_io import atomic_write_bytes
from openfoam_case_studio.core.studio.run_prep import prepare_to_run, validate_module
from openfoam_case_studio.core.text_encoding import encode_text
from . import i18n


class PrepareRunDialog(wx.Dialog):
    """Local/HPC draft preparation. Never submits, runs SSH or invents site values."""

    def __init__(self, parent, case_root: str | Path, *, edition: str = "esi",
                 release: str = "v2312", solver: str = "simpleFoam"):
        super().__init__(parent, title=i18n.text("prepare.title"),
                         size=parent.FromDIP(wx.Size(720, 600)))
        self.case_root = Path(case_root)
        self.edition, self.release, self.solver = edition, release, solver
        self.draft = None
        self.target = wx.Choice(self, choices=["local", "hpc"])
        self.target.SetSelection(0)
        self.cores = wx.SpinCtrl(self, min=1, max=512, initial=1)
        self.nodes = wx.SpinCtrl(self, min=1, max=64, initial=1)
        self.time = wx.SpinCtrl(self, min=1, max=10080, initial=60)
        self.module = wx.TextCtrl(self, value="")
        self.checks_text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.warnings_text = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.preview = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP)
        self.status = wx.StaticText(self, label="")
        root = wx.BoxSizer(wx.VERTICAL)
        row = wx.FlexGridSizer(0, 4, self.FromDIP(4), self.FromDIP(8))
        for key, control in (("prepare.target", self.target), ("prepare.cores", self.cores),
                             ("prepare.nodes", self.nodes), ("prepare.time", self.time)):
            row.Add(wx.StaticText(self, label=i18n.text(key)), 0, wx.ALIGN_CENTER_VERTICAL)
            row.Add(control, 0, wx.EXPAND)
        row.Add(wx.StaticText(self, label=i18n.text("prepare.module")), 0, wx.ALIGN_CENTER_VERTICAL)
        row.Add(self.module, 1, wx.EXPAND)
        root.Add(row, 0, wx.ALL | wx.EXPAND, self.FromDIP(8))
        for key, control in (("prepare.checks", self.checks_text),
                             ("prepare.warnings", self.warnings_text),
                             ("workflow.preview", self.preview)):
            root.Add(wx.StaticText(self, label=i18n.text(key)), 0,
                     wx.LEFT | wx.RIGHT | wx.TOP, self.FromDIP(6))
            root.Add(control, 1, wx.EXPAND | wx.ALL, self.FromDIP(6))
        root.Add(self.status, 0, wx.LEFT | wx.BOTTOM, self.FromDIP(8))
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        refresh = wx.Button(self, label=i18n.text("button.refresh_checks"))
        save = wx.Button(self, wx.ID_OK, i18n.text("prepare.save"))
        cancel = wx.Button(self, wx.ID_CANCEL, i18n.text("button.close"))
        for button in (refresh, save, cancel):
            buttons.Add(button, 0, wx.RIGHT, self.FromDIP(8))
        root.Add(buttons, 0, wx.ALIGN_RIGHT | wx.ALL, self.FromDIP(8))
        self.SetSizer(root)
        refresh.Bind(wx.EVT_BUTTON, self.refresh)
        save.Bind(wx.EVT_BUTTON, self.save_all)
        self.target.Bind(wx.EVT_CHOICE, self.refresh)
        for control in (self.cores, self.nodes, self.time):
            control.Bind(wx.EVT_SPINCTRL, self.refresh)
        self.refresh()

    def _params(self) -> dict:
        return {
            "target": self.target.GetStringSelection(),
            "cores": self.cores.GetValue(),
            "nodes": self.nodes.GetValue(),
            "time_minutes": self.time.GetValue(),
            "solver": self.solver,
            "module": self.module.GetValue().strip(),
            "edition": self.edition,
            "release": self.release,
        }

    def refresh(self, _event=None):
        try:
            validate_module(self.module.GetValue())
            self.draft = prepare_to_run(self.case_root, **self._params())
        except (OSError, ValueError) as exc:
            self.draft = None
            self.status.SetLabel(str(exc))
            self.checks_text.SetValue(i18n.text("prepare.error"))
            self.warnings_text.Clear()
            self.preview.Clear()
            return
        marks = [_format_check(item) for item in self.draft.checks]
        self.checks_text.SetValue("\n".join(marks))
        self.warnings_text.SetValue("\n".join(self.draft.warnings)
                                    if self.draft.warnings else i18n.text("prepare.no_warnings"))
        sections = [f"# {rel}\n{text.rstrip()}" for rel, text in self.draft.files.items()]
        self.preview.SetValue("\n\n".join(sections) + "\n")
        self.status.SetLabel(i18n.text("prepare.draft_only"))

    def save_all(self, event):
        self.refresh()
        if self.draft is None:
            return
        existing = self.case_root / "Allrun"
        if existing.is_file():
            answer = wx.MessageBox(i18n.text("prepare.replace_allrun"),
                                   i18n.text("prepare.title"),
                                   wx.YES_NO | wx.ICON_QUESTION, self)
            if answer != wx.YES:
                return
        try:
            for rel, text in self.draft.files.items():
                target = self.case_root / rel
                atomic_write_bytes(target, encode_text(text, "utf-8", "LF"))
        except (OSError, ValueError) as exc:
            wx.MessageBox(f"{i18n.text('message.save_failed')}\n{exc}",
                          i18n.text("prepare.title"), wx.OK | wx.ICON_ERROR, self)
            return
        frame = self.GetParent()
        if hasattr(frame, "SetStatusText"):
            frame.SetStatusText(i18n.text("prepare.saved").format(
                count=len(self.draft.files)), 0)
        event.Skip()


def _format_check(item) -> str:
    mark = "OK" if item.ok else "FAIL"
    return f"[{mark}] {item.name}: {item.message}"


__all__ = ["PrepareRunDialog"]
