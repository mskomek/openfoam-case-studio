from __future__ import annotations

import json

from openfoam_case_studio.core.lint import lint_case, lint_text, main
from openfoam_case_studio.core.lint_checks import (
    check_allrun_ranks, check_control_dict, check_decompose,
    check_patch_consistency, cross_file_diagnostics,
)
from openfoam_case_studio.core.ontology import source_url
from openfoam_case_studio.core.studio.starter_cases import build_starter_case


def _case(tmp_path, files: dict[str, str], name: str = "case"):
    root = tmp_path / name
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return root


def _starter_files(solver="simpleFoam", edition="esi", release="v2312"):
    return dict(build_starter_case(solver, edition=edition, release=release))


def test_w15_starter_cases_have_no_cross_file_findings(tmp_path):
    for solver, edition, release in (("simpleFoam", "esi", "v2312"),
                                     ("incompressibleFluid", "foundation", "12")):
        files = _starter_files(solver, edition, release)
        root = _case(tmp_path, files, f"starter-{edition}-{release}")
        run = lint_case(root, release=release)
        assert not run.diagnostics, [item.to_dict() for item in run.diagnostics]
        assert not cross_file_diagnostics(files, edition=edition, release=release)


def test_w15_patch_consistency_uses_mesh_boundary_and_allows_groups():
    boundary = ("(\n    inlet\n    {\n        type patch;\n        inGroups 1(inlets);\n"
                "        nFaces 3;\n        startFace 0;\n    }\n"
                "    walls\n    {\n        type wall;\n        nFaces 6;\n        startFace 3;\n    }\n)\n")
    field = ("dimensions [0 1 -1 0 0 0 0];\nboundaryField\n{\n"
             "    inlets { type fixedValue; value uniform (1 0 0); }\n"
             "    walls { type noSlip; }\n"
             "    ghost { type zeroGradient; }\n}\n")
    diags = check_patch_consistency({"constant/polyMesh/boundary": boundary,
                                     "0/U": field}, "esi", "v2312")
    assert len(diags) == 1
    assert "ghost" in diags[0].message and diags[0].rule_id == "OF-BC-001"
    assert diags[0].source_url == source_url("w13-esi-case")
    fixed = field.replace("    ghost { type zeroGradient; }\n", "")
    assert not check_patch_consistency({"constant/polyMesh/boundary": boundary,
                                        "0/U": fixed}, "esi", "v2312")
    no_groups = boundary.replace("        inGroups 1(inlets);\n", "")
    missing = check_patch_consistency({"constant/polyMesh/boundary": no_groups,
                                       "0/U": fixed}, "esi", "v2312")
    assert len(missing) == 2
    assert any("patch 'inlet'" in item.message and item.rule_id == "OF-CROSS-001"
               for item in missing)
    assert any("patch 'inlets'" in item.message and item.rule_id == "OF-BC-001"
               for item in missing)


def test_w15_patch_consistency_falls_back_to_blockmeshdict():
    files = _starter_files()
    files["0/U"] = files["0/U"].replace("    outlet\n", "    missingPatch\n")
    diags = check_patch_consistency(files, "esi", "v2312")
    assert any("missingPatch" in item.message for item in diags)
    assert any("patch 'outlet'" in item.message for item in diags)
    assert _case_diagnostics_have_provenance(files, "v2312")


def _case_diagnostics_have_provenance(files: dict[str, str], release: str):
    edition = "esi" if release.startswith("v") else "foundation"
    diags = cross_file_diagnostics(files, edition=edition, release=release)
    for item in diags:
        assert item.file and item.line >= 1
        assert item.severity in {"error", "warning", "info"}
        assert item.source_url.startswith("https://")
    return diags


def test_w15_control_dict_choices_and_numeric_values():
    valid = ("application simpleFoam;\nstartFrom startTime;\nstopAt endTime;\n"
             "endTime 100;\ndeltaT 1;\nwriteControl timeStep;\nwriteInterval 10;\n")
    assert not check_control_dict(valid, "system/controlDict", "esi", "v2312")
    bad = ("application simpleFoam;\nstartFrom bogus;\nstopAt never;\n"
           "endTime -5;\ndeltaT 0;\nwriteControl bogus;\nwriteInterval -1;\n")
    diags = check_control_dict(bad, "system/controlDict", "esi", "v2312")
    assert len(diags) == 6
    assert all(item.source_url == source_url("w13-esi-controldict") for item in diags)
    foundation = ("solver incompressibleFluid;\nstartFrom latestTime;\nstopAt nextWrite;\n"
                  "endTime 1;\ndeltaT 0.005;\nwriteControl adjustableRunTime;\n"
                  "writeInterval 0.1;\n")
    assert not check_control_dict(foundation, "system/controlDict", "foundation", "12")


def test_w15_fvschemes_fvsolution_and_ddt_regime_checks(tmp_path):
    files = _starter_files()
    files["system/fvSchemes"] = files["system/fvSchemes"].replace("default         steadyState;",
                                                                   "default         bogusScheme;")
    files["system/fvSolution"] = files["system/fvSolution"].replace("solver          GAMG;",
                                                                     "solver          inventedSolver;")
    root = _case(tmp_path, files)
    diags = lint_case(root, release="v2312").diagnostics
    assert any("ddtSchemes default" in item.message for item in diags)
    assert any("inventedSolver" in item.message and item.severity == "info" for item in diags)
    assert all(item.source_url.startswith("https://") for item in diags)
    files2 = _starter_files()
    files2["system/fvSolution"] = files2["system/fvSolution"].replace("SIMPLE\n{", "BOGUS\n{")
    root2 = _case(tmp_path, files2, "case2")
    diags2 = lint_case(root2, release="v2312").diagnostics
    assert any("SIMPLE, PIMPLE or PISO" in item.message for item in diags2)


def test_w15_decompose_dict_methods_coefficients_and_allrun_ranks():
    ranks_text = "numberOfSubdomains  4;\nmethod simple;\ncoeffs { n (2 1 1); }\n"
    diags = check_decompose(ranks_text, "system/decomposeParDict", "esi", "v2312")
    assert len(diags) == 1 and "multiplies to 2" in diags[0].message
    assert diags[0].source_url == source_url("w13-esi-parallel")
    bad_method = "numberOfSubdomains  4;\nmethod inventedMethod;\n"
    assert any("inventedMethod" in item.message
               for item in check_decompose(bad_method, "system/decomposeParDict", "esi", "v2312"))
    assert check_decompose("numberOfSubdomains  4;\nmethod scotch;\n",
                           "system/decomposeParDict", "foundation", "12") == []
    allrun = "decomposePar\nmpirun -np 8 simpleFoam -parallel\nreconstructPar\n"
    mismatch = check_allrun_ranks(allrun, "numberOfSubdomains  4;\nmethod simple;\n", "esi")
    assert len(mismatch) == 1 and "8 MPI ranks" in mismatch[0].message
    assert not check_allrun_ranks(allrun.replace("-np 8", "-np 4"),
                                  "numberOfSubdomains  4;\nmethod simple;\n", "esi")


def test_w15_edition_file_mixing_and_cli_json_provenance(tmp_path, capsys):
    files = _starter_files()
    files["constant/physicalProperties"] = "transportModel Newtonian;\n"
    diags = _case_diagnostics_have_provenance(files, "v2312")
    assert any("Foundation" in item.message and "physicalProperties" in item.message for item in diags)
    root = _case(tmp_path, files)
    assert main([str(root), "--release", "v2312", "--format", "json"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["diagnostics"]
    assert all(item["file"] and item["line"] >= 1 and item["severity"]
               and item["source_url"].startswith("https://") for item in output["diagnostics"])
    assert lint_text("numberOfSubdomains 0;\nmethod simple;\n",
                     "system/decomposeParDict", release="v2312").diagnostics
