"""Cross-file OpenFOAM consistency checks with exact-version provenance (W15).

All checks are static and offline. Each diagnostic carries file, line,
severity and an official documentation URL opened during W13/W15 research.
"""

from __future__ import annotations

import re
from typing import Any

from .lint_model import _diag, _line_for
from .ontology import source_url

ESI_FVSOLVERS = frozenset({"GAMG", "PCG", "smoothSolver"})
ALGORITHMS = frozenset({"SIMPLE", "PIMPLE", "PISO"})
FVSCHEME_SUBDICTS = ("ddtSchemes", "gradSchemes", "divSchemes",
                     "laplacianSchemes", "interpolationSchemes", "snGradSchemes")
DDT_SCHEMES = frozenset({"Euler", "steadyState"})
START_FROM = frozenset({"firstTime", "startTime", "latestTime"})
STOP_AT = frozenset({"endTime", "writeNow", "noWriteNow", "nextWrite"})
WRITE_CONTROL = frozenset({"timeStep", "runTime", "adjustableRunTime",
                           "cpuTime", "clockTime"})
ESI_METHODS = frozenset({"none", "manual", "simple", "hierarchical", "kahip",
                         "metis", "scotch", "structured", "multiLevel"})
FOUNDATION_METHODS = frozenset({"simple", "hierarchical", "scotch", "ptscotch"})
FIELD_RE = re.compile(r"(?m)^(?:0|0\.orig)/([A-Za-z0-9_.]+)$")
NAME_BLOCK_RE = re.compile(r"([A-Za-z0-9_][A-Za-z0-9_.+-]*)\s*\{")


def _doc(key: str) -> str:
    return source_url("w13-" + key)


def _edition_docs(edition: str) -> tuple[str, str]:
    return (_doc("esi-case"), _doc("esi-controldict")) if edition == "esi" else (
        _doc("f12-case"), _doc("f12-controldict"))


def _block_body(text: str, heading: str, opening: str = "{",
                closing: str = "}") -> tuple[str, int]:
    """Return the balanced body and 1-based start line of `heading <open> ... <close>`."""
    match = re.search(rf"(?m)^\s*{re.escape(heading)}\s*{re.escape(opening)}", text)
    if match is None:
        return "", 1
    start = match.end() - 1
    line = text.count("\n", 0, start) + 1
    depth = 0
    for index in range(start, len(text)):
        if text[index] == opening:
            depth += 1
        elif text[index] == closing:
            depth -= 1
            if depth == 0:
                return text[start + 1:index], line
    return text[start + 1:], line


def _top_level_names(body: str) -> list[str]:
    """Extract named sub-blocks (`name { ... }`) at nesting depth zero."""
    names: list[str] = []
    depth = 0
    index = 0
    while index < len(body):
        char = body[index]
        if char == "{":
            depth += 1
            index += 1
            continue
        if char == "}":
            depth = max(0, depth - 1)
            index += 1
            continue
        if depth == 0 and (char.isalnum() or char == "_"):
            match = NAME_BLOCK_RE.match(body, index)
            if match:
                names.append(match.group(1))
                index = match.end() - 1
                continue
        index += 1
    return names


def _scalar(text: str, key: str) -> str:
    match = re.search(rf"(?m)^\s*{re.escape(key)}\s+([^;]+)\s*;", text)
    return match.group(1).strip().strip('"') if match else ""


def _positive(value: str) -> bool:
    try:
        return float(value) > 0
    except ValueError:
        return False


def _patch_types(body: str) -> dict[str, str]:
    """Map patch names to their `type` entry inside a mesh boundary list."""
    result: dict[str, str] = {}
    depth = 0
    index = 0
    while index < len(body):
        char = body[index]
        if char in "({":
            depth += 1
            index += 1
            continue
        if char in ")}":
            depth = max(0, depth - 1)
            index += 1
            continue
        if depth == 0 and (char.isalnum() or char == "_"):
            match = NAME_BLOCK_RE.match(body, index)
            if match:
                name = match.group(1)
                inner = body[match.end():]
                end = inner.find("}")
                result[name] = _scalar(inner[:end if end >= 0 else len(inner)], "type")
                index = match.end() + (end if end >= 0 else 0)
                continue
        index += 1
    return result


def _patch_groups(body: str) -> dict[str, set[str]]:
    """Map each patch name in a mesh boundary list to its inGroups names."""
    result: dict[str, set[str]] = {}
    depth = 0
    index = 0
    while index < len(body):
        char = body[index]
        if char in "({":
            depth += 1
            index += 1
            continue
        if char in ")}":
            depth = max(0, depth - 1)
            index += 1
            continue
        if depth == 0 and (char.isalnum() or char == "_"):
            match = NAME_BLOCK_RE.match(body, index)
            if match:
                inner = body[match.end():]
                end = inner.find("}")
                block = inner[:end if end >= 0 else len(inner)]
                groups: set[str] = set()
                for group_match in re.finditer(
                        r"(?m)^\s*inGroups\s+(?:List<word>\s*)?\d*\s*\(([^)]*)\)", block):
                    groups.update(group_match.group(1).split())
                result[match.group(1)] = groups
                index = match.end() + (end if end >= 0 else 0)
                continue
        index += 1
    return result


def check_patch_consistency(files: dict[str, str], edition: str,
                            release: str) -> list[Any]:
    """Compare every 0/<field> boundaryField against mesh patches or patch groups."""
    url = _doc("f12-boundaries") if edition == "foundation" else _doc("esi-case")
    boundary_text = files.get("constant/polyMesh/boundary", "")
    if boundary_text:
        outer = re.search(r"\(\s*(.*)\)\s*;?\s*$", boundary_text, re.S)
        body = outer.group(1) if outer else boundary_text
        types = _patch_types(body)
        patches = {name for name, kind in types.items() if kind != "processor"}
        patch_groups = _patch_groups(body)
    else:
        body, _line = _block_body(files.get("system/blockMeshDict", ""), "boundary", "(", ")")
        patches = set(_top_level_names(body))
        patch_groups = {}
    if not patches:
        return []
    diagnostics: list[Any] = []
    all_groups = {group for groups in patch_groups.values() for group in groups}
    for rel in sorted(files):
        if not FIELD_RE.match(rel):
            continue
        field_body, base_line = _block_body(files[rel], "boundaryField")
        if not field_body:
            continue
        names = _top_level_names(field_body)
        if not names:
            continue
        allowed = patches | all_groups
        for name in sorted(set(names) - allowed):
            diagnostics.append(_diag(
                "OF-BC-001", f"Field '{rel}' uses patch '{name}' not in the mesh boundary.",
                rel, _line_for(files[rel], name), "warning",
                fix=f"Define patch '{name}' in the mesh or remove it from {rel}.", url=url))
        covered = {patch for patch in patches
                   if patch in names or (patch_groups.get(patch, set()) & set(names))}
        for name in sorted(patches - covered):
            diagnostics.append(_diag(
                "OF-CROSS-001", f"Field '{rel}' has no boundary condition for mesh patch '{name}'.",
                rel, base_line, "warning",
                fix=f"Add a '{name}' entry to boundaryField in {rel}.", url=url))
    return diagnostics


def check_control_dict(text: str, file: str, edition: str,
                       release: str) -> list[Any]:
    """Validate documented controlDict run-control choices and positive numbers."""
    _ = release
    _case_url, ctrl_url = _edition_docs(edition)
    url = ctrl_url if edition == "foundation" else _doc("esi-controldict")
    diagnostics: list[Any] = []
    expected_key = "solver" if edition == "foundation" else "application"
    for key, choices in (("startFrom", START_FROM), ("stopAt", STOP_AT),
                         ("writeControl", WRITE_CONTROL)):
        value = _scalar(text, key)
        if value and value not in choices:
            diagnostics.append(_diag(
                "OF-CTRL-001",
                f"controlDict '{key}' value '{value}' is outside documented choices "
                f"({', '.join(sorted(choices))}).",
                file, _line_for(text, key), "warning",
                fix=f"Choose a documented '{key}' value.", url=url))
    for key in ("endTime", "deltaT", "writeInterval"):
        value = _scalar(text, key)
        if value and not _positive(value):
            diagnostics.append(_diag(
                "OF-CTRL-001", f"controlDict '{key}' must be a positive number.",
                file, _line_for(text, key), "warning",
                fix=f"Set '{key}' to a positive value.", url=url))
    if edition == "esi" and re.search(r"(?m)^\s*foamRun\b", text):
        diagnostics.append(_diag(
            "OF-SOLVER-001", "ESI controlDict does not use the Foundation foamRun selector.",
            file, _line_for(text, "foamRun"), "warning",
            fix=f"Use '{expected_key}' with an ESI solver.", url=url))
    return diagnostics


def check_fv_schemes(text: str, file: str, edition: str) -> list[Any]:
    """Validate documented fvSchemes subdictionaries and ddt default names."""
    _ = edition
    url = _doc("esi-fvschemes")
    diagnostics: list[Any] = []
    body, line = _block_body(text, "ddtSchemes")
    if body:
        default = _scalar(body, "default")
        if default and default not in DDT_SCHEMES:
            diagnostics.append(_diag(
                "OF-SOLVER-001",
                f"ddtSchemes default '{default}' is outside the documented examples "
                f"({', '.join(sorted(DDT_SCHEMES))}).",
                file, line, "info",
                fix="Use a documented ddt scheme or verify it against your release.", url=url))
    return diagnostics


def check_fv_solution(text: str, file: str, edition: str) -> list[Any]:
    """Validate documented fvSolution solver names and algorithm blocks."""
    _ = edition
    url = _doc("esi-fvsolution")
    diagnostics: list[Any] = []
    solvers_body, line = _block_body(text, "solvers")
    if solvers_body:
        if not re.search(r"(?m)^\s*solver\s+\w+\s*;", solvers_body):
            diagnostics.append(_diag(
                "OF-SOLVER-001", "fvSolution 'solvers' block defines no field entries.",
                file, line, "warning", fix="Add a solvers entry for each solved field.", url=url))
        for match in re.finditer(r"(?m)^\s*solver\s+(\w+)\s*;", text):
            name = match.group(1)
            if name not in ESI_FVSOLVERS:
                diagnostics.append(_diag(
                    "OF-SOLVER-001",
                    f"fvSolution solver '{name}' is outside the documented example profile "
                    f"({', '.join(sorted(ESI_FVSOLVERS))}).",
                    file, text.count("\n", 0, match.start()) + 1, "info",
                    fix="Check this solver name against the exact OpenFOAM release.",
                    url=url))
    if not any(re.search(rf"(?m)^\s*{algo}\s*\{{", text) for algo in ALGORITHMS):
        diagnostics.append(_diag(
            "OF-SOLVER-001", "fvSolution has no documented SIMPLE, PIMPLE or PISO block.",
            file, 1, "warning", fix="Add the algorithm block required by the solver.",
            url=url))
    return diagnostics


def check_decompose(text: str, file: str, edition: str,
                    release: str) -> list[Any]:
    """Validate numberOfSubdomains, method and coefficient product (W15)."""
    _ = release
    url = _doc("f12-parallel") if edition == "foundation" else _doc("esi-parallel")
    methods = FOUNDATION_METHODS if edition == "foundation" else ESI_METHODS
    diagnostics: list[Any] = []
    ranks = _scalar(text, "numberOfSubdomains")
    if not re.fullmatch(r"\d+", ranks or "") or int(ranks or "0") < 1:
        diagnostics.append(_diag(
            "OF-PAR-001", "decomposeParDict 'numberOfSubdomains' must be a positive integer.",
            file, _line_for(text, "numberOfSubdomains"), "warning",
            fix="Set numberOfSubdomains to a positive integer.", url=url))
    method = _scalar(text, "method")
    if method and method not in methods:
        diagnostics.append(_diag(
            "OF-PAR-001",
            f"decomposeParDict method '{method}' is not documented for {edition} "
            f"({', '.join(sorted(methods))}).",
            file, _line_for(text, "method"), "warning",
            fix="Choose a documented decomposition method.", url=url))
    if ranks.isdigit() and int(ranks) > 0 and method in {"simple", "hierarchical"}:
        for heading in ("coeffs", "simpleCoeffs", "hierarchicalCoeffs"):
            body, line = _block_body(text, heading)
            values = _scalar(body, "n") if body else ""
            numbers = re.findall(r"-?\d+", values)
            if numbers:
                product = 1
                for value in numbers:
                    product *= int(value)
                if product != int(ranks):
                    diagnostics.append(_diag(
                        "OF-PAR-001",
                        f"decomposeParDict {heading} n ({' '.join(numbers)}) multiplies to "
                        f"{product}, not numberOfSubdomains {ranks}.",
                        file, line, "warning",
                        fix="Match the coefficient product to numberOfSubdomains.", url=url))
    return diagnostics


def check_allrun_ranks(allrun_text: str, decompose_text: str,
                       edition: str) -> list[Any]:
    """Check that Allrun's requested MPI rank count matches decomposeParDict."""
    url = _doc("f12-parallel") if edition == "foundation" else _doc("esi-parallel")
    ranks = _scalar(decompose_text, "numberOfSubdomains")
    matches = re.findall(r"(?m)^\s*mpirun\b[^\n]*?-np\s+(\d+)", allrun_text)
    if not ranks.isdigit() or len(matches) != 1 or int(matches[0]) == int(ranks):
        return []
    return [_diag(
        "OF-PAR-001",
        f"Allrun requests {matches[0]} MPI ranks but system/decomposeParDict sets "
        f"numberOfSubdomains {ranks}.",
        "Allrun", _line_for(allrun_text, "mpirun"), "warning",
        fix="Use the same rank count in Allrun and decomposeParDict.", url=url)]


def check_edition_files(files: dict[str, str], edition: str) -> list[Any]:
    """Report cross-distribution dictionary files present in the same case."""
    case_url = _doc("esi-case") if edition == "esi" else _doc("f12-case")
    foreign = (("constant/physicalProperties", "constant/momentumTransport")
               if edition == "esi" else
               ("constant/transportProperties", "constant/turbulenceProperties"))
    diagnostics: list[Any] = []
    for rel in sorted(files):
        if rel in foreign:
            diagnostics.append(_diag(
                "OF-CROSS-001",
                f"'{rel}' is a {('Foundation' if edition == 'esi' else 'ESI')} file in a "
                f"{edition} case.",
                rel, 1, "warning",
                fix=f"Use the {edition} property/turbulence dictionaries consistently.",
                url=case_url))
    return diagnostics


def check_ddt_regime(files: dict[str, str], spec: dict[str, Any] | None,
                     edition: str) -> list[Any]:
    """Check fvSchemes ddtSchemes default against the documented solver regime."""
    if not spec or not spec.get("ddt"):
        return []
    schemes = files.get("system/fvSchemes", "")
    body, line = _block_body(schemes, "ddtSchemes")
    default = _scalar(body, "default") if body else ""
    if not default or default == spec["ddt"]:
        return []
    url = _doc("esi-pitz-fvsch") if edition == "esi" else _doc("f12-case")
    return [_diag(
        "OF-SOLVER-001",
        f"fvSchemes ddtSchemes default '{default}' does not match the documented "
        f"'{spec['ddt']}' time scheme for this solver.",
        "system/fvSchemes", line, "warning",
        fix=f"Set ddtSchemes default to {spec['ddt']} or choose a matching solver.",
        url=url)]


def cross_file_diagnostics(files: dict[str, str], *, edition: str,
                           release: str,
                           spec: dict[str, Any] | None = None) -> list[Any]:
    """Run all cross-file checks on a case mapping of relpath -> text."""
    diagnostics: list[Any] = []
    diagnostics.extend(check_patch_consistency(files, edition, release))
    diagnostics.extend(check_edition_files(files, edition))
    diagnostics.extend(check_ddt_regime(files, spec, edition))
    decompose = files.get("system/decomposeParDict", "")
    allrun = files.get("Allrun", "")
    if decompose and allrun:
        diagnostics.extend(check_allrun_ranks(allrun, decompose, edition))
    return diagnostics
