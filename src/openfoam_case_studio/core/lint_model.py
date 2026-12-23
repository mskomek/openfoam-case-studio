"""Diagnostic model and rule catalogue shared by the linter and cross-file checks (W15)."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

OFFICIAL_DOCS = "https://doc.openfoam.com/2312/"
RULES = {
    "OF-DICT-001": ("error", "OpenFOAM dictionary structure is malformed."),
    "OF-CASE-001": ("warning", "The case is missing a required top-level directory or dictionary."),
    "OF-CTRL-001": ("warning", "The controlDict is missing a required run control."),
    "OF-SOLVER-001": ("warning", "Solver settings and case dictionaries are inconsistent."),
    "OF-BC-001": ("warning", "A field file or boundary condition needs review."),
    "OF-MESH-001": ("warning", "Mesh dictionary structure is incomplete."),
    "OF-CROSS-001": ("warning", "Cross-file solver and field checks found a mismatch."),
    "OF-PAR-001": ("info", "Parallel decomposition settings need review."),
    "OF-HPC-001": ("info", "This static check cannot validate a site-specific environment."),
    "OF-SEC-001": ("error", "Executable directives and unsafe include paths are never evaluated."),
}


@dataclass(frozen=True)
class Diagnostic:
    rule_id: str
    severity: str
    message: str
    file: str = ""
    line: int = 1
    column: int = 1
    certainty: str = "high"
    explanation: str = ""
    suggested_fix: str = ""
    source_url: str = OFFICIAL_DOCS

    @property
    def rule(self) -> str:
        return self.rule_id

    @property
    def path(self) -> str:
        return self.file

    def to_dict(self) -> dict[str, str | int]:
        return asdict(self)


@dataclass
class FileResult:
    file: str
    diagnostics: list[Diagnostic] = field(default_factory=list)


@dataclass
class LintRunResult:
    files: list[FileResult] = field(default_factory=list)
    scanned_files: int = 0
    cancelled: bool = False

    @property
    def diagnostics(self) -> list[Diagnostic]:
        return [item for result in self.files for item in result.diagnostics]

    @property
    def summary(self) -> dict[str, int]:
        return {level: sum(d.severity == level for d in self.diagnostics)
                for level in ("error", "warning", "info")}


def rule_catalog() -> dict[str, dict[str, str]]:
    return {key: {"severity": severity, "summary": summary}
            for key, (severity, summary) in RULES.items()}


def _diag(rule: str, message: str, file: str, line: int = 1,
          severity: str | None = None, fix: str = "", url: str = "") -> Diagnostic:
    default, summary = RULES[rule]
    return Diagnostic(rule, severity or default, message, file, max(1, line), 1,
                      explanation=summary, suggested_fix=fix,
                      source_url=url or OFFICIAL_DOCS)


def _boundary_diag(message: str, file_name: str, release: str,
                   url: str | None = None) -> Diagnostic:
    item = _diag("OF-CROSS-001", message, file_name)
    return Diagnostic(item.rule_id, item.severity, item.message, item.file,
                      item.line, item.column, item.certainty, item.explanation,
                      item.suggested_fix, url or OFFICIAL_DOCS)


def _line_for(text: str, token: str) -> int:
    for number, line in enumerate(text.splitlines(), 1):
        if token in line:
            return number
    return 1


def dimension_exponents(value: str) -> tuple[int, ...] | None:
    """Parse the seven numeric exponents of a dimensionSet, ignoring whitespace/comments."""
    clean = re.sub(r"//[^\n]*|/\*.*?\*/", " ", value, flags=re.S).strip()
    if not (clean.startswith("[") and clean.endswith("]")):
        return None
    tokens = clean[1:-1].split()
    if len(tokens) != 7:
        return None
    try:
        numbers = [float(token) for token in tokens]
    except ValueError:
        return None
    if not all(number.is_integer() for number in numbers):
        return None
    return tuple(int(number) for number in numbers)
