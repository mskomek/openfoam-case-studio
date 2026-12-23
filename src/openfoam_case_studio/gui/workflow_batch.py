"""HO7: one-preview / one-confirmation batch writes for Case Setup."""

from __future__ import annotations

import wx

from openfoam_case_studio.core.case_io import (
    read_text_info, safe_relative_path, write_case_file,
)
from openfoam_case_studio.core.cluster_paths import path_warnings
from openfoam_case_studio.core.openfoam_core.safe_patch import sha256_bytes
from openfoam_case_studio.core.studio.form_sync import STEPS
from openfoam_case_studio.core.studio.patch_plan import PatchOp, PatchPlan, apply, preview
from openfoam_case_studio.core.text_encoding import encode_text
from . import i18n


class WorkflowBatchMixin:
    """Composed into WorkflowPane; owns multi-file preview and save-together."""

    def _patch_for(self, index: int, text: str) -> tuple[PatchOp, bytes | None, str]:
        relative = STEPS[index][1]
        target = self.case_root / safe_relative_path(relative)
        original = None
        encoding, eol = "utf-8", "LF"
        if target.is_file() and not target.is_symlink():
            info = read_text_info(target)
            original = target.read_bytes()
            encoding, eol = info.encoding, info.eol
        op = PatchOp(node_id=STEPS[index][0], tool="Case Studio form",
                     relpath=relative, action="replace" if original else "create",
                     new_bytes=encode_text(text, encoding, eol),
                     expected_sha256=sha256_bytes(original) if original else None)
        return op, original, relative

    def _warnings_text(self, text: str, relative: str) -> str:
        return "".join(f"// {relative}: {item}\n" for item in path_warnings(text))

    def preview_all(self, _event=None):
        """HO7: one combined preview of all seven Case Setup files."""
        if self.case_root is None:
            return
        ops: list[PatchOp] = []
        originals: dict[str, bytes | None] = {}
        blocks: list[str] = []
        for index in range(len(STEPS)):
            relative = STEPS[index][1]
            target = self.case_root / safe_relative_path(relative)
            text = (self.content.GetValue() if index == self.steps.GetSelection()
                    else (read_text_info(target).text if target.is_file() and not target.is_symlink()
                          else self._step_content(index)))
            op, original, _ = self._patch_for(index, text)
            ops.append(op)
            if original is not None:
                originals[relative] = original
            blocks.append(
                f"# {relative}\n{self._warnings_text(text, relative)}"
                + preview(PatchPlan([op.node_id], [op]), originals))
        self._plan = PatchPlan(node_order=[op.node_id for op in ops], ops=ops)
        self.preview_text.SetValue("\n".join(blocks))
        self.apply_button.Enable(True)

    def _write_plan(self, plan: PatchPlan, current: dict[str, bytes | None]) -> int:
        changed = apply(plan, current)
        written = 0
        for relative, payload in changed.items():
            original = current.get(relative)
            write_case_file(self.case_root, relative, payload,
                            overwrite=original is not None,
                            expected_sha256=sha256_bytes(original) if original is not None else None)
            written += 1
        frame = self.GetTopLevelParent()
        if hasattr(frame, "SetStatusText"):
            frame.SetStatusText(i18n.text("status.saved_count").format(count=written), 0)
        return written

    def apply_all(self, _event=None):
        """HO7: one confirmation for all seven files, then status-bar report."""
        if self.case_root is None:
            return
        self.preview_all()
        answer = wx.MessageBox(i18n.text("message.confirm_write"), i18n.text("workflow.title"),
                               wx.YES_NO | wx.ICON_QUESTION, self)
        if answer != wx.YES:
            return
        current: dict[str, bytes | None] = {}
        for op in self._plan.ops:
            target = self.case_root / safe_relative_path(op.relpath)
            current[op.relpath] = (target.read_bytes()
                                   if target.is_file() and not target.is_symlink() else None)
        self._write_plan(self._plan, current)
        self.set_case(self.case_root)


__all__ = ["WorkflowBatchMixin"]
