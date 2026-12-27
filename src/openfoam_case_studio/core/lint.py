"""Offline OpenFOAM v2312 dictionary and whole-case linter."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from .case_io import MAX_CASE_FILES, discover_case_files, read_dictionary
from .cluster_paths import path_warnings
from .lint_checks import (
    check_control_dict, check_decompose, check_fv_schemes, check_fv_solution,
    cross_file_diagnostics,
)
from .lint_model import (
    OFFICIAL_DOCS, RULES, Diagnostic, FileResult, LintRunResult, _boundary_diag,
    _diag, _line_for, dimension_exponents, rule_catalog,
)
from .ontology import source_url
from .openfoam_core import FIELD_DIMS, lex, parse_text
from .version_facts import (
    ESI_ORDER, FOUNDATION_ORDER, distribution_conflicts,
    load_version_facts, release_docs_url, solver_spec, version_boundary_findings,
)

KNOWN_V2312_SOLVERS = frozenset(load_version_facts()["esi_v2312_solvers"])
MAX_FILES = MAX_CASE_FILES
SUPPORTED_RELEASES = ESI_ORDER + FOUNDATION_ORDER
__all__ = [
    "OFFICIAL_DOCS", "RULES", "Diagnostic", "FileResult", "LintRunResult",
    "dimension_exponents", "lint_case", "lint_paths", "lint_text", "main",
    "rule_catalog",
]


def _edition_for(release: str) -> str:
    return "esi" if release in ESI_ORDER else "foundation"


def _value(entries: dict, key: str) -> str:
    value = entries.get(key, "")
    if isinstance(value, dict):
        return str(value.get("__block__", ""))
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return str(value)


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
    case_url = source_url("w13-esi-case" if edition == "esi" else "w13-f12-case")
    ctrl_url = source_url("w13-esi-controldict" if edition == "esi" else "w13-f12-controldict")
    fvsch_url = source_url("w13-esi-fvschemes" if edition == "esi" else "w13-f12-case")
    fvsol_url = source_url("w13-esi-fvsolution" if edition == "esi" else "w13-f12-pitz-fvsol")
    boundary_url = source_url("w13-f12-boundaries" if edition == "foundation" else "w13-esi-case")
    if name == "controlDict":
        solver_key = "solver" if edition == "foundation" else "application"
        required = (solver_key, "startFrom", "stopAt", "endTime", "deltaT",
                    "writeControl", "writeInterval")
        for key in required:
            if not _value(entries, key).strip():
                result.diagnostics.append(_diag("OF-CTRL-001", f"controlDict is missing '{key}'.",
                                                result.file, 1, fix=f"Add a valid {key} entry.",
                                                url=ctrl_url))
        application = _value(entries, "application").strip().strip('"')
        if application and application not in KNOWN_V2312_SOLVERS:
            result.diagnostics.append(_diag("OF-SOLVER-001", f"Solver '{application}' is outside the v2312 static profile.",
                                            result.file, _line_for(text, "application"), "info",
                                            url=ctrl_url))
        result.diagnostics.extend(check_control_dict(text, result.file, edition, release))
    elif name == "fvSchemes":
        for key in ("ddtSchemes", "gradSchemes", "divSchemes", "laplacianSchemes",
                    "interpolationSchemes", "snGradSchemes"):
            if key not in entries:
                result.diagnostics.append(_diag("OF-SOLVER-001", f"fvSchemes is missing '{key}'.", result.file,
                                                fix=f"Review the {key} scheme for the selected solver.",
                                                url=fvsch_url))
        result.diagnostics.extend(check_fv_schemes(text, result.file, edition))
    elif name == "fvSolution":
        if not any(key in entries for key in ("solvers", "SIMPLE", "PIMPLE", "PISO")):
            result.diagnostics.append(_diag("OF-SOLVER-001", "fvSolution has no solver or algorithm block.",
                                            result.file, url=fvsol_url))
        result.diagnostics.extend(check_fv_solution(text, result.file, edition))
    elif name == "decomposeParDict":
        result.diagnostics.extend(check_decompose(text, result.file, edition, release))
    elif name == "blockMeshDict":
        for key in ("vertices", "blocks", "boundary"):
            if key not in entries:
                result.diagnostics.append(_diag("OF-MESH-001", f"blockMeshDict is missing '{key}'.",
                                                result.file, url=case_url))
    elif name in FIELD_DIMS or (name == "p" and isinstance(options, dict)
                                and options.get("pressure") == "absolute"):
        expected = dimension_exponents(_value(entries, "dimensions")) if "dimensions" in entries else None
        ref_text = "[1 -1 -2 0 0 0 0]" if (name == "p" and isinstance(options, dict)
                                          and options.get("pressure") == "absolute") else FIELD_DIMS.get(name)
        reference = dimension_exponents(ref_text) if ref_text else None
        if expected is not None and expected != reference:
            result.diagnostics.append(_diag("OF-BC-001", f"Field '{name}' dimensions differ from the v2312 reference.",
                                            result.file, _line_for(text, "dimensions"), "info",
                                            url=boundary_url))
        elif "dimensions" in entries and expected is None:
            result.diagnostics.append(_diag("OF-BC-001", f"Field '{name}' has an unreadable dimensions entry.",
                                            result.file, _line_for(text, "dimensions"), "info",
                                            url=boundary_url))
        if "boundaryField" not in entries:
            result.diagnostics.append(_diag("OF-BC-001", f"Field '{name}' has no boundaryField block.",
                                            result.file, url=boundary_url))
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
    texts: dict[str, str] = {}
    for index, path in enumerate(paths, 1):
        if cancel_event is not None and cancel_event.is_set():
            run.cancelled = True
            break
        rel = path.relative_to(root).as_posix()
        try:
            text = read_dictionary(path)
            texts[rel] = text
            item = lint_text(text, rel, lint_options, release=release)
        except (OSError, ValueError) as exc:
            item = FileResult(rel, [_diag("OF-DICT-001", f"Cannot read dictionary: {exc}", rel)])
        run.files.append(item)
        run.scanned_files += 1
        if progress_callback:
            progress_callback(index, len(paths), rel)
    if run.cancelled:
        return run

    allrun = root / "Allrun"
    if allrun.is_file() and not allrun.is_symlink():
        try:
            texts["Allrun"] = read_dictionary(allrun)
        except (OSError, ValueError):
            pass
    for finding in cross_file_diagnostics(texts, edition=edition, release=release,
                                          spec=control_spec):
        target = next((item for item in run.files if item.file == finding.file), None)
        if target is None:
            target = FileResult(finding.file)
            run.files.append(target)
        target.diagnostics.append(finding)

    for required in ("system/controlDict", "constant", "0"):
        has_item = (required in relative) if "/" not in required else required in relative
        if required == "constant":
            has_item = any(path.startswith("constant/") for path in relative)
        elif required == "0":
            has_item = any(path.startswith("0/") or path.startswith("0.orig/") for path in relative)
        if not has_item:
            run.files.append(FileResult(required, [_diag(
                "OF-CASE-001", f"Case is missing '{required}'.", required,
                url=source_url("w13-esi-case" if edition == "esi" else "w13-f12-case"))]))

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
            is_laminar = bool(re.search(r"(?m)^\s*simulationType\s+laminar\s*;", turb_text))
            if not is_laminar:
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

