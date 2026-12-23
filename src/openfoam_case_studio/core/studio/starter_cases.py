"""Complete, small, self-consistent starter cases with patch-driven boundary fields (HO3/W07/W09)."""

from __future__ import annotations

import re
from dataclasses import dataclass

from openfoam_case_studio.core.openfoam_core import FIELD_DIMS
from openfoam_case_studio.core.version_facts import (
    load_version_facts, provenance_for, release_docs_url, solver_spec,
)

KINEMATIC_P = "[0 2 -2 0 0 0 0]"
ABSOLUTE_P = "[1 -1 -2 0 0 0 0]"

DEFAULT_GEOMETRY = {
    "length_x": "1", "length_y": "0.2", "length_z": "0.2",
    "cells_x": "20", "cells_y": "4", "cells_z": "4",
    "convert_to_meters": "1",
}


@dataclass(frozen=True)
class MeshPatch:
    name: str
    kind: str  # "patch" or "wall"
    role: str  # "inlet", "outlet", "wall", "symmetry", "other"
    faces: str = ""


def default_patches() -> list[MeshPatch]:
    return [
        MeshPatch("inlet", "patch", "inlet", "(0 4 7 3)"),
        MeshPatch("outlet", "patch", "outlet", "(1 2 6 5)"),
        MeshPatch("walls", "wall", "wall", "(0 1 5 4) (3 7 6 2) (0 3 2 1) (4 5 6 7)"),
    ]


def top_list_body(text: str, heading: str, *, opening: str = "(",
                  closing: str = ")") -> str:
    """Return the text inside a top-level `heading ( ... )` or `{ ... }` list."""
    pattern = rf"(?m)^\s*{re.escape(heading)}\s*{re.escape(opening)}"
    match = re.search(pattern, text)
    if match is None:
        return ""
    start = match.end() - 1
    depth = 0
    for index in range(start, len(text)):
        if text[index] == opening:
            depth += 1
        elif text[index] == closing:
            depth -= 1
            if depth == 0:
                return text[start + 1:index]
    return text[start + 1:]


def _role_for(name: str, kind: str) -> str:
    lower = name.lower()
    if "inlet" in lower and "outlet" not in lower:
        return "inlet"
    if "outlet" in lower or "exit" in lower:
        return "outlet"
    if "symmetr" in lower:
        return "symmetry"
    if kind == "wall" or "wall" in lower:
        return "wall"
    return "other"


def parse_mesh_patches(text: str) -> list[MeshPatch]:
    """Read patch names, types and face lists from blockMeshDict boundary block."""
    body = top_list_body(text, "boundary")
    if not body:
        return []
    patches: list[MeshPatch] = []
    pattern = re.compile(r"([A-Za-z0-9_][A-Za-z0-9_.+-]*)\s*\{([^{}]*)\}", re.S)
    for match in pattern.finditer(body):
        name, content = match.group(1), match.group(2)
        kind_match = re.search(r"\btype\s+(\S+)\s*;", content)
        faces_match = re.search(r"\bfaces\s*\(([^;]*)\)\s*;", content, re.S)
        kind = kind_match.group(1).strip('"') if kind_match else "patch"
        if kind not in {"patch", "wall", "empty", "symmetryPlane", "symmetry", "cyclic"}:
            continue
        patches.append(MeshPatch(name, kind, _role_for(name, kind),
                                 " ".join(faces_match.group(1).split()) if faces_match else ""))
    return patches


def foam_header(object_name: str, class_name: str = "dictionary",
                *, edition: str = "esi", release: str = "v2312") -> str:
    """Readable FoamFile header; Foundation 11-13 tutorials omit the version field."""
    lines = ["FoamFile", "{"]
    if edition == "esi":
        lines.append("    version     2.0;")
    lines.extend(["    format      ascii;", f"    class       {class_name};",
                  f"    object      {object_name};", "}", ""])
    _ = release
    return "\n".join(lines) + "\n"


def _geometry_blockmesh(patches: list[MeshPatch], geometry: dict[str, str]) -> str:
    g = {**DEFAULT_GEOMETRY, **geometry}
    lx, ly, lz = (g[k] for k in ("length_x", "length_y", "length_z"))
    nx, ny, nz = (g[k] for k in ("cells_x", "cells_y", "cells_z"))
    vertices = (
        "    (0 0 0)\n"
        f"    ({lx} 0 0)\n"
        f"    ({lx} {ly} 0)\n"
        f"    (0 {ly} 0)\n"
        f"    (0 0 {lz})\n"
        f"    ({lx} 0 {lz})\n"
        f"    ({lx} {ly} {lz})\n"
        f"    (0 {ly} {lz})\n"
    )
    lines = [foam_header("blockMeshDict"),
             f"convertToMeters {g['convert_to_meters']};\n", "vertices\n(", vertices, ");\n",
             "blocks\n(\n    hex (0 1 2 3 4 5 6 7)",
             f"({nx} {ny} {nz}) simpleGrading (1 1 1)\n);\n",
             "edges\n(\n);\n", "boundary\n("]
    for patch in patches:
        face_text = patch.faces or "(0 4 7 3)"
        lines.append(f"    {patch.name}\n    {{\n        type {patch.kind};\n"
                     f"        faces\n        (\n            {face_text}\n        );\n    }}")
    lines.extend([");\n", "mergePatchPairs\n(\n);\n"])
    return "\n".join(lines)


def _bc_for(field: str, patch: MeshPatch, *, inlet_velocity: str,
            turbulence: str) -> str:
    kind = patch.kind
    role = patch.role
    if kind in {"symmetry", "symmetryPlane", "empty", "cyclic"}:
        return f"        type {kind};"
    if field == "U":
        if role == "inlet":
            return f"        type fixedValue;\n        value uniform {inlet_velocity};"
        if role == "outlet":
            return "        type zeroGradient;"
        return "        type noSlip;"
    if field in {"p", "p_rgh"}:
        if role == "outlet":
            return "        type fixedValue;\n        value uniform 0;"
        return "        type zeroGradient;"
    if field in {"k", "epsilon", "omega", "nut"}:
        if role == "inlet":
            value = {"k": "0.00375", "epsilon": "0.1", "omega": "1.5", "nut": "0"}.get(field, "0")
            return f"        type fixedValue;\n        value uniform {value};"
        if role == "wall" and kind == "wall":
            suffix = {"k": "kqRWallFunction", "epsilon": "epsilonWallFunction",
                      "omega": "omegaWallFunction", "nut": "nutkWallFunction"}.get(field)
            if suffix and turbulence != "none":
                return f"        type {suffix};\n        value uniform 0;"
            return "        type zeroGradient;"
        return "        type zeroGradient;"
    if field == "T":
        if role == "inlet":
            return "        type fixedValue;\n        value uniform 300;"
        if role == "wall" and kind == "wall":
            return "        type fixedValue;\n        value uniform 300;"
        return "        type zeroGradient;"
    if field.startswith("alpha"):
        if role == "inlet":
            return "        type fixedValue;\n        value uniform 1;"
        if role == "outlet":
            return "        type inletOutlet;\n        inletValue uniform 0;\n        value uniform 0;"
        return "        type zeroGradient;"
    return "        type zeroGradient;"


def _field_value(field: str, spec: dict, turbulence: str) -> tuple[str, str]:
    """Return (dimensions, internalField) using documented v2312 field dimensions."""
    if field == "p":
        dims = KINEMATIC_P if spec["pressure"] == "kinematic" else ABSOLUTE_P
        return dims, "uniform 0"
    if field in FIELD_DIMS:
        dims = FIELD_DIMS[field]
    elif field == "nut":
        dims = "[0 2 -1 0 0 0 0]"
    else:
        dims = "[0 0 0 0 0 0 0]"
    initial = {"U": "uniform (0 0 0)", "k": "uniform 0.00375",
               "epsilon": "uniform 0.1", "omega": "uniform 1.5",
               "T": "uniform 300", "alpha.water": "uniform 0",
               "p_rgh": "uniform 0", "nut": "uniform 0"}.get(field, "uniform 0")
    _ = turbulence
    return dims, initial


def build_field_text(field: str, patches: list[MeshPatch], spec: dict, *,
                     inlet_velocity: str = "(1 0 0)",
                     edition: str = "esi", release: str = "v2312") -> str:
    """Render one complete 0/<field> dictionary for all mesh patches."""
    dims, initial = _field_value(field, spec, spec.get("turbulence", "none"))
    cls = "volVectorField" if field == "U" else "volScalarField"
    lines = [foam_header(field, cls, edition=edition, release=release),
             f"dimensions      {dims};\n", f"internalField   {initial};\n",
             "boundaryField\n{"]
    for patch in patches:
        lines.append(f"    {patch.name}\n    {{\n"
                     + _bc_for(field, patch, inlet_velocity=inlet_velocity,
                               turbulence=spec.get("turbulence", "none")) + "\n    }")
    lines.append("}\n")
    return "\n".join(lines)


def sync_field_patches(text: str, patches: list[MeshPatch], field: str,
                       spec: dict, *, inlet_velocity: str = "(1 0 0)") -> str:
    """Replace only boundaryField so every mesh patch is covered; keep other content."""
    match = re.search(r"(?m)^boundaryField\s*\{", text)
    if match is None:
        return text
    start = match.end() - 1
    depth = 0
    end = len(text)
    for index in range(start, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                end = index + 1
                break
    rendered = build_field_text(field, patches, spec, inlet_velocity=inlet_velocity)
    new_block = rendered[rendered.index("boundaryField"):].rstrip()
    return text[:start] + new_block[new_block.index("{"):] + text[end:]


def _fv_schemes(spec: dict) -> str:
    lines = [foam_header("fvSchemes"),
             "ddtSchemes\n{\n    default         " + spec["ddt"] + ";\n}\n",
             "gradSchemes\n{\n    default         Gauss linear;\n}\n",
             "divSchemes\n{\n    default         none;\n",
             "    div(phi,U)      bounded Gauss linearUpwind grad(U);\n"]
    if spec.get("turbulence") == "RAS":
        lines.append("    div(phi,k)      bounded Gauss limitedLinear 1;\n"
                     "    div(phi,epsilon) bounded Gauss limitedLinear 1;\n"
                     "    div(phi,omega)  bounded Gauss limitedLinear 1;\n")
    lines.extend(["    div(nonlinearStress) Gauss linear;\n",
                  "    div((nuEff*dev2(T(grad(U))))) Gauss linear;\n}\n",
                  "laplacianSchemes\n{\n    default         Gauss linear corrected;\n}\n",
                  "interpolationSchemes\n{\n    default         linear;\n}\n",
                  "snGradSchemes\n{\n    default         corrected;\n}\n"])
    return "\n".join(lines)


def _fv_solution(spec: dict) -> str:
    fields = list(spec["fields"])
    lines = [foam_header("fvSolution"), "solvers\n{"]
    if "p" in fields or "p_rgh" in fields:
        lines.append("    p\n    {\n        solver          GAMG;\n"
                     "        smoother        GaussSeidel;\n"
                     "        tolerance       1e-06;\n        relTol          0.01;\n    }\n"
                     "    pFinal\n    {\n        $p;\n        relTol          0;\n    }\n")
    scalar_fields = [f for f in fields if f not in {"U", "p", "p_rgh"}]
    lines.append('    "(U|' + "|".join(scalar_fields) + ')"\n'
                 "    {\n        solver          smoothSolver;\n"
                 "        smoother        symGaussSeidel;\n"
                 "        tolerance       1e-05;\n        relTol          0.01;\n    }\n}\n")
    algorithm = spec["algorithm"]
    lines.append(f"{algorithm}\n{{\n    nNonOrthogonalCorrectors 0;\n")
    if algorithm == "PIMPLE":
        lines.append("    nCorrectors     2;\n")
    lines.append("    pRefCell        0;\n    pRefValue       0;\n}\n")
    if algorithm == "SIMPLE":
        lines.append("relaxationFactors\n{\n    equations\n    {\n"
                     "        U               0.7;\n        \".*\"            0.7;\n    }\n"
                     "    fields\n    {\n        p               0.3;\n    }\n}\n")
    return "\n".join(lines)


def _control_dict(solver: str, spec: dict, edition: str) -> str:
    key = "solver" if edition == "foundation" else "application"
    end_time = "500" if spec["regime"] == "steady" else "1"
    delta_t = "1" if spec["regime"] == "steady" else "0.005"
    lines = [foam_header("controlDict", edition=edition),
             f"{key}          {solver};\n",
             "startFrom       startTime;\n\nstartTime       0;\n\n"
             "stopAt          endTime;\n\n"
             f"endTime         {end_time};\n\n"
             f"deltaT          {delta_t};\n\n"
             "writeControl    timeStep;\n\n"
             "writeInterval   100;\n\n"
             "purgeWrite      0;\n\nwriteFormat     ascii;\n\n"
             "writePrecision  6;\n\nwriteCompression off;\n\n"
             "timeFormat      general;\n\ntimePrecision   6;\n\n"
             "runTimeModifiable true;\n\n"
             + ('functions\n{\n    #include "functions"\n}\n' if edition == "esi"
                else "functions\n{\n    #includeFunc functions\n}\n")]
    return "\n".join(lines)


def _functions(patches: list[MeshPatch], fields: list[str], edition: str = "esi") -> str:
    sampled = [f for f in ("U", "p", "T") if f in fields] or [fields[0]]
    center = "(0.05 0.1 0.1)"
    directive = '#include "functions"' if edition == "esi" else "#includeFunc functions"
    return (f"// Included by controlDict via {directive}\n"
            "probes\n{\n    type            probes;\n"
            "    libs            (sampling);\n"
            f"    fields          ({' '.join(sampled)});\n"
            "    probeLocations\n    (\n"
            f"        {center}\n    );\n"
            "    writeControl    timeStep;\n"
            "    writeInterval   10;\n}\n")


def _physical_models(spec: dict, edition: str, release: str) -> dict[str, str]:
    files: dict[str, str] = {}
    if edition == "esi":
        files["constant/transportProperties"] = (
            foam_header("transportProperties", edition=edition, release=release)
            + "transportModel  Newtonian;\n\nnu              [0 2 -1 0 0 0 0] 1e-05;\n")
        if spec.get("turbulence") == "RAS":
            files["constant/turbulenceProperties"] = (
                foam_header("turbulenceProperties", edition=edition, release=release)
                + "simulationType  RAS;\n\nRAS\n{\n"
                "    RASModel        kEpsilon;\n    turbulence      on;\n"
                "    printCoeffs     off;\n}\n")
        if spec.get("thermophysical"):
            files["constant/thermophysicalModels"] = (
                foam_header("thermophysicalModels", edition=edition, release=release)
                + "type            hePsiThermo;\n"
                "mixture         pureMixture;\ntransport       const;\n"
                "thermodynamics  hConst;\nenergy          sensibleEnthalpy;\n"
                "equationOfState perfectGas;\nspecies         specie;\n\n"
                "mixture\n{\n    specie\n    {\n        molWeight       28.97;\n    }\n"
                "    thermodynamics\n    {\n        Cp              1004;\n        Hf              0;\n    }\n"
                "    transport\n    {\n        mu              1.8e-05;\n        Pr              0.7;\n    }\n}\n")
        if spec.get("gravity"):
            files["constant/g"] = (
                foam_header("g", "uniformDimensionedVectorField", edition=edition, release=release)
                + "dimensions      [0 1 -2 0 0 0 0];\n"
                "value           (0 0 -9.81);\n")
    else:
        files["constant/physicalProperties"] = (
            foam_header("physicalProperties", edition=edition, release=release)
            + "viscosityModel  constant;\n\nnu              [0 2 -1 0 0 0 0] 1e-05;\n")
        files["constant/momentumTransport"] = (
            foam_header("momentumTransport", edition=edition, release=release)
            + "simulationType  " + ("RAS" if spec.get("turbulence") == "RAS" else "laminar") + ";\n\n"
            + ("RAS\n{\n    model           kEpsilon;\n    turbulence      on;\n}\n"
               if spec.get("turbulence") == "RAS" else ""))
    return files


def _allrun(solver: str, ranks: int, edition: str) -> str:
    launch = "foamRun -solver " + solver if edition == "foundation" else solver
    if ranks > 1:
        return ("#!/bin/bash\nset -e\n"
                "cd \"$(dirname \"$0\")\"\n"
                "blockMesh\n"
                f"decomposePar -force -case . || exit 1\n"
                f"mpirun -np {ranks} {launch} -parallel -case . || exit 1\n"
                "reconstructPar -case . || exit 1\n")
    return ("#!/bin/bash\nset -e\n"
            "cd \"$(dirname \"$0\")\"\n"
            "blockMesh || exit 1\n"
            f"{launch} -case . || exit 1\n")


def build_starter_case(solver: str, *, edition: str = "esi", release: str = "v2312",
                       patches: list[MeshPatch] | None = None,
                       geometry: dict[str, str] | None = None,
                       ranks: int = 1, inlet_velocity: str = "(1 0 0)") -> dict[str, str]:
    """Generate a complete, self-consistent starter case for one solver and patch set."""
    spec = solver_spec(solver, edition=edition, release=release)
    if spec is None:
        raise ValueError(f"no starter contract for {edition} {release} solver {solver!r}")
    patches = list(patches) if patches is not None else default_patches()
    if not patches:
        raise ValueError("starter case requires at least one mesh patch")
    geometry = geometry or DEFAULT_GEOMETRY
    files = {"system/blockMeshDict": _geometry_blockmesh(patches, geometry)}
    fields = list(spec["fields"])
    if spec.get("turbulence") == "RAS":
        fields.extend(item for item in ("k", "epsilon") if item not in fields)
    for field in fields:
        files[f"0/{field}"] = build_field_text(field, patches, spec,
                                               inlet_velocity=inlet_velocity,
                                               edition=edition, release=release)
    files.update(_physical_models(spec, edition, release))
    files["system/fvSchemes"] = _fv_schemes(spec)
    files["system/fvSolution"] = _fv_solution(spec)
    files["system/controlDict"] = _control_dict(solver, spec, edition)
    files["system/functions"] = _functions(patches, spec["fields"], edition=edition)
    files["Allrun"] = _allrun(solver, ranks, edition)
    return files


def starter_provenance(edition: str = "esi", release: str = "v2312") -> list[dict[str, str]]:
    """Official URLs grounding the starter-case structure for this edition/release."""
    facts = load_version_facts()
    if edition == "esi" and release == "v2312":
        ids = ["doc-2312-simplefoam", "doc-2312-controldict", "doc-2312-fvschemes",
               "doc-2312-fvsolution", "doc-2312-turbulence", "doc-2312-probes",
               "esi-v2312-pitzdaily-ctrl", "esi-v2312-pitzdaily-fvsch",
               "esi-v2312-pitzdaily-fvsol", "esi-v2312-pitzdaily-U",
               "esi-v2312-pitzdaily-p", "esi-v2312-tjunction-ctrl"]
        return provenance_for(ids, facts)
    if edition == "foundation":
        return provenance_for([f"f{release}-controldict", f"f{release}-case",
                               f"f{release}-turbulence", f"f{release}-rheology",
                               f"f{release}-running"], facts)
    return [{"url": release_docs_url(edition, release), "locator": "Release documentation",
             "accessed_utc": facts["accessed_utc"], "source_id": edition + "-" + release}]
