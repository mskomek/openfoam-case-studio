"""Content and cross-file readiness checks for Case Setup steps (HO2)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from openfoam_case_studio.core.lint import dimension_exponents
from openfoam_case_studio.core.openfoam_core import FIELD_DIMS, parse_text
from openfoam_case_studio.core.studio.form_sync import STEPS
from openfoam_case_studio.core.studio.starter_cases import (
    ABSOLUTE_P, DEFAULT_GEOMETRY, parse_mesh_patches, top_list_body,
)
from openfoam_case_studio.core.version_facts import (
    distribution_conflicts, solver_spec, version_boundary_findings,
)

STEP_IDS = tuple(key for key, _ in STEPS)
SCHEME_BLOCKS = ("ddtSchemes", "gradSchemes", "divSchemes",
                 "laplacianSchemes", "interpolationSchemes", "snGradSchemes")
CONTROL_KEYS = ("startFrom", "stopAt", "endTime", "deltaT", "writeControl", "writeInterval")


@dataclass
class StepReadiness:
    state: str = "missing"  # "ready", "warning", "missing"
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"state": self.state, "reasons": list(self.reasons)}


def _read(root: Path, rel: str) -> str | None:
    target = root / rel
    if not target.is_file() or target.is_symlink():
        return None
    try:
        return target.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None


def _entries(text: str) -> dict:
    return parse_text(text).entries


def _value(entries: dict, key: str) -> str:
    val = entries.get(key, "")
    if isinstance(val, dict):
        return str(val.get("__block__", ""))
    if isinstance(val, list):
        return " ".join(str(item) for item in val)
    return str(val)


def _nonempty_block(entries: dict, key: str) -> bool:
    return key in entries and bool(_value(entries, key).strip(" \t\r\n(){};"))


def _mesh_step(root: Path) -> tuple[StepReadiness, list]:
    text = _read(root, "system/blockMeshDict")
    if text is None:
        return StepReadiness("missing", ["system/blockMeshDict is missing."]), []
    reasons = [f"blockMeshDict is missing '{key}'." for key in ("vertices", "blocks", "boundary")
               if not top_list_body(text, key).strip()]
    patches = parse_mesh_patches(text)
    if not patches:
        reasons.append("blockMeshDict defines no boundary patches.")
    if any(not patch.faces for patch in patches):
        reasons.append("One or more boundary patches have no faces.")
    cells = re.search(r"\(\s*(\d+)\s+(\d+)\s+(\d+)\s*\)\s*simpleGrading", text)
    if cells is None or any(int(item) <= 0 for item in cells.groups()):
        reasons.append("Hex block cell counts must be positive integers.")
    coords = re.findall(r"\(\s*(-?\S+)\s+(-?\S+)\s+(-?\S+)\s*\)",
                        top_list_body(text, "vertices"))
    if len(coords) < 8:
        reasons.append("blockMeshDict must define eight hex-block vertices.")
    state = "missing" if text is None else ("ready" if not reasons else "warning")
    return StepReadiness(state, reasons), patches


def _active_solver(root: Path, edition: str) -> str:
    text = _read(root, "system/controlDict")
    if text is None:
        return ""
    key = "solver" if edition == "foundation" else "application"
    return _value(_entries(text), key).strip().strip('"')


def _turbulence_model(root: Path, edition: str) -> str:
    rel = ("constant/momentumTransport" if edition == "foundation"
           else "constant/turbulenceProperties")
    text = _read(root, rel)
    if text is None:
        return "none"
    entries = _entries(text)
    sim = _value(entries, "simulationType").strip()
    if sim == "laminar":
        return "none"
    sub = entries.get(sim)
    if isinstance(sub, dict):
        body = str(sub.get("__block__", ""))
        match = re.search(r"\b(model|RASModel)\s+(\S+)\s*;", body)
        return match.group(2) if match else "unknown"
    return sim or "unknown"


def expected_fields(spec: dict, model: str) -> list[str]:
    fields = list(spec["fields"])
    if model in {"kEpsilon", "kOmegaSST"}:
        extra = ["k", "epsilon"] if model == "kEpsilon" else ["k", "omega"]
        fields.extend(item for item in extra if item not in fields)
    return fields


def _physics_step(root: Path, spec: dict, edition: str) -> StepReadiness:
    rel = ("constant/physicalProperties" if edition == "foundation"
           else "constant/transportProperties")
    text = _read(root, rel)
    if text is None:
        return StepReadiness("missing", [f"{rel} is missing."])
    entries = _entries(text)
    reasons = []
    nu = _value(entries, "nu").split()
    try:
        if not nu or float(nu[-1]) <= 0:
            reasons.append(f"{rel} needs a positive kinematic viscosity 'nu'.")
    except ValueError:
        reasons.append(f"{rel} has an unreadable kinematic viscosity 'nu'.")
    turb_rel = ("constant/momentumTransport" if edition == "foundation"
                else "constant/turbulenceProperties")
    turb = _read(root, turb_rel)
    model = _turbulence_model(root, edition)
    if spec.get("turbulence") == "RAS" and turb is None:
        reasons.append(f"{turb_rel} is missing; the selected solver needs a turbulence model.")
    if spec.get("turbulence") == "none" and model not in {"none", "unknown", ""}:
        reasons.append(f"{turb_rel} enables turbulence for a solver that does not use it.")
    if model == "unknown":
        reasons.append(f"{turb_rel} has no readable simulationType/model selection.")
    for required in (spec.get("thermophysical"), spec.get("gravity")):
        if required and _read(root, required) is None:
            reasons.append(f"{required} is missing for this solver.")
    return StepReadiness("ready" if not reasons else "warning", reasons)


def _boundary_step(root: Path, spec: dict, patches: list, edition: str,
                   release: str) -> StepReadiness:
    reasons = []
    model = _turbulence_model(root, edition)
    fields = expected_fields(spec, model)
    patch_names = {patch.name for patch in patches}
    if not patch_names:
        reasons.append("Define mesh patches in Geometry and mesh first.")
    for name in fields:
        rel = f"0/{name}"
        text = _read(root, rel)
        if text is None:
            reasons.append(f"Initial field {rel} is missing.")
            continue
        entries = _entries(text)
        expected = ABSOLUTE_P if name == "p" and spec["pressure"] == "absolute" else FIELD_DIMS.get(name)
        if expected:
            parsed = dimension_exponents(_value(entries, "dimensions"))
            if parsed != dimension_exponents(expected):
                reasons.append(f"{rel} dimensions differ from {expected}.")
        if "internalField" not in entries:
            reasons.append(f"{rel} has no internalField.")
        body = _value(entries, "boundaryField")
        sub = entries.get("boundaryField")
        present = set(parse_text(body if isinstance(sub, dict) else "").entries) if sub else set()
        missing = sorted(patch_names - present)
        if missing:
            reasons.append(f"{rel} has no boundary condition for: {', '.join(missing)}.")
    return StepReadiness("ready" if not reasons else "warning", reasons)


def _numerics_step(root: Path, spec: dict) -> StepReadiness:
    schemes = _read(root, "system/fvSchemes")
    solution = _read(root, "system/fvSolution")
    reasons = []
    if schemes is None:
        reasons.append("system/fvSchemes is missing.")
    else:
        entries = _entries(schemes)
        reasons.extend(f"fvSchemes is missing '{key}'." for key in SCHEME_BLOCKS if key not in entries)
        ddt_block = _value(entries, "ddtSchemes")
        ddt = _value(parse_text(ddt_block).entries, "default") if ddt_block else ""
        if ddt.strip() != spec["ddt"]:
            actual = ddt.strip() or "missing"
            reasons.append(f"ddtSchemes default should be '{spec['ddt']}' for this solver, not '{actual}'.")
        div = _value(entries, "divSchemes")
        div_default = _value(parse_text(div).entries, "default") if div else ""
        if not re.search(r"div\s*\(\s*phi\s*,?\s*U\s*\)", div) and div_default == "none":
            reasons.append("divSchemes has 'default none' and no div(phi,U) entry.")
    if solution is None:
        reasons.append("system/fvSolution is missing.")
    else:
        entries = _entries(solution)
        if "solvers" not in entries:
            reasons.append("fvSolution has no solvers block.")
        algo = spec["algorithm"]
        if algo not in entries:
            reasons.append(f"fvSolution is missing the '{algo}' algorithm block.")
        solvers_body = _value(entries, "solvers")
        for field_name in spec["fields"]:
            if field_name != "p_rgh" and not re.search(rf"\b{re.escape(field_name)}\b|\(\S*\|{re.escape(field_name)}", solvers_body):
                reasons.append(f"fvSolution has no solver entry covering '{field_name}'.")
    return StepReadiness("ready" if not reasons else "warning", reasons)


def _solver_step(root: Path, edition: str, release: str) -> StepReadiness:
    text = _read(root, "system/controlDict")
    if text is None:
        return StepReadiness("missing", ["system/controlDict is missing."])
    entries = _entries(text)
    reasons = [f"controlDict is missing '{key}'." for key in CONTROL_KEYS if key not in entries]
    solver = _active_solver(root, edition)
    key = "solver" if edition == "foundation" else "application"
    if not solver:
        reasons.append(f"controlDict has no '{key}' entry.")
    elif solver_spec(solver, edition=edition, release=release) is None:
        reasons.append(f"'{solver}' has no exact-version starter contract for {edition} {release}.")
    reasons.extend(distribution_conflicts(edition, text, "system/controlDict"))
    reasons.extend(item["message"] for item in
                   version_boundary_findings(edition, release, text, "system/controlDict"))
    return StepReadiness("ready" if not reasons else "warning", reasons)


def _post_step(root: Path, edition: str = "esi") -> StepReadiness:
    text = _read(root, "system/functions")
    control = _read(root, "system/controlDict") or ""
    reasons = []
    if text is None:
        reasons.append("system/functions is missing.")
    else:
        entries = _entries(text)
        includes = re.findall(r"(?m)^\s*#includeFunc\s+(\S+)", text)
        if not entries and not includes:
            reasons.append("system/functions defines no function objects.")
        for name, value in entries.items():
            body = str(value.get("__block__", "")) if isinstance(value, dict) else ""
            if not body:
                continue
            sub = _entries(body)
            if "probes" in str(value.get("__block__", "")) or "type probes" in body:
                if not _value(sub, "fields").strip():
                    reasons.append(f"Function object '{name}' has no fields entry.")
                locations = sub.get("probeLocations")
                coords = (list(locations) if isinstance(locations, list)
                          else re.findall(r"-?\d+(?:\.\d+)?", _value(sub, "probeLocations")))
                if len(coords) < 3:
                    reasons.append(f"Function object '{name}' has no probeLocations vector.")
    if edition == "esi":
        if not re.search(r"#include(Func)?\s+[\"']?functions[\"']?", control) and "functions\n{" not in control:
            reasons.append("system/functions is not included from controlDict.")
    elif not re.search(r"(?m)^\s*#includeFunc\s+\S+", (text or "") + control):
        reasons.append("system/functions has no #includeFunc entry for Foundation.")
    return StepReadiness("ready" if not reasons else "warning", reasons)


def _job_step(root: Path, spec: dict, edition: str) -> StepReadiness:
    text = _read(root, "Allrun")
    if text is None:
        return StepReadiness("missing", ["Allrun is missing."])
    reasons = []
    if "set -e" not in text and "|| exit" not in text:
        reasons.append("Allrun must stop on the first failing command (set -e or || exit).")
    if "blockMesh" not in text:
        reasons.append("Allrun does not build the mesh with blockMesh.")
    solver = "foamRun" if edition == "foundation" else _active_solver(root, edition)
    if solver and solver not in text:
        reasons.append(f"Allrun does not invoke the selected solver '{solver}'.")
    ranks = re.search(r"mpirun\s+-np\s+(\d+)", text)
    n_sub = re.search(r"numberOfSubdomains\s+(\d+)", _read(root, "system/decomposeParDict") or "")
    if ranks or n_sub:
        if not (ranks and n_sub):
            reasons.append("Parallel run needs both decomposeParDict and mpirun -np.")
        elif int(ranks.group(1)) != int(n_sub.group(1)):
            reasons.append("decomposeParDict numberOfSubdomains differs from mpirun -np ranks.")
        if "decomposePar" not in text or "reconstructPar" not in text:
            reasons.append("Parallel Allrun must run decomposePar before and reconstructPar after the solver.")
        else:
            idx_decomp = text.find("decomposePar")
            idx_solver = text.find(solver or "foamRun")
            idx_recon = text.find("reconstructPar")
            if not (0 <= idx_decomp < idx_solver < idx_recon):
                reasons.append("Allrun order must be decomposePar, solver, reconstructPar.")
    if re.search(r"(?m)^\s*module load\s*$", text):
        reasons.append("Allrun has an empty module load command.")
    return StepReadiness("ready" if not reasons else "warning", reasons)


def case_readiness(root: str | Path, *, edition: str = "esi",
                   release: str = "v2312") -> dict[str, StepReadiness]:
    """Compute readiness for each Case Setup step from file contents and cross-file checks."""
    base = Path(root) if root is not None else None
    if base is None or not base.is_dir():
        return {step_id: StepReadiness("missing", ["No case folder is open."])
                for step_id in STEP_IDS}
    geometry, patches = _mesh_step(base)
    solver = _active_solver(base, edition)
    spec = solver_spec(solver, edition=edition, release=release) if solver else None
    if spec is None:
        fallback = "incompressibleFluid" if edition == "foundation" else "simpleFoam"
        spec = solver_spec(fallback, edition=edition, release=release)
    result = {
        "workflow.geometry": geometry,
        "workflow.physics": _physics_step(base, spec, edition),
        "workflow.boundary": _boundary_step(base, spec, patches, edition, release),
        "workflow.numerics": _numerics_step(base, spec),
        "workflow.solver": _solver_step(base, edition, release),
        "workflow.post": _post_step(base, edition),
        "workflow.job": _job_step(base, spec, edition),
    }
    return result


def case_is_ready(root: str | Path, *, edition: str = "esi",
                  release: str = "v2312") -> bool:
    return all(item.state == "ready" for item in case_readiness(root, edition=edition,
                                                               release=release).values())


__all__ = ["StepReadiness", "STEP_IDS", "case_readiness", "case_is_ready",
           "expected_fields", "DEFAULT_GEOMETRY"]
