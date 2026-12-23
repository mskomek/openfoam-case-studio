"""Compatibility facade for the canonical Allrun draft generator (HO5/HO6)."""

from __future__ import annotations

from dataclasses import dataclass

from .openfoam_v2312.jobs import JobDraft, validate_draft
from .studio.run_prep import build_allrun


@dataclass(frozen=True)
class ScriptDraft:
    filename: str
    content: str


def generate_script(draft: JobDraft, *, module: str | None = None) -> ScriptDraft:
    """Generate the single canonical Allrun draft; never submit or execute it."""
    errors = validate_draft(draft)
    if errors:
        raise ValueError("; ".join(errors))
    if draft.submit:
        raise ValueError("job submission is not part of the standalone program")
    content = build_allrun("esi", "v2312", draft.solver, draft.ranks,
                           module="" if module is None else module)
    return ScriptDraft("Allrun", content)


__all__ = ["ScriptDraft", "generate_script", "JobDraft"]
