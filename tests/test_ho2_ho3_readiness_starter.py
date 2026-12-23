"""HO2/HO3: content-driven readiness and complete starter cases in Case Setup."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

from openfoam_case_studio.core.studio.readiness import case_is_ready, case_readiness  # noqa: E402
from openfoam_case_studio.core.studio.starter_cases import (  # noqa: E402
    build_starter_case, default_patches, parse_mesh_patches,
)
from openfoam_case_studio.gui import i18n  # noqa: E402
from openfoam_case_studio.gui.frame import OpenFoamFrame  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    app = wx.App(False)
    yield app
    app.ExitMainLoop()


def _empty_case(path: Path) -> Path:
    case = path / "empty_case"
    minimal = {
        "system/blockMeshDict": "vertices ();\nblocks ();\nboundary ();\n",
        "constant/transportProperties": "transportModel Newtonian;\nnu [0 2 -1 0 0 0 0] 1e-05;\n",
        "0/U": "dimensions [0 1 -1 0 0 0 0];\ninternalField uniform (0 0 0);\n"
               "boundaryField { inlet { type fixedValue; value uniform (1 0 0); } }\n",
        "system/fvSchemes": "ddtSchemes { default Euler; }\ndivSchemes { default none; }\n",
        "system/controlDict": "application simpleFoam;\nendTime 1000;\ndeltaT 1;\n",
        "system/functions": "probes { type probes; }\n",
    }
    for rel, text in minimal.items():
        target = case / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return case


def test_ho2_empty_seven_step_case_is_never_ready(tmp_path):
    case = _empty_case(tmp_path)
    readiness = case_readiness(case)
    assert not case_is_ready(case)
    reasons = [reason for item in readiness.values() for reason in item.reasons]
    joined = " ".join(reasons)
    assert "0/p" in joined
    assert "fvSolution" in joined
    assert "constant/turbulenceProperties" in joined
    assert "no boundary patches" in joined
    assert "ddtSchemes default" in joined
    assert "divSchemes" in joined
    assert "probeLocations" in joined
    assert "not included from controlDict" in joined
    assert "Allrun is missing" in joined


def test_ho3_starter_case_writes_every_required_file_and_patch():
    files = build_starter_case("simpleFoam", patches=default_patches())
    assert set(files) >= {
        "system/blockMeshDict", "constant/transportProperties",
        "constant/turbulenceProperties", "system/fvSchemes", "system/fvSolution",
        "system/controlDict", "system/functions", "Allrun",
        "0/U", "0/p", "0/k", "0/epsilon",
    }
    patches = parse_mesh_patches(files["system/blockMeshDict"])
    assert len(patches) == 3
    block_mesh = files["system/blockMeshDict"]
    assert "FoamFile\n{" in block_mesh
    assert "boundary\n(\n" in block_mesh and "inlet\n    {" in block_mesh
    assert "faces\n        (\n            (0 4 7 3)" in block_mesh
    for name in ("U", "p", "k", "epsilon"):
        assert all(f"    {patch.name}\n    {{" in files[f"0/{name}"] for patch in patches)


def test_ho2_ho3_gui_step_status_and_starter_case_loader(wx_app, tmp_path, monkeypatch):
    import openfoam_case_studio.gui.workflow_pane as workflow_pane
    case = _empty_case(tmp_path)
    frame = OpenFoamFrame()
    frame.Show()
    frames = []
    monkeypatch.setattr(workflow_pane.wx, "MessageBox",
                        lambda message, *_a, **_k: (frames.append(message), wx.YES)[1])
    frame.open_case(case)
    frame.show_workflow()
    pane = frame.workflow_pane
    assert i18n.text("workflow.status.empty") in pane.steps.GetStrings()[6]
    assert i18n.text("workflow.status.warning") in pane.steps.GetStrings()[0]
    assert i18n.text("workflow.status.warning") in pane.steps.GetStrings()[4]
    pane.load_starter_case(None)
    assert frames and "simpleFoam" in frames[-1]
    assert case_is_ready(case, edition="esi", release="v2312")
    assert (case / "Allrun").is_file()
    assert (case / "0" / "p").is_file()
    assert (case / "system" / "fvSolution").is_file()
    assert (case / "constant" / "turbulenceProperties").is_file()
    assert all("ready" in label for label in pane.steps.GetStrings())
    evidence = Path(__file__).resolve().parents[1] / "src/openfoam_case_studio/data/version_evidence.json"
    assert json.loads(evidence.read_text(encoding="utf-8"))["accessed_utc"] == "2026-12-23"
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_round7_empty_case_to_runnable_then_edit_existing_file(wx_app, tmp_path, monkeypatch):
    import openfoam_case_studio.gui.workflow_pane as workflow_pane

    case = _empty_case(tmp_path)
    frame = OpenFoamFrame()
    frame.Show()
    monkeypatch.setattr(workflow_pane.wx, "MessageBox", lambda *_a, **_k: wx.YES)
    frame.open_case(case)
    frame.show_workflow()
    pane = frame.workflow_pane
    pane.load_starter_case(None)
    assert case_is_ready(case, edition="esi", release="v2312")

    field = case / "0" / "U"
    field.write_text(field.read_text(encoding="utf-8").replace(
        "boundaryField\n{", "boundaryField\n{\n    // keep reviewer note"), encoding="utf-8")
    pane.steps.SetSelection(2)
    pane._select_step(None)
    assert pane.form_controls["form.velocity"].GetValue() == "(1 0 0)"
    pane.form_controls["form.velocity"].SetValue("(4 0 0)")
    pane._apply_form(None)
    pane.build_preview()
    pane.apply_changes(None)
    saved = field.read_text(encoding="utf-8")
    assert "// keep reviewer note" in saved
    assert "outlet" in saved and "walls" in saved
    assert "value uniform (4 0 0);" in saved
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()
