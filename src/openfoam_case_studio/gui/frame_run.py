"""Release context and Prepare-to-run entry point composed into OpenFoamFrame."""

from __future__ import annotations

import re

from openfoam_case_studio.core.case_io import read_text_info
from .job_dialog import JobScriptDialog


class FrameRunMixin:
    """Exact-version selection and local/HPC draft preparation."""

    def active_release(self) -> str:
        """Return the exact release token of the selected distribution/release."""
        label = self.release_choice.GetValue()
        return label.split()[-1] if label else "v2312"

    def active_edition(self) -> str:
        return "foundation" if "foundation" in self.release_choice.GetValue().lower() else "esi"

    def active_solver(self) -> str:
        target = self._root / "system" / "controlDict" if self._root else None
        if target and target.is_file():
            try:
                text = read_text_info(target).text
            except (OSError, ValueError):
                text = ""
            key = "solver" if self.active_edition() == "foundation" else "application"
            match = re.search(rf"(?m)^\s*{key}\s+(\S+)\s*;", text)
            if match:
                return match.group(1).strip('"')
        return "incompressibleFluid" if self.active_edition() == "foundation" else "simpleFoam"

    def generate_job_script(self):
        """HC4/HO5: one Prepare-to-run dialog for local and HPC drafts."""
        if self._root is None:
            self._open_case_dialog()
            return
        dialog = JobScriptDialog(self, self._root, edition=self.active_edition(),
                                 release=self.active_release(), solver=self.active_solver())
        dialog.ShowModal()
        dialog.Destroy()


__all__ = ["FrameRunMixin"]
