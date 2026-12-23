"""W07: ESI v2312 solver, physics and numerics inventory with exact-version provenance."""

from __future__ import annotations

from pathlib import Path

import pytest

from openfoam_case_studio.core.registry import load_registry
from openfoam_case_studio.core.studio.starter_cases import (
    build_field_text, build_starter_case, default_patches, parse_mesh_patches,
    starter_provenance, sync_field_patches, top_list_body,
)
from openfoam_case_studio.core.version_facts import (
    load_version_facts, provenance_for, solver_spec,
)

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "src/openfoam_case_studio/data/packs"
SOLVERS = (
    "icoFoam", "simpleFoam", "pimpleFoam", "interFoam", "rhoSimpleFoam",
    "rhoPimpleFoam", "buoyantSimpleFoam", "buoyantPimpleFoam",
    "chtMultiRegionFoam", "potentialFoam", "laplacianFoam", "scalarTransportFoam",
)


def test_w07_registry_has_all_twelve_documented_solvers_with_official_sources():
    registry = load_registry(PACKS)
    facts = load_version_facts()
    assert set(facts["esi_v2312_solvers"]) == set(SOLVERS)
    for name in SOLVERS:
        item = registry.require(f"esi.v2312.solver.{name}", edition="esi", release="v2312")
        assert item["verification_status"] == "documented"
        assert item["field_evidence"]
        assert all("doc.openfoam.com/2312/" in src["url"]
                   or "gitlab.com/openfoam/core/openfoam/-/raw/OpenFOAM-v2312/" in src["url"]
                   for src in item["sources"])
        assert registry.get(f"esi.v2312.solver.{name}", edition="foundation", release="12") is None
    assert registry.require("esi.v2312.keyword.fvSolution.PISO", edition="esi",
                            release="v2312")["parameters"]
    assert registry.require("esi.v2312.functionObject.probes", edition="esi",
                            release="v2312")["verification_status"] == "documented"


def test_w07_version_evidence_urls_are_exact_version_and_https():
    facts = load_version_facts()
    for sid, source in facts["sources"].items():
        assert source["url"].startswith("https://")
        expected_access = "2026-12-24" if sid.startswith("r7-") else "2026-12-23"
        assert source["locator"] and source["summary"]
        assert source["accessed_utc"] == expected_access
        if sid == "doc-root":
            assert source["url"] == "https://doc.openfoam.com/"
            continue
        assert (source["edition"] == "esi" and
                ("/2312/" in source["url"] or "OpenFOAM-v2312" in source["url"]
                 or "openfoam.com/news" in source["url"])) or \
               (source["edition"] == "foundation" and
                ("doc.cfd.direct/openfoam/user-guide-v" in source["url"]
                 or "openfoam.org/release/" in source["url"]
                 or "OpenFOAM-" in source["url"])), sid
    probes = provenance_for(["doc-2312-probes"], facts)
    assert probes[0]["url"].endswith("/2312/tools/post-processing/function-objects/sampling/probes/")


@pytest.mark.parametrize("solver", SOLVERS)
def test_w07_starter_case_per_solver_is_complete_and_self_consistent(solver, tmp_path):
    spec = solver_spec(solver, edition="esi", release="v2312")
    assert spec is not None
    files = build_starter_case(solver)
    assert "system/blockMeshDict" in files and "Allrun" in files
    assert "system/fvSolution" in files and "system/functions" in files
    if spec["turbulence"] == "RAS":
        assert "constant/turbulenceProperties" in files
        assert "0/k" in files and ("0/epsilon" in files or "0/omega" in files)
    patches = parse_mesh_patches(files["system/blockMeshDict"])
    assert {patch.name for patch in patches} == {"inlet", "outlet", "walls"}
    assert top_list_body(files["system/blockMeshDict"], "boundary").count("type") == 3
    assert '#include "functions"' in files["system/controlDict"]
    assert "probeLocations" in files["system/functions"] and "fields" in files["system/functions"]
    for field in spec["fields"]:
        rel = f"0/{field}"
        assert rel in files
        for patch in patches:
            assert f"    {patch.name}\n    {{" in files[rel]
    case = tmp_path / solver
    for rel, text in files.items():
        target = case / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    from openfoam_case_studio.core.studio.readiness import case_is_ready
    from openfoam_case_studio.core.lint import lint_case
    assert case_is_ready(case, edition="esi", release="v2312")
    assert not lint_case(case).diagnostics
    assert starter_provenance("esi", "v2312")


def test_w07_mesh_patches_drive_boundary_conditions_for_every_field():
    spec = solver_spec("simpleFoam", edition="esi", release="v2312")
    custom = [patch for patch in default_patches()]
    custom[0] = custom[0].__class__("inflow", "patch", "inlet", "(0 4 7 3)")
    custom[1] = custom[1].__class__("outflow", "patch", "outlet", "(1 2 6 5)")
    custom[2] = custom[2].__class__("shell", "wall", "wall", "(0 1 5 4) (3 7 6 2)")
    files = build_starter_case("simpleFoam", patches=custom)
    for field in ("U", "p", "k", "epsilon"):
        text = files[f"0/{field}"]
        for patch in custom:
            assert f"    {patch.name}\n    {{" in text
        assert "inlet" not in text and "outlet" not in text and "walls" not in text
    original = build_field_text("U", default_patches(), spec)
    synced = sync_field_patches(original, custom, "U", spec)
    assert "inflow" in synced and "outflow" in synced and "shell" in synced
    assert "dimensions      [0 1 -1 0 0 0 0];" in synced
