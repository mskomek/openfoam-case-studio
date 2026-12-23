"""Single job-draft dialog backed by Prepare-to-run (HO5)."""

from __future__ import annotations

from .prepare_dialog import PrepareRunDialog

JobScriptDialog = PrepareRunDialog

__all__ = ["JobScriptDialog", "PrepareRunDialog"]
