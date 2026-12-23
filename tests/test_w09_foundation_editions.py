"""W09: OpenFOAM Foundation 11/12/13 packs and ESI/Foundation mismatch detection."""

from __future__ import annotations

from pathlib import Path

import pytest

from openfoam_case_studio.core.lint import lint_case, lint_text
from openfoam_case_studio.core.registry import EditionMismatchError, load_registry
from openfoam_case_studio.core.studio.readiness import case_is_ready, case_readiness
from openfoam_case_studio.core.studio.starter_cases import build_starter_case, starter_provenance
from openfoam_case_studio.core.version_facts import (
    FOUNDATION_ORDER, distribution_conflicts, load_version_facts,
    version_boundary_findings,
)

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "src/openfoam_case_studio/data/packs"


def test_w09_foundation_11_12_13_packs_are_documented_and_distinct():
    registry = load_registry(PACKS)
    facts = load_version_facts()
    assert set(facts["foundation_releases"]) == set(FOUNDATION_ORDER)
    for release in FOUNDATION_ORDER:
        pack = registry.require(f"foundation.{release}.solver.foamRun",
                                edition="foundation", release=release)
        assert pack["command_line"]["options"]
        assert pack["verification_status"] == "documented"
        assert all("doc.cfd.direct/openfoam/user-guide-v" + release in s["url"]
                   for s in pack["sources"])
        transport = registry.require(f"foundation.{release}.dictionary.physicalProperties",
                                     edition="foundation", release=release)
        assert transport["sources"]
        assert registry.get(f"foundation.{release}.solver.foamRun",
                            edition="esi", release="v2312") is None
        with pytest.raises(EditionMismatchError):
            registry.require(f"foundation.{release}.solver.foamRun",
                             edition="esi", release="v2312")


@pytest.mark.parametrize("release", FOUNDATION_ORDER)
def test_w09_foundation_starter_cases_are_ready_and_lint_clean(release, tmp_path):
    files = build_starter_case("incompressibleFluid", edition="foundation", release=release)
    assert "solver          incompressibleFluid;" in files["system/controlDict"]
    assert "application" not in files["system/controlDict"]
    assert "constant/physicalProperties" in files and "constant/momentumTransport" in files
    assert "constant/transportProperties" not in files
    assert "constant/turbulenceProperties" not in files
    assert "foamRun -solver incompressibleFluid" in files["Allrun"]
    assert "version     2.0;" not in files["system/controlDict"]
    assert starter_provenance("foundation", release)
    case = tmp_path / ("foundation-" + release)
    for rel, text in files.items():
        target = case / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    assert case_is_ready(case, edition="foundation", release=release)
    assert not lint_case(case, release=release).diagnostics


def test_w09_distribution_mismatch_rules_detect_cross_family_syntax():
    esi_control = "application simpleFoam;\nstartFrom startTime;\n"
    assert distribution_conflicts("foundation", esi_control, "system/controlDict")
    assert not distribution_conflicts("esi", esi_control, "system/controlDict")
    foundation_control = "solver incompressibleFluid;\nstartFrom latestTime;\n"
    assert distribution_conflicts("esi", foundation_control, "system/controlDict")
    assert not distribution_conflicts("foundation", foundation_control, "system/controlDict")
    assert distribution_conflicts("foundation", "transportModel Newtonian;\n",
                                  "constant/transportProperties")
    assert distribution_conflicts("esi", "simulationType RAS;\n",
                                  "constant/momentumTransport")
    assert distribution_conflicts("esi", "fvModels { }\n", "constant/fvOptions")
    diags = lint_text("application simpleFoam;\n", "system/controlDict",
                      release="12").diagnostics
    assert any("Foundation uses 'solver'" in item.message for item in diags)


def test_w09_foundation_13_replaces_toposet_and_11_adds_foamrun():
    assert version_boundary_findings("foundation", "13", "topoSet\n")
    assert not version_boundary_findings("foundation", "12", "topoSet\n")
    assert not version_boundary_findings("foundation", "11", "foamRun\n")
    assert distribution_conflicts("esi", "foamRun -solver incompressibleFluid;\n",
                                  "system/controlDict")


def test_w09_foundation_readiness_reports_missing_module_contract(tmp_path):
    (tmp_path / "system").mkdir()
    (tmp_path / "system" / "controlDict").write_text(
        "application simpleFoam;\nstartFrom startTime;\nstopAt endTime;\n"
        "endTime 10;\ndeltaT 1;\nwriteControl timeStep;\nwriteInterval 1;\n",
        encoding="utf-8")
    readiness = case_readiness(tmp_path, edition="foundation", release="13")
    assert any("'application'" in reason for reason in readiness["workflow.solver"].reasons)
