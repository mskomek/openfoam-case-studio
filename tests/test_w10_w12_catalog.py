"""W10-W12 evidence-gated catalog, rendering and HC3/HC4/HO5/HO6 contracts."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from openfoam_case_studio.core.cluster_paths import path_warnings
from openfoam_case_studio.core.lint import dimension_exponents, lint_text
from openfoam_case_studio.core.openfoam_core import FIELD_DIMS
from openfoam_case_studio.core.registry import load_registry
from openfoam_case_studio.core.render import MissingEvidenceError, ValidationError, render_cli_command
from openfoam_case_studio.core.render.catalog import (
    render_boundary_condition,
    render_decompose_par_dict,
    render_function_include,
    render_function_object,
)
from openfoam_case_studio.core.studio.run_prep import (
    build_allrun,
    build_slurm_draft,
    prepare_to_run,
    validate_module,
)
from openfoam_case_studio.core.studio.starter_cases import build_starter_case

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = load_registry(ROOT / "src/openfoam_case_studio/data/packs")
TEMPLATE = ROOT / "src/openfoam_case_studio/templates/openfoam_v2312_slurm.tpl"


def test_w10_boundary_condition_entries_and_render():
    for name in ("fixedValue", "zeroGradient", "noSlip", "slip", "inletOutlet",
                 "pressureInletOutletVelocity", "totalPressure", "fixedFluxPressure",
                 "kqRWallFunction", "epsilonWallFunction", "nutkWallFunction",
                 "symmetryPlane", "empty"):
        entry = REGISTRY.require(f"esi.v2312.boundaryCondition.{name}",
                                 edition="esi", release="v2312")
        assert entry["sources"] and all(s["url"].startswith("https://doc.openfoam.com/2312/")
                                        for s in entry["sources"])
    pressure_inlet = REGISTRY.require(
        "esi.v2312.boundaryCondition.pressureInletOutletVelocity",
        edition="esi", release="v2312")
    assert pressure_inlet["sources"][0]["url"].endswith(
        "/boundary-conditions/rtm/derived/inletOutlet/pressureInletOutletVelocity/")
    result = render_boundary_condition("esi", "v2312", "noSlip", REGISTRY, patch="walls")
    assert "walls\n    {\n" in result.text and "type              noSlip;" in result.text
    assert any(item["url"].startswith("https://doc.openfoam.com/2312/")
               for item in result.provenance)
    fixed = render_boundary_condition("esi", "v2312", "fixedValue", REGISTRY,
                                      patch="inlet", values={"value": "uniform (1 0 0)"})
    assert "value             uniform (1 0 0);" in fixed.text
    with pytest.raises(ValidationError):
        render_boundary_condition("esi", "v2312", "fixedValue", REGISTRY,
                                  values={"value": "uniform (1 0 0); rm -rf /"})
    with pytest.raises(MissingEvidenceError):
        render_boundary_condition("esi", "v2312", "noSlip", REGISTRY,
                                  values={"unsupportedKey": "yes"})
    foundation = render_boundary_condition("foundation", "12", "prghTotalPressure", REGISTRY,
                                           patch="atmosphere", values={"p0": "uniform 0"})
    assert "type              prghTotalPressure;" in foundation.text
    assert all(item["edition"] == "foundation" and item["release"] == "12"
               for item in foundation.provenance)


def test_w11_function_objects_postprocess_and_edition_separation():
    for name in ("forces", "forceCoeffs", "fieldAverage", "wallShearStress", "yPlus"):
        entry = REGISTRY.require(f"esi.v2312.functionObject.{name}",
                                 edition="esi", release="v2312")
        assert entry["sources"] and entry["verification_status"] == "documented"
    fo = render_function_object("esi", "v2312", "forces", REGISTRY,
                                name="forces1", values={"patches": "(walls)"})
    assert "forces1\n    {\n" in fo.text
    assert 'libs              ("libforces.so");' in fo.text
    assert "patches           (walls);" in fo.text
    with pytest.raises(ValidationError):
        render_function_object("esi", "v2312", "forces", REGISTRY,
                               values={"patches": "/absolute/path"})
    cmd = render_cli_command("esi", "v2312", "postProcess", REGISTRY,
                             options={"-func": "CourantNo"})
    assert cmd.text == "postProcess -func CourantNo"
    cmd2 = render_cli_command("foundation", "12", "foamPostProcess", REGISTRY,
                              options={"-list": None})
    assert cmd2.text == "foamPostProcess -list"
    assert render_function_include("esi") == '#include "functions"\n'
    assert render_function_include("foundation") == "#includeFunc "


def test_w12_parallel_dynamic_mesh_fvoptions_and_cli():
    for ranks, method in ((4, "scotch"), (8, "hierarchical")):
        text = render_decompose_par_dict("esi", "v2312", ranks=ranks,
                                         method=method, registry=REGISTRY).text
        assert f"numberOfSubdomains  {ranks};" in text
        assert re.search(rf"method\s+{method};", text)
        if method == "hierarchical":
            assert f"n   ({ranks} 1 1);" in text
    foundation = render_decompose_par_dict("foundation", "12", ranks=2,
                                           registry=REGISTRY).text
    assert "numberOfSubdomains  2;" in foundation and re.search(r"method\s+scotch;", foundation)
    with pytest.raises(ValidationError):
        render_decompose_par_dict("esi", "v2312", ranks=4, method="unknownDecomp",
                                  registry=REGISTRY)
    redistribute = render_cli_command("esi", "v2312", "redistributePar", REGISTRY,
                                      options={"-decompose": None, "-parallel": None})
    assert redistribute.text == "redistributePar -decompose -parallel"
    assert REGISTRY.require("esi.v2312.dictionary.dynamicMeshDict",
                            edition="esi", release="v2312")["sources"]
    assert REGISTRY.require("esi.v2312.dictionary.fvOptions",
                            edition="esi", release="v2312")["sources"]
    assert REGISTRY.require("foundation.12.dictionary.fvModels",
                            edition="foundation", release="12")["sources"]


@pytest.mark.parametrize("field,dims", sorted(FIELD_DIMS.items()))
def test_ho4_dimension_checks_every_field_correct_and_wrong(field, dims):
    correct = lint_text(f"dimensions {dims};\n", f"0/{field}")
    assert not any("dimensions differ" in item.message for item in correct.diagnostics)
    exponents = dimension_exponents(dims)
    assert exponents is not None
    wrong = list(exponents)
    wrong[0] += 1
    wrong_text = "[" + " ".join(str(item) for item in wrong) + "]"
    bad = lint_text(f"dimensions {wrong_text};\n", f"0/{field}")
    assert any("dimensions differ" in item.message for item in bad.diagnostics)


def test_hc3_path_warnings_and_hc4_hc5_hc6_draft_contract(tmp_path):
    assert path_warnings('#include "C:/case/system/functions"\n')
    assert path_warnings('#include "my functions"\n')
    assert path_warnings('libs ("C:\\openfoam\\libforces.so");\n')
    assert not path_warnings('#include "functions"\n// C:\\tmp\\note\n')
    assert validate_module("") == ""
    with pytest.raises(ValueError):
        validate_module("bad;rm -rf")
    allrun = build_allrun("esi", "v2312", "simpleFoam", 4)
    assert allrun.startswith("#!/bin/bash\nset -e\n")
    assert not re.search(r"(?m)^module load\s*$", allrun)
    assert "<SITE_APPROVED_OPENFOAM_MODULE>" in allrun
    assert allrun.index("decomposePar") < allrun.index("mpirun -np 4 simpleFoam -parallel") < allrun.index("reconstructPar")
    assert "exec bash ./Allrun" in TEMPLATE.read_text(encoding="utf-8")
    assert "<SITE_ACCOUNT>" in build_slurm_draft(2, 8, 90)
    assert "{{" not in build_slurm_draft(2, 8, 90)
    files = build_starter_case("simpleFoam")
    case = tmp_path / "case"
    for rel, text in files.items():
        target = case / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    draft = prepare_to_run(case, target="hpc", cores=4, nodes=2, time_minutes=90,
                           solver="simpleFoam")
    assert set(draft.files) == {"Allrun", "system/decomposeParDict", "slurm-draft.sh"}
    assert draft.files["Allrun"] == build_allrun("esi", "v2312", "simpleFoam", 4)
    assert "numberOfSubdomains  4;" in draft.files["system/decomposeParDict"]
    assert all(check.ok for check in draft.checks), [c.message for c in draft.checks if not c.ok]
    (case / "system" / "controlDict").write_text(
        '#include "C:/local/functions"\napplication simpleFoam;\n', encoding="utf-8")
    flagged = prepare_to_run(case, target="local", cores=1, nodes=1, time_minutes=60,
                             solver="simpleFoam")
    assert flagged.warnings and any("Windows" in item for item in flagged.warnings)
