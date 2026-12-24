"""Rebuild W10-W12 Registry v2 entries from documented official sources.

Facts only, short own-words summaries; no OpenFOAM GPLv3 source or manual text.
URLs are opened directly in the round that generates the pack data.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1] / "src/openfoam_case_studio/data/packs"
TODAY = "2026-12-23"
ESI = "https://doc.openfoam.com/2312/"
FOUND = "https://doc.cfd.direct/openfoam/user-guide-v12/"

ESI_SOURCES: dict[str, tuple[str, str, str]] = {
    "w10-bc-index": (ESI + "tools/processing/boundary-conditions/", "Usage; categories", "Patch-wise boundaryField assignment and BC categories."),
    "w10-bc-fixedvalue": (ESI + "tools/processing/boundary-conditions/rtm/derived/general/fixedValue/", "Usage", "Dirichlet fixedValue requires a value entry."),
    "w10-bc-zerogradient": (ESI + "tools/processing/boundary-conditions/rtm/derived/general/zeroGradient/", "Usage; Properties", "Neumann zero gradient applies to all variable types."),
    "w10-bc-noslip": (ESI + "tools/processing/boundary-conditions/rtm/derived/wall/noSlip/", "Description; Field file", "Wall velocity fixed to zero; type is the only field-file key."),
    "w10-bc-slip": (ESI + "tools/processing/boundary-conditions/rtm/derived/wall/slip/", "Description; Usage", "Wall slip condition with zero normal velocity."),
    "w10-bc-pinletoutletvel": (ESI + "tools/processing/boundary-conditions/rtm/derived/inletOutlet/pressureInletOutletVelocity/", "Usage", "Velocity outlet condition with tangentialVelocity, value and optional phi."),
    "w10-bc-totalpressure": (ESI + "tools/processing/boundary-conditions/rtm/derived/inletOutlet/totalPressure/", "Description; Field file table", "Total pressure sets static pressure from p0 with conditional compressible entries."),
    "w10-bc-fixedflux": (ESI + "tools/processing/boundary-conditions/rtm/derived/inlet/fixedFluxPressure/", "Description; Field file", "Pressure gradient adjusted to match the specified boundary flux."),
    "w10-bc-kqr": (ESI + "tools/processing/boundary-conditions/rtm/derived/wall/kqRWallFunction/", "Field file", "k/q/R wall function inherits zeroGradient."),
    "w10-bc-epsilonwf": (ESI + "tools/processing/boundary-conditions/rtm/derived/wall/epsilonWallFunction/", "Field file table", "epsilon wall function with optional lowReCorrection default false."),
    "w10-bc-nutk": (ESI + "tools/processing/boundary-conditions/rtm/derived/wall/nutkWallFunction/", "Field file", "k-based turbulence viscosity wall function."),
    "w10-bc-symmetry": (ESI + "tools/processing/boundary-conditions/rtm/constraint/symmetryPlane/", "Usage", "Symmetry plane constraint."),
    "w10-bc-empty": (ESI + "tools/processing/boundary-conditions/rtm/constraint/empty/", "Usage", "Empty constraint for pseudo-1D/2D cases."),
    "w10-bc-combinations": (ESI + "tools/processing/boundary-conditions/common-combinations/", "Incompressible; Return flow options", "Documented inlet/outlet pairings and stability notes."),
    "w11-postprocess": (ESI + "tools/post-processing/utilities/postProcess/", "Usage; Synopsis; Command line", "postProcess runs controlDict functions or -func/-funcs function objects on time directories."),
    "src-2312-forces": (
        "https://gitlab.com/openfoam/core/openfoam/-/raw/OpenFOAM-v2312/src/functionObjects/forces/forces/forces.C",
        "forces::read", "forces reads writeFields with false as the fallback."),
    "src-2312-forces-axes": (
        "https://gitlab.com/openfoam/core/openfoam/-/raw/OpenFOAM-v2312/src/functionObjects/forces/forces/forces.C",
        "forces::setCoordinateSystem",
        "liftDir and dragDir are mandatory with CofR and have no fallback value."),
    "w11-forces": (ESI + "tools/post-processing/function-objects/forces/forces/", "Usage", "forces requires type, libs libforces.so and patches."),
    "w11-forcecoeffs": (ESI + "tools/post-processing/function-objects/forces/forceCoeffs/", "Usage", "forceCoeffs requires type, libs libforces.so and patches; optional reference values."),
    "w11-fieldaverage": (ESI + "tools/post-processing/function-objects/field/fieldAverage/", "Usage table", "fieldAverage requires type, libs fieldFunctionObjects and fields subdicts."),
    "w11-wallstress": (ESI + "tools/post-processing/function-objects/field/wallShearStress/", "Usage table", "wallShearStress requires type and libs; patches defaults to all wall patches."),
    "w11-yplus": (ESI + "tools/post-processing/function-objects/field/yPlus/", "Usage table", "yPlus requires type and libs fieldFunctionObjects."),
    "w12-parallel": (ESI + "tools/parallel/", "The decomposeParDict; Utilities", "numberOfSubdomains mandatory; method list includes none, manual, simple, hierarchical, kahip, metis, scotch, structured, multiLevel."),
    "w12-redistribute": (ESI + "tools/parallel/redistributePar/", "Overview; Usage", "redistributePar repartitions in parallel with documented -decompose/-reconstruct/-decomposeParDict options."),
    "w12-dynamicmesh": (ESI + "tools/processing/mesh-motion/", "Usage", "constant/dynamicMeshDict selects dynamicFvMesh and optional motionSolverLibs/motionSolver."),
    "w12-fvoptions": (ESI + "fundamentals/case-structure/fvoptions/", "Overview", "system/fvOptions holds run-time sources, corrections and constraints."),
    "w12-casestructure": (ESI + "fundamentals/case-structure/", "Overview", "Case directories: system, constant and initial time fields."),
}
FOUND_SOURCES: dict[str, tuple[str, str, str]] = {
    "w12-f12-parallel": (FOUND + "running-applications-parallel", "3.4.1; 3.4.3", "Foundation 12 decomposeParDict keys numberOfSubdomains, method (simple, hierarchical, scotch), decomposePar and reconstructPar."),
    "w12-f12-fvmodels": ("https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/src/finiteVolume/cfdTools/general/fvModels/fvModels.C", "createIOobject; constructor", "Foundation 12 reads fvModels from constant with legacy fvOptions fallback and separates fvConstraint model types."),
    "w11-f12-postcli": (FOUND + "post-processing-cli", "7.2.1; 7.2.2", "Foundation 12 uses system/functions with #includeFunc and foamPostProcess."),
    "w11-f12-postfunc": (FOUND + "post-processing-functionality", "7.3.3; 7.3.12", "Foundation 12 packaged forceCoeffsIncompressible, forcesIncompressible, probes and internalProbes."),
    "w10-f12-bc": (FOUND + "derived-boundary-conditions", "6.4.1; 6.4.3", "Foundation 12 inletOutlet, totalPressure, prghTotalPressure, pressureInletOutletVelocity and fixedFluxPressure examples."),
    "w10-f12-boundaries": (FOUND + "boundaries", "5.3", "Foundation 12 mesh boundary types: patch, wall, symmetryPlane, cyclic, processor."),
}


def _param(name: str, value_type: str, required: bool = False, status: str = "unknown",
           default: Any = None, choices: list[str] | None = None, *, src: str = "") -> dict[str, Any]:
    return {
        "name": name, "value_type": value_type, "required": required,
        "default_status": status, "default_value": default, "choices": choices or [],
        "dimensions": None, "source_ids": [src] if src else [],
    }


def _src(source_id: str, edition: str, release: str,
         mapping: dict[str, tuple[str, str, str]]) -> dict[str, str]:
    url, locator, summary = mapping[source_id]
    return {"source_id": source_id, "url": url, "locator": locator,
            "accessed_utc": TODAY, "edition": edition, "release": release,
            "summary": summary}


def _entry(edition: str, release: str, kind: str, name: str, target: str,
           key_path: str, params: list[dict[str, Any]], sources: list[str],
           *, status: str = "documented", pstatus: str = "partial",
           field_evidence: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    mapping = ESI_SOURCES if edition == "esi" else FOUND_SOURCES
    clean_sources = []
    for source_id in sources:
        src = _src(source_id, edition, release, mapping)
        clean_sources.append({key: src[key] for key in ("source_id", "url", "locator", "accessed_utc")})
    return {
        "entry_id": f"{edition}.{release}.{kind}.{name}",
        "edition": edition, "release": release, "kind": kind,
        "target_file": target, "key_path": key_path,
        "parameters": params, "verification_status": status,
        "parameter_status": pstatus, "field_evidence": field_evidence or [],
        "sources": clean_sources, "value_type": "subdict",
    }


def _bc(edition: str, release: str, name: str, primary: str,
        params: list[dict[str, Any]], *, fields: list[str] | None = None) -> dict[str, Any]:
    return _entry(edition, release, "boundaryCondition", name, "*", name, params, [primary],
                  field_evidence=[{"field": field, "value": name, "source_ids": []}
                                  for field in (fields or [])])


def esi_entries() -> list[dict[str, Any]]:
    e, r = "esi", "v2312"
    t = _param
    bcs = [
        _bc(e, r, "fixedValue", "w10-bc-fixedvalue",
            [t("type", "word", True, "documented", "fixedValue", src="w10-bc-fixedvalue"),
             t("value", "vector", True, src="w10-bc-fixedvalue")]),
        _bc(e, r, "zeroGradient", "w10-bc-zerogradient",
            [t("type", "word", True, "documented", "zeroGradient", src="w10-bc-zerogradient")]),
        _bc(e, r, "noSlip", "w10-bc-noslip",
            [t("type", "word", True, "documented", "noSlip", src="w10-bc-noslip")], fields=["U"]),
        _bc(e, r, "slip", "w10-bc-slip",
            [t("type", "word", True, "documented", "slip", src="w10-bc-slip")], fields=["U"]),
        _bc(e, r, "inletOutlet", "w10-bc-combinations",
            [t("type", "word", True, "documented", "inletOutlet", src="w10-bc-combinations"),
             t("inletValue", "vector", True, src="w10-bc-combinations")],
            fields=["U"]),
        _bc(e, r, "pressureInletOutletVelocity", "w10-bc-pinletoutletvel",
            [t("type", "word", True, "documented", "pressureInletOutletVelocity", src="w10-bc-pinletoutletvel"),
             t("tangentialVelocity", "vector", False, "documented", "uniform (0 0 0)",
               src="w10-bc-pinletoutletvel"),
             t("value", "vector", True, src="w10-bc-pinletoutletvel"),
             t("phi", "word", False, "documented", "phi", src="w10-bc-pinletoutletvel")],
            fields=["U"]),
        _bc(e, r, "totalPressure", "w10-bc-totalpressure",
            [t("type", "word", True, "documented", "totalPressure", src="w10-bc-totalpressure"),
             t("p0", "scalar", True, src="w10-bc-totalpressure"),
             t("U", "word", False, "documented", "U", src="w10-bc-totalpressure"),
             t("phi", "word", False, "documented", "phi", src="w10-bc-totalpressure"),
             t("rho", "word", False, "documented", "rho", src="w10-bc-totalpressure"),
             t("psi", "word", False, "documented", "none", src="w10-bc-totalpressure")],
            fields=["p"]),
        _bc(e, r, "fixedFluxPressure", "w10-bc-fixedflux",
            [t("type", "word", True, "documented", "fixedFluxPressure", src="w10-bc-fixedflux")],
            fields=["p"]),
        _bc(e, r, "kqRWallFunction", "w10-bc-kqr",
            [t("type", "word", True, "documented", "kqRWallFunction", src="w10-bc-kqr")],
            fields=["k"]),
        _bc(e, r, "epsilonWallFunction", "w10-bc-epsilonwf",
            [t("type", "word", True, "documented", "epsilonWallFunction", src="w10-bc-epsilonwf"),
             t("lowReCorrection", "switch", False, "documented", "false", src="w10-bc-epsilonwf")],
            fields=["epsilon"]),
        _bc(e, r, "nutkWallFunction", "w10-bc-nutk",
            [t("type", "word", True, "documented", "nutkWallFunction", src="w10-bc-nutk")],
            fields=["nut"]),
        _bc(e, r, "symmetryPlane", "w10-bc-symmetry",
            [t("type", "word", True, "documented", "symmetryPlane", src="w10-bc-symmetry")]),
        _bc(e, r, "empty", "w10-bc-empty",
            [t("type", "word", True, "documented", "empty", src="w10-bc-empty")]),
    ]
    functions = [
        _entry(e, r, "functionObject", "forces", "system/functions", "forces",
               [t("type", "word", True, "documented", "forces", src="w11-forces"),
                t("libs", "list", True, "documented", '("libforces.so")', src="w11-forces"),
                t("patches", "list", True, src="w11-forces"),
                t("p", "word", False, "documented", "p", src="w11-forces"),
                t("U", "word", False, "documented", "U", src="w11-forces"),
                t("rho", "word", False, "documented", "rho", src="w11-forces"),
                t("pRef", "scalar", False, "documented", "0", src="w11-forces"),
                t("porosity", "switch", False, "documented", "no", src="w11-forces"),
                t("writeFields", "switch", False, "documented", "no", src="src-2312-forces")],
               ["w11-forces", "src-2312-forces"]),
        _entry(e, r, "functionObject", "forceCoeffs", "system/functions", "forceCoeffs",
               [t("type", "word", True, "documented", "forceCoeffs", src="w11-forcecoeffs"),
                t("libs", "list", True, "documented", '("libforces.so")', src="w11-forcecoeffs"),
                t("patches", "list", True, src="w11-forcecoeffs"),
                t("p", "word", False, "documented", "p", src="w11-forcecoeffs"),
                t("U", "word", False, "documented", "U", src="w11-forcecoeffs"),
                t("pRef", "scalar", False, "documented", "0", src="w11-forcecoeffs"),
                t("magUInf", "scalar", True, src="w11-forcecoeffs"),
                t("lRef", "scalar", True, src="w11-forcecoeffs"),
                t("Aref", "scalar", True, src="w11-forcecoeffs"),
                t("liftDir", "vector", True, src="src-2312-forces-axes"),
                t("dragDir", "vector", True, src="src-2312-forces-axes")],
               ["w11-forcecoeffs", "src-2312-forces-axes"]),
        _entry(e, r, "functionObject", "fieldAverage", "system/functions", "fieldAverage",
               [t("type", "word", True, "documented", "fieldAverage", src="w11-fieldaverage"),
                t("libs", "list", True, "documented", "(fieldFunctionObjects)", src="w11-fieldaverage"),
                t("fields", "list", True, src="w11-fieldaverage"),
                t("restartOnRestart", "switch", False, "documented", "false", src="w11-fieldaverage"),
                t("restartOnOutput", "switch", False, "documented", "false", src="w11-fieldaverage"),
                t("periodicRestart", "switch", False, "documented", "false", src="w11-fieldaverage")],
               ["w11-fieldaverage"]),
        _entry(e, r, "functionObject", "wallShearStress", "system/functions", "wallShearStress",
               [t("type", "word", True, "documented", "wallShearStress", src="w11-wallstress"),
                t("libs", "list", True, "documented", "(fieldFunctionObjects)", src="w11-wallstress"),
                t("patches", "list", False, src="w11-wallstress")],
               ["w11-wallstress"]),
        _entry(e, r, "functionObject", "yPlus", "system/functions", "yPlus",
               [t("type", "word", True, "documented", "yPlus", src="w11-yplus"),
                t("libs", "list", True, "documented", "(fieldFunctionObjects)", src="w11-yplus")],
               ["w11-yplus"]),
    ]
    utilities = [
        _entry(e, r, "utility", "postProcess", "*", "postProcess", [],
               ["w11-postprocess"], pstatus="partial")
        | {"command_line": {"options": [
            {"flag": "-func", "takes_value": True, "value_type": "word", "required": False,
             "source_ids": ["w11-postprocess"]},
            {"flag": "-funcs", "takes_value": True, "value_type": "list", "required": False,
             "source_ids": ["w11-postprocess"]},
        ], "arguments": []}},
        _entry(e, r, "utility", "decomposePar", "*", "decomposePar", [],
               ["w12-parallel"], pstatus="partial")
        | {"command_line": {"options": [
            {"flag": "-decomposeParDict", "takes_value": True, "value_type": "path",
             "required": False, "source_ids": ["w12-parallel"]},
        ], "arguments": []}},
        _entry(e, r, "utility", "reconstructPar", "*", "reconstructPar", [],
               ["w12-parallel"], pstatus="partial")
        | {"command_line": {"options": [], "arguments": []}},
        _entry(e, r, "utility", "redistributePar", "*", "redistributePar", [],
               ["w12-redistribute"], pstatus="partial")
        | {"command_line": {"options": [
            {"flag": flag, "takes_value": takes, "value_type": vtype, "required": False,
             "source_ids": ["w12-redistribute"]}
            for flag, takes, vtype in (("-decompose", False, None),
                                       ("-reconstruct", False, None),
                                       ("-decomposeParDict", True, "path"),
                                       ("-dry-run", False, None),
                                       ("-parallel", False, None))
        ], "arguments": []}},
    ]
    # Clean None value_type from command_line options (schema only validates when present).
    for opt in utilities[-1]["command_line"]["options"]:
        if opt["value_type"] is None:
            opt.pop("value_type")

    parallel = [
        _entry(e, r, "dictionary", "decomposeParDict", "system/decomposeParDict", "decomposeParDict",
               [t("numberOfSubdomains", "label", True, src="w12-parallel"),
                t("method", "word", True, src="w12-parallel",
                  choices=["none", "manual", "simple", "hierarchical", "kahip", "metis",
                           "scotch", "structured", "multiLevel"])],
               ["w12-parallel"], pstatus="partial"),
        _entry(e, r, "keyword", "decomposeParDict.numberOfSubdomains",
               "system/decomposeParDict", "numberOfSubdomains",
               [t("numberOfSubdomains", "label", True, src="w12-parallel")],
               ["w12-parallel"], pstatus="complete")
        | {"value_type": "label", "required": True},
        _entry(e, r, "keyword", "decomposeParDict.method",
               "system/decomposeParDict", "method",
               [t("method", "word", True, src="w12-parallel",
                  choices=["none", "manual", "simple", "hierarchical", "kahip", "metis",
                           "scotch", "structured", "multiLevel"])],
               ["w12-parallel"], pstatus="complete")
        | {"value_type": "word", "required": True,
           "choices": ["none", "manual", "simple", "hierarchical", "kahip", "metis",
                       "scotch", "structured", "multiLevel"]},
        _entry(e, r, "dictionary", "dynamicMeshDict", "constant/dynamicMeshDict", "dynamicMeshDict",
               [t("dynamicFvMesh", "word", True, src="w12-dynamicmesh"),
                t("motionSolverLibs", "list", False, src="w12-dynamicmesh"),
                t("motionSolver", "word", False, src="w12-dynamicmesh")],
               ["w12-dynamicmesh"]),
        _entry(e, r, "dictionary", "fvOptions", "system/fvOptions", "fvOptions",
               [t("type", "word", True, src="w12-fvoptions")], ["w12-fvoptions"]),
    ]
    return bcs + functions + utilities + parallel


def foundation_entries() -> list[dict[str, Any]]:
    e, r = "foundation", "12"
    t = _param
    bcs = [
        _bc(e, r, "inletOutlet", "w10-f12-bc",
            [t("type", "word", True, "documented", "inletOutlet", src="w10-f12-bc"),
             t("inletValue", "vector", True, src="w10-f12-bc"),
             t("value", "vector", False, src="w10-f12-bc")]),
        _bc(e, r, "totalPressure", "w10-f12-bc",
            [t("type", "word", True, "documented", "totalPressure", src="w10-f12-bc"),
             t("p0", "scalar", True, src="w10-f12-bc")]),
        _bc(e, r, "prghTotalPressure", "w10-f12-bc",
            [t("type", "word", True, "documented", "prghTotalPressure", src="w10-f12-bc"),
             t("p0", "scalar", True, src="w10-f12-bc")], fields=["p_rgh"]),
        _bc(e, r, "pressureInletOutletVelocity", "w10-f12-bc",
            [t("type", "word", True, "documented", "pressureInletOutletVelocity", src="w10-f12-bc"),
             t("value", "vector", False, src="w10-f12-bc")], fields=["U"]),
        _bc(e, r, "fixedFluxPressure", "w10-f12-bc",
            [t("type", "word", True, "documented", "fixedFluxPressure", src="w10-f12-bc"),
             t("value", "scalar", False, src="w10-f12-bc")], fields=["p"]),
        _bc(e, r, "noSlip", "w10-f12-bc",
            [t("type", "word", True, "documented", "noSlip", src="w10-f12-bc")], fields=["U"]),
        _bc(e, r, "zeroGradient", "w10-f12-bc",
            [t("type", "word", True, "documented", "zeroGradient", src="w10-f12-bc")]),
    ]
    functions = [
        _entry(e, r, "utility", "foamPostProcess", "*", "foamPostProcess", [],
               ["w11-f12-postcli"], pstatus="partial")
        | {"command_line": {"options": [
            {"flag": "-list", "takes_value": False, "required": False,
             "source_ids": ["w11-f12-postcli"]}], "arguments": []}},
        _entry(e, r, "keyword", "controlDict.functionsInclude", "system/controlDict",
               "#includeFunc", [t("includeFunc", "word", True, src="w11-f12-postcli")],
               ["w11-f12-postcli"], pstatus="partial")
        | {"value_type": "word", "required": False, "default_status": "unknown"},
        _entry(e, r, "functionObject", "probes", "system/functions", "probes",
               [t("type", "word", True, "documented", "probes", src="w11-f12-postfunc"),
                t("fields", "list", True, src="w11-f12-postfunc"),
                t("probeLocations", "list", True, src="w11-f12-postfunc")],
               ["w11-f12-postfunc"]),
        _entry(e, r, "functionObject", "internalProbes", "system/functions", "internalProbes",
               [t("type", "word", True, "documented", "internalProbes", src="w11-f12-postfunc")],
               ["w11-f12-postfunc"]),
        _entry(e, r, "functionObject", "forceCoeffsIncompressible", "system/functions",
               "forceCoeffsIncompressible",
               [t("type", "word", True, "documented", "forceCoeffsIncompressible",
                  src="w11-f12-postfunc")], ["w11-f12-postfunc"]),
        _entry(e, r, "functionObject", "forcesIncompressible", "system/functions",
               "forcesIncompressible",
               [t("type", "word", True, "documented", "forcesIncompressible",
                  src="w11-f12-postfunc")], ["w11-f12-postfunc"]),
    ]
    parallel = [
        _entry(e, r, "dictionary", "decomposeParDict", "system/decomposeParDict", "decomposeParDict",
               [t("numberOfSubdomains", "label", True, src="w12-f12-parallel"),
                t("method", "word", True, src="w12-f12-parallel",
                  choices=["simple", "hierarchical", "scotch"])],
               ["w12-f12-parallel"], pstatus="partial"),
        _entry(e, r, "keyword", "decomposeParDict.numberOfSubdomains",
               "system/decomposeParDict", "numberOfSubdomains",
               [t("numberOfSubdomains", "label", True, src="w12-f12-parallel")],
               ["w12-f12-parallel"], pstatus="complete")
        | {"value_type": "label", "required": True, "default_status": "unknown"},
        _entry(e, r, "keyword", "decomposeParDict.method", "system/decomposeParDict", "method",
               [t("method", "word", True, src="w12-f12-parallel",
                  choices=["simple", "hierarchical", "scotch"])],
               ["w12-f12-parallel"], pstatus="complete")
        | {"value_type": "word", "required": True,
           "choices": ["simple", "hierarchical", "scotch"]},
        _entry(e, r, "utility", "decomposePar", "*", "decomposePar", [],
               ["w12-f12-parallel"], pstatus="partial")
        | {"command_line": {"options": [], "arguments": []}},
        _entry(e, r, "utility", "reconstructPar", "*", "reconstructPar", [],
               ["w12-f12-parallel"], pstatus="partial")
        | {"command_line": {"options": [], "arguments": []}},
        _entry(e, r, "dictionary", "fvModels", "constant/fvModels", "fvModels",
               [t("type", "word", True, src="w12-f12-fvmodels")], ["w12-f12-fvmodels"]),
    ]
    return bcs + functions + parallel


def _write(edition: str, release: str, additions: list[dict[str, Any]],
           sources: dict[str, tuple[str, str, str]]) -> None:
    pack_dir = ROOT / edition / release
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    entries = json.loads((pack_dir / "entries.json").read_text(encoding="utf-8"))
    additions_by_id = {item["entry_id"]: item for item in additions}
    entries = [additions_by_id.get(item["entry_id"], item) for item in entries]
    present = {item["entry_id"] for item in entries}
    entries.extend(item for eid, item in additions_by_id.items() if eid not in present)
    declared = {src["source_id"] for src in manifest["provenance"]}
    for source_id, (url, locator, summary) in sources.items():
        if source_id not in declared:
            manifest["provenance"].append(
                _src(source_id, edition, release, {source_id: (url, locator, summary)}))
            declared.add(source_id)
    manifest["entry_count"] = len(entries)
    (pack_dir / "entries.json").write_text(
        json.dumps(entries, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    manifest["files"]["entries.json"] = hashlib.sha256(
        (pack_dir / "entries.json").read_bytes()).hexdigest()
    (pack_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"{edition}.{release}: {len(entries)} entries, {len(manifest['provenance'])} sources")


def main() -> None:
    _write("esi", "v2312", esi_entries(), ESI_SOURCES)
    _write("foundation", "12", foundation_entries(), FOUND_SOURCES)


if __name__ == "__main__":
    main()
