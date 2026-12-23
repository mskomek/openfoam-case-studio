"""HC3/HC4/HO5/HO6: cluster-safe paths, unified Allrun and Prepare-to-run checks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from openfoam_case_studio.core.cluster_paths import path_warnings
from openfoam_case_studio.core.lint import lint_case
from openfoam_case_studio.core.studio.readiness import case_readiness

_INCLUDE = re.compile(r"(?m)^\s*#include(?:Func|Etc)?\s+[\"<]([^\">]+)[\">]")
_DRIVE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]")
_EXEC = re.compile(r"#(?:calc|eval|codestream)\b")
_MODULE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/-]*$")
_TEMPLATE = Path(__file__).resolve().parents[2] / "templates" / "openfoam_v2312_slurm.tpl"


@dataclass(frozen=True)
class RunCheck:
    name: str
    ok: bool
    message: str


@dataclass(frozen=True)
class RunDraft:
    target: str
    files: dict[str, str]
    checks: list[RunCheck] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(item.ok for item in self.checks)


def validate_module(module: str) -> str:
    """An empty module is valid; a non-empty module must be a safe site token."""
    value = module.strip()
    if not value:
        return ""
    if not _MODULE.fullmatch(value) or ".." in value.split("/"):
        raise ValueError("environment module contains unsupported characters")
    return value


def build_allrun(edition: str, release: str, solver: str, ranks: int, *,
                 module: str = "", parallel: bool | None = None) -> str:
    """HO5/HO6: single canonical Allrun that stops at the first failing step."""
    if edition not in {"esi", "foundation"}:
        raise ValueError("unsupported edition")
    if not isinstance(ranks, int) or isinstance(ranks, bool) or ranks < 1 or ranks > 512:
        raise ValueError("ranks must be an integer between 1 and 512")
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.+-]*", solver):
        raise ValueError("solver is not a safe OpenFOAM word")
    clean_module = validate_module(module)
    use_parallel = (ranks > 1) if parallel is None else parallel
    command = (f"foamRun -solver {solver}" if edition == "foundation" else solver)
    lines = [
        "#!/bin/bash",
        "set -e",
        "# Draft only: review the site OpenFOAM environment before running.",
        f"# solver: {solver}",
        f"# ranks: {ranks}",
    ]
    if clean_module:
        lines.append(f"module load {clean_module}")
    else:
        lines.append("# TODO: module load <SITE_APPROVED_OPENFOAM_MODULE>")
    lines.append("")
    lines.append("blockMesh")
    if use_parallel:
        lines.extend(["", "decomposePar -force",
                      f"mpirun -np {ranks} {command} -parallel", "", "reconstructPar"])
    else:
        lines.extend(["", command])
    return "\n".join(lines) + "\n"


def build_slurm_draft(nodes: int, ntasks: int, time_minutes: int) -> str:
    """HC4: site-neutral Slurm draft; no invented account, partition or module."""
    for name, value in (("nodes", nodes), ("ntasks", ntasks), ("time_minutes", time_minutes)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    text = _TEMPLATE.read_text(encoding="utf-8")
    text = text.replace("{{nodes}}", str(nodes)).replace("{{ntasks}}", str(ntasks))
    hours, minutes = divmod(time_minutes, 60)
    text = text.replace("{{time_limit}}", f"{hours:02d}:{minutes:02d}:00")
    return text


def _referenced_missing(root: Path) -> list[str]:
    missing: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.suffix in {".png", ".jpg", ".gz"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        for match in _INCLUDE.finditer(text):
            raw = match.group(1)
            if raw.startswith(("/",)) or _DRIVE.search(raw) or ".." in Path(raw).parts:
                missing.append(f"{path.relative_to(root).as_posix()}: unsafe include {raw}")
                continue
            if "#includeFunc" in match.group(0):
                continue  # packaged Foundation function config, resolved from FOAM_ETC
            candidates = ((path.parent / raw).resolve(), (root / raw).resolve())
            if not any(candidate.is_relative_to(root) and candidate.is_file()
                       for candidate in candidates):
                missing.append(f"{path.relative_to(root).as_posix()}: missing include {raw}")
    return missing


def prepare_to_run(root: str | Path, *, target: str, cores: int, nodes: int,
                   time_minutes: int, solver: str, module: str = "",
                   edition: str = "esi", release: str = "v2312") -> RunDraft:
    """Assemble a reviewable save-together bundle with honest checks (HC4)."""
    if target not in {"local", "hpc"}:
        raise ValueError("target must be 'local' or 'hpc'")
    base = Path(root).resolve()
    if not base.is_dir():
        raise NotADirectoryError(base)
    checks: list[RunCheck] = []
    warnings: list[str] = []
    missing = _referenced_missing(base)
    checks.append(RunCheck("Referenced files", not missing,
                           "All case-relative includes exist." if not missing
                           else "; ".join(missing[:4])))
    unattended: list[str] = []
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.is_symlink() or path.suffix in {".png", ".jpg", ".gz"}:
            continue
        rel = path.relative_to(base).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        warnings.extend(f"{rel}: {item}" for item in path_warnings(text))
        if _EXEC.search(text):
            unattended.append(f"{rel}: executable directive needs manual review")
    allrun = base / "Allrun"
    if allrun.is_file():
        content = allrun.read_text(encoding="utf-8", errors="replace")
        if "set -e" not in content and "|| exit" not in content:
            unattended.append("Existing Allrun does not stop on the first failing command.")
    checks.append(RunCheck("Unattended run", not unattended,
                           "No blocking unattended-run problems." if not unattended
                           else "; ".join(unattended[:4])))
    lint_errors = [item.message for item in lint_case(base, release=release).diagnostics
                   if item.severity == "error"]
    checks.append(RunCheck("Lint errors", not lint_errors,
                           "No static lint errors." if not lint_errors
                           else "; ".join(lint_errors[:4])))
    readiness = case_readiness(base, edition=edition, release=release)
    not_ready = [key for key, item in readiness.items() if item.state != "ready"]
    checks.append(RunCheck("Case readiness", not not_ready,
                           "All seven Case Setup steps are ready." if not not_ready
                           else f"{len(not_ready)} step(s) still need attention: {', '.join(not_ready[:3])}"))
    files: dict[str, str] = {
        "Allrun": build_allrun(edition, release, solver, cores, module=module,
                               parallel=cores > 1),
    }
    if cores > 1:
        from openfoam_case_studio.core.registry import load_registry
        from openfoam_case_studio.core.render.catalog import render_decompose_par_dict
        files["system/decomposeParDict"] = render_decompose_par_dict(
            edition, release, ranks=cores, registry=load_registry()).text
    if target == "hpc":
        files["slurm-draft.sh"] = build_slurm_draft(nodes, cores, time_minutes)
    return RunDraft(target, files, checks, list(dict.fromkeys(warnings)))


__all__ = ["RunCheck", "RunDraft", "build_allrun", "build_slurm_draft",
           "prepare_to_run", "validate_module"]
