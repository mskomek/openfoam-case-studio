"""Offline OpenFOAM v2312 dictionary and whole-case linter."""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .case_io import MAX_CASE_FILES, discover_case_files, read_dictionary
from .cluster_paths import path_warnings
from .openfoam_core import FIELD_DIMS, lex, parse_text
from .version_facts import (
    ESI_ORDER, FOUNDATION_ORDER, distribution_conflicts,
    load_version_facts, release_docs_url, solver_spec, version_boundary_findings,
)

KNOWN_V2312_SOLVERS = frozenset(load_version_facts()["esi_v2312_solvers"])
MAX_FILES = MAX_CASE_FILES
SUPPORTED_RELEASES = ESI_ORDER + FOUNDATION_ORDER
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
OFFICIAL_DOCS = "https://doc.openfoam.com/2312/"


def _edition_for(release: str) -> str:
    return "esi" if release in ESI_ORDER else "foundation"


def _boundary_diag(message: str, file_name: str, release: str,
                   url: str | None = None) -> Diagnostic:
    item = _diag("OF-CROSS-001", message, file_name)
    if url:
        item = Diagnostic(item.rule_id, item.severity, item.message, item.file,
                          item.line, item.column, item.certainty, item.explanation,
                          item.suggested_fix, url)
    return item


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
          severity: str | None = None, fix: str = "") -> Diagnostic:
    default, summary = RULES[rule]
    return Diagnostic(rule, severity or default, message, file, max(1, line), 1,
                      explanation=summary, suggested_fix=fix)


def _value(entries: dict, key: str) -> str:
    value = entries.get(key, "")
    if isinstance(value, dict):
        return str(value.get("__block__", ""))
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return str(value)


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


def lint_text(text: str, file_name: str = "", options=None,
              *, release: str = "v2312") -> FileResult:
    if release not in SUPPORTED_RELEASES:
        raise ValueError(f"unsupported OpenFOAM release {release!r}; supported: {SUPPORTED_RELEASES}")
    edition = _edition_for(release)
    result = FileResult(file=file_name or "<buffer>")
    for message in distribution_conflicts(edition, text, result.file):
        result.diagnostics.append(_boundary_diag(message, result.file, release,
                                                 release_docs_url(edition, release)))
    for finding in version_boundary_findings(edition, release, text, result.file):
        result.diagnostics.append(_boundary_diag(finding["message"], result.file,
                                                 release, finding["url"]))
    parsed = parse_text(text)
    for issue in parsed.issues:
        result.diagnostics.append(_diag("OF-DICT-001", issue.message, result.file, issue.line))
    for token in lex(text):
        if token.kind == "DIRECTIVE" and token.text.lower() in {"#codestream", "#calc", "#eval"}:
            result.diagnostics.append(_diag(
                "OF-SEC-001", f"Executable directive {token.text} is not evaluated by static lint.",
                result.file, token.line, fix="Review the directive manually and keep it disabled while editing."))
    for match in re.finditer(r"(?m)^\s*#include\s+[\"<]([^\">]+)[\">]", text):
        include = match.group(1).replace("\\", "/")
        if ".." in Path(include).parts or include.startswith("/"):
            result.diagnostics.append(_diag(
                "OF-SEC-001", "Include path escapes the case directory.", result.file,
                text.count("\n", 0, match.start()) + 1, fix="Use a relative include within the case."))
    for warning in path_warnings(text):
        result.diagnostics.append(_diag(
            "OF-SEC-001", warning, result.file, 1, "warning",
            fix="Use relative, ASCII paths without spaces inside the case folder."))

    name = Path(result.file).name
    entries = parsed.entries
    if name == "controlDict":
        solver_key = "solver" if edition == "foundation" else "application"
        required = (solver_key, "startFrom", "stopAt", "endTime", "deltaT",
                    "writeControl", "writeInterval")
        for key in required:
            if not _value(entries, key).strip():
                result.diagnostics.append(_diag("OF-CTRL-001", f"controlDict is missing '{key}'.",
                                                result.file, 1, fix=f"Add a valid {key} entry."))
        application = _value(entries, "application").strip().strip('"')
        if application and application not in KNOWN_V2312_SOLVERS:
            result.diagnostics.append(_diag("OF-SOLVER-001", f"Solver '{application}' is outside the v2312 static profile.",
                                            result.file, _line_for(text, "application"), "info"))
    elif name == "fvSchemes":
        for key in ("ddtSchemes", "gradSchemes", "divSchemes", "laplacianSchemes", "interpolationSchemes", "snGradSchemes"):
            if key not in entries:
                result.diagnostics.append(_diag("OF-SOLVER-001", f"fvSchemes is missing '{key}'.", result.file,
                                                fix=f"Review the {key} scheme for the selected solver."))
    elif name == "fvSolution":
        if not any(key in entries for key in ("solvers", "SIMPLE", "PIMPLE", "PISO")):
            result.diagnostics.append(_diag("OF-SOLVER-001", "fvSolution has no solver or algorithm block.", result.file))
    elif name == "blockMeshDict":
        for key in ("vertices", "blocks", "boundary"):
            if key not in entries:
                result.diagnostics.append(_diag("OF-MESH-001", f"blockMeshDict is missing '{key}'.", result.file))
    elif name in FIELD_DIMS or (name == "p" and isinstance(options, dict)
                                and options.get("pressure") == "absolute"):
        expected = dimension_exponents(_value(entries, "dimensions")) if "dimensions" in entries else None
        ref_text = "[1 -1 -2 0 0 0 0]" if (name == "p" and isinstance(options, dict)
                                          and options.get("pressure") == "absolute") else FIELD_DIMS.get(name)
        reference = dimension_exponents(ref_text) if ref_text else None
        if expected is not None and expected != reference:
            result.diagnostics.append(_diag("OF-BC-001", f"Field '{name}' dimensions differ from the v2312 reference.",
                                            result.file, _line_for(text, "dimensions"), "info"))
        elif "dimensions" in entries and expected is None:
            result.diagnostics.append(_diag("OF-BC-001", f"Field '{name}' has an unreadable dimensions entry.",
                                            result.file, _line_for(text, "dimensions"), "info"))
        if "boundaryField" not in entries:
            result.diagnostics.append(_diag("OF-BC-001", f"Field '{name}' has no boundaryField block.", result.file))
    return result


def _dictionary_paths(root: Path) -> list[Path]:
    return [path for path in discover_case_files(root)
            if path.relative_to(root).parts[:1] in (("system",), ("constant",), ("0",), ("0.orig",))]


def lint_case(case_path: str | Path, *, release: str = "v2312", cancel_event=None,
              progress_callback=None) -> LintRunResult:
    if release not in SUPPORTED_RELEASES:
        raise ValueError(f"unsupported OpenFOAM release {release!r}; supported: {SUPPORTED_RELEASES}")
    edition = _edition_for(release)
    root = Path(case_path).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(root)
    paths = _dictionary_paths(root)
    relative = {path.relative_to(root).as_posix() for path in paths}
    run = LintRunResult(scanned_files=0)
    control_spec = None
    control_path = root / "system" / "controlDict"
    if control_path.is_file() and not control_path.is_symlink():
        try:
            control_entries = parse_text(read_dictionary(control_path)).entries
            key = "solver" if edition == "foundation" else "application"
            selected = _value(control_entries, key).strip().strip('"')
            control_spec = solver_spec(selected, edition=edition, release=release) if selected else None
        except (OSError, ValueError):
            control_spec = None
    lint_options = ({"pressure": control_spec["pressure"]} if control_spec else None)
    for index, path in enumerate(paths, 1):
        if cancel_event is not None and cancel_event.is_set():
            run.cancelled = True
            break
        rel = path.relative_to(root).as_posix()
        try:
            text = read_dictionary(path)
            item = lint_text(text, rel, lint_options, release=release)
        except (OSError, ValueError) as exc:
            item = FileResult(rel, [_diag("OF-DICT-001", f"Cannot read dictionary: {exc}", rel)])
        run.files.append(item)
        run.scanned_files += 1
        if progress_callback:
            progress_callback(index, len(paths), rel)
    if run.cancelled:
        return run

    for required in ("system/controlDict", "constant", "0"):
        has_item = (required in relative) if "/" not in required else required in relative
        if required == "constant":
            has_item = any(path.startswith("constant/") for path in relative)
        elif required == "0":
            has_item = any(path.startswith("0/") or path.startswith("0.orig/") for path in relative)
        if not has_item:
            run.files.append(FileResult(required, [_diag("OF-CASE-001", f"Case is missing '{required}'.", required)]))

    control = root / "system" / "controlDict"
    if control.is_file() and not control.is_symlink():
        try:
            control_entries = parse_text(read_dictionary(control)).entries
            key = "solver" if edition == "foundation" else "application"
            solver = _value(control_entries, key).strip().strip('"')
        except (OSError, ValueError):
            solver = ""
        spec = solver_spec(solver, edition=edition, release=release) if solver else None
        needed = list(spec["fields"]) if spec else []
        if spec and spec.get("turbulence") == "RAS":
            turb_rel = ("constant/momentumTransport" if edition == "foundation"
                        else "constant/turbulenceProperties")
            turb_text = ""
            turb_path = root / turb_rel
            if turb_path.is_file() and not turb_path.is_symlink():
                try:
                    turb_text = read_dictionary(turb_path)
                except (OSError, ValueError):
                    pass
            model_match = re.search(r"\b(?:RASModel|model)\s+(\S+)\s*;", turb_text)
            model = model_match.group(1) if model_match else "kEpsilon"
            extra = ("k", "epsilon") if model == "kEpsilon" else ("k", "omega")
            needed.extend(item for item in extra if item not in needed)
            if turb_rel not in relative:
                run.files.append(FileResult(turb_rel, [_diag(
                    "OF-CROSS-001", f"controlDict selects {solver}, but {turb_rel} is missing.",
                    turb_rel, fix=f"Create {turb_rel} or choose a laminar setup.")]))
        for field_name in needed:
            if f"0/{field_name}" not in relative:
                run.files.append(FileResult("0", [_diag(
                    "OF-CROSS-001", f"controlDict selects {solver}, but initial field 0/{field_name} is missing.",
                    "0", fix=f"Create 0/{field_name} or revise the solver setup.")]))
    return run


def lint_paths(paths, options=None, *, release: str = "v2312") -> LintRunResult:
    run = LintRunResult()
    for raw in paths or []:
        path = Path(raw)
        if not path.exists():
            run.files.append(FileResult(str(path), [_diag("OF-CASE-001", "Input path does not exist.", str(path))]))
        elif path.is_dir():
            case = lint_case(path, release=release)
            run.files.extend(case.files)
            run.scanned_files += case.scanned_files
        else:
            item = lint_text(read_dictionary(path), str(path), release=release)
            run.files.append(item)
            run.scanned_files += 1
    return run


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="openfoam-case-studio-lint",
                                     description="Offline OpenFOAM.com / ESI v2312 case linter")
    parser.add_argument("paths", nargs="+", help="Dictionary files and/or local case directories")
    parser.add_argument("--release", default="v2312", choices=SUPPORTED_RELEASES)
    parser.add_argument("--format", choices=("text", "json", "markdown"), default="text")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        result = lint_paths(args.paths, release=args.release)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    diagnostics = [item.to_dict() for item in result.diagnostics]
    if args.format == "json":
        print(json.dumps({"scanned_files": result.scanned_files, "summary": result.summary,
                          "diagnostics": diagnostics}, ensure_ascii=False, indent=2))
    elif args.format == "markdown":
        print("# OpenFOAM lint report\n")
        print(f"Scanned files: {result.scanned_files}\n")
        for item in result.diagnostics:
            print(f"- **{item.severity.upper()} {item.rule_id}** {item.file}:{item.line}: {item.message}")
    else:
        for item in result.diagnostics:
            print(f"{item.file}:{item.line}: {item.severity} {item.rule_id} {item.message}")
        print("Summary: " + ", ".join(f"{key}={value}" for key, value in result.summary.items()))
    return 1 if result.summary["error"] else 0

