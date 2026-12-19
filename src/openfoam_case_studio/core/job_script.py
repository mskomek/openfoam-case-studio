"""Generate reviewable local job script drafts; never submit or execute them."""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass

from .openfoam_v2312.jobs import JobDraft, validate_draft


@dataclass(frozen=True)
class ScriptDraft:
    filename: str
    content: str


def generate_script(draft: JobDraft, *, module: str | None = None) -> ScriptDraft:
    errors = validate_draft(draft)
    if errors:
        raise ValueError("; ".join(errors))
    if draft.submit:
        raise ValueError("job submission is not part of the standalone program")
    ranks = draft.ranks
    module_name = module or draft.module
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", module_name) or ".." in module_name.split("/"):
        raise ValueError("environment module contains unsupported characters")
    case = shlex.quote(draft.case_path)
    lines = ["#!/bin/bash", "# Draft only: review site directives before use",
             f"# solver: {draft.solver}", f"# ranks: {ranks}",
             f"module load {module_name}", f"cd -- {case}"]
    lines.append(f"mpirun -np {ranks} {draft.solver} -parallel" if ranks > 1 else draft.solver)
    content = "\n".join(lines) + "\n"
    return ScriptDraft("Allrun.generated.sh", content)

