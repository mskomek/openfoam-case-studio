"""Focused regression tests for CLI __main__, laminar lint, workflow foamRun, and ESI solver_spec."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from openfoam_case_studio.core.lint import lint_case
from openfoam_case_studio.core.studio.solver_effects import SOLVER_BINARIES
from openfoam_case_studio.core.studio.starter_cases import build_starter_case
from openfoam_case_studio.core.studio.workflow import (
    SOLVER_TOOLS,
    VERIFY_ONLY_TOOLS,
    Node,
    WorkflowDAG,
    solver_before_mesh,
)
from openfoam_case_studio.core.version_facts import ESI_ORDER, solver_spec

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def test_cli_module_executes_as_main_on_example_cases():
    foundation_case = EXAMPLES / "foundation_12_cavity_incompressibleFluid"
    proc = subprocess.run(
        [sys.executable, "-m", "openfoam_case_studio.cli", str(foundation_case),
         "--release", "12", "--format", "json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["summary"] == {"error": 0, "warning": 0, "info": 0}
    assert payload["diagnostics"] == []

    esi_case = EXAMPLES / "esi_v2312_pipe_simpleFoam"
    proc_esi = subprocess.run(
        [sys.executable, "-m", "openfoam_case_studio.cli", str(esi_case),
         "--release", "v2312", "--format", "json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_esi.returncode == 0, proc_esi.stderr
    payload_esi = json.loads(proc_esi.stdout)
    assert payload_esi["summary"] == {"error": 0, "warning": 0, "info": 0}
    assert payload_esi["diagnostics"] == []


def test_laminar_foundation_incompressible_fluid_has_zero_diagnostics():
    foundation_case = EXAMPLES / "foundation_12_cavity_incompressibleFluid"
    run = lint_case(foundation_case, release="12")
    assert run.summary == {"error": 0, "warning": 0, "info": 0}
    assert run.diagnostics == []


def test_laminar_esi_simplefoam_skips_ras_fields_but_ras_requires_them(tmp_path):
    files = dict(build_starter_case("simpleFoam", edition="esi", release="v2312"))
    files.pop("0/k", None)
    files.pop("0/epsilon", None)
    files["constant/turbulenceProperties"] = (
        "FoamFile\n{\n    version 2.0;\n    format ascii;\n"
        "    class dictionary;\n    object turbulenceProperties;\n}\n"
        "simulationType  laminar;\n"
    )
    laminar_root = tmp_path / "laminar_esi"
    for rel, text in files.items():
        target = laminar_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    laminar_run = lint_case(laminar_root, release="v2312")
    assert not any(
        d.rule_id == "OF-CROSS-001" and ("0/k" in d.message or "0/epsilon" in d.message)
        for d in laminar_run.diagnostics
    )

    files["constant/turbulenceProperties"] = (
        "FoamFile\n{\n    version 2.0;\n    format ascii;\n"
        "    class dictionary;\n    object turbulenceProperties;\n}\n"
        "simulationType  RAS;\nRAS\n{\n    RASModel kEpsilon;\n}\n"
    )
    ras_root = tmp_path / "ras_esi"
    for rel, text in files.items():
        target = ras_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    ras_run = lint_case(ras_root, release="v2312")
    messages = [d.message for d in ras_run.diagnostics if d.rule_id == "OF-CROSS-001"]
    assert any("0/k" in m for m in messages)
    assert any("0/epsilon" in m for m in messages)


def test_workflow_foamrun_solver_before_mesh_and_tool_sets():
    for solver_name in ("foamRun", "buoyantPimpleFoam", "laplacianFoam", "scalarTransportFoam"):
        assert solver_name in SOLVER_BINARIES
        assert solver_name in SOLVER_TOOLS
    for util_name in ("setFields", "topoSet", "createPatch", "renumberMesh", "surfaceFeatureExtract"):
        assert util_name in VERIFY_ONLY_TOOLS

    bad_dag = WorkflowDAG(nodes=[Node("n1", "foamRun"), Node("n2", "blockMesh")])
    assert solver_before_mesh(bad_dag) is True

    only_solver = WorkflowDAG(nodes=[Node("n1", "foamRun")])
    assert solver_before_mesh(only_solver) is True

    good_dag = WorkflowDAG(nodes=[Node("n1", "blockMesh"), Node("n2", "foamRun")])
    assert solver_before_mesh(good_dag) is False


def test_esi_v2406_to_v2506_solver_spec_supported():
    for release in ESI_ORDER:
        spec = solver_spec("simpleFoam", edition="esi", release=release)
        assert spec is not None
        assert spec["fields"] == ["U", "p"]
