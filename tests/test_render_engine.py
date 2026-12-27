from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfoam_case_studio.core.registry import (
    EditionMismatchError,
    Pack,
    Registry,
    load_registry,
)
from openfoam_case_studio.core.registry_cli import main as registry_main
from openfoam_case_studio.core.render import (
    MissingEvidenceError,
    ValidationError,
    render_allrun_fragment,
    render_cli_command,
    render_dictionary,
    render_foam_file_header,
)

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = load_registry(ROOT / "src/openfoam_case_studio/data/packs")
REQUIRED = {
    "startFrom": "latestTime",
    "stopAt": "endTime",
    "deltaT": "0.0001",
    "writeInterval": "0.01",
}


def _provenance_urls(result) -> set[str]:
    assert result.provenance
    assert result.entry_ids
    return {item["url"] for item in result.provenance}


def test_golden_foundation_v12_control_dict_render_and_provenance():
    result = render_dictionary("foundation", "12", "system/controlDict", REQUIRED,
                               REGISTRY, include_header=True, object_name="controlDict")
    assert result.text == (
        "FoamFile\n"
        "{\n"
        "    version 2.0;\n"
        "    format ascii;\n"
        "    class dictionary;\n"
        "    object controlDict;\n"
        "}\n"
        "deltaT          0.0001;\n"
        "purgeWrite      0;\n"
        "startFrom       latestTime;\n"
        "stopAt          endTime;\n"
        "timeFormat      general;\n"
        "timePrecision   6;\n"
        "writeFormat     ascii;\n"
        "writeInterval   0.01;\n"
        "writePrecision  6;\n"
    )
    urls = _provenance_urls(result)
    assert "https://doc.cfd.direct/openfoam/user-guide-v12/controldict" in urls
    assert "https://doc.cfd.direct/openfoam/user-guide-v12/basic-file-format" in urls
    assert all(item["edition"] == "foundation" and item["release"] == "12"
               and item["source_id"] and item["locator"] and item["accessed_utc"]
               for item in result.provenance)


def test_header_render_rejects_undocumented_version_and_unknown_fields():
    header = render_foam_file_header("fvSchemes", edition="foundation", release="12",
                                     registry=REGISTRY)
    assert "object fvSchemes;" in header.text
    assert "version 2.0;" in header.text
    with pytest.raises(ValidationError):
        render_foam_file_header("bad/name", edition="foundation", release="12", registry=REGISTRY)
    with pytest.raises(ValidationError):
        render_foam_file_header("fvSchemes", edition="foundation", release="12",
                                registry=REGISTRY, format="encrypted")


def test_dictionary_fails_closed_on_missing_required_unknown_and_bad_values():
    with pytest.raises(MissingEvidenceError, match="required key 'writeInterval'"):
        render_dictionary("foundation", "12", "system/controlDict",
                          {k: v for k, v in REQUIRED.items() if k != "writeInterval"}, REGISTRY)
    with pytest.raises(MissingEvidenceError, match="no registry evidence"):
        render_dictionary("foundation", "12", "system/controlDict",
                          {**REQUIRED, "madeUpKey": "1"}, REGISTRY)
    with pytest.raises(ValidationError, match="documented choices"):
        render_dictionary("foundation", "12", "system/controlDict",
                          {**REQUIRED, "startFrom": "yesterday"}, REGISTRY)
    with pytest.raises(MissingEvidenceError, match="no keyword evidence"):
        render_dictionary("foundation", "12", "constant/transportProperties", {}, REGISTRY)
    # W07: v2312 controlDict now has evidenced keywords; empty values still fail closed.
    with pytest.raises(MissingEvidenceError, match="required key 'controlDict.application'"):
        render_dictionary("esi", "v2312", "system/controlDict", {}, REGISTRY)
    with pytest.raises(EditionMismatchError):
        REGISTRY.require("foundation.12.solver.foamRun", edition="esi", release="v2312")


@pytest.mark.parametrize("bad", [
    "0.001\nrm -rf /", "0.001; echo pwned", "0.001 #comment", "$internalField",
    "nan", "inf", "abc", "[0 1 -1 0 0 0 0] 1",
])
def test_dictionary_rejects_injection_and_invalid_scalars(bad):
    with pytest.raises(ValidationError):
        render_dictionary("foundation", "12", "system/controlDict",
                          {**REQUIRED, "deltaT": bad}, REGISTRY)


def test_dimension_set_and_positive_scalar_validators():
    from openfoam_case_studio.core.render.safety import validate_dimensions, validate_scalar
    assert validate_dimensions("[0 1 -1 0 0 0 0]") == "[0 1 -1 0 0 0 0]"
    for bad in ("[0 1 -1]", "[0 1 -1 0 0 0 0] 1", "[0 1 -1 0 0 0 NaN]", "0 1 -1 0 0 0 0"):
        with pytest.raises(ValidationError):
            validate_dimensions(bad)
    assert validate_scalar("0.001", positive=True) == "0.001"
    for bad in ("0", "-0.001"):
        with pytest.raises(ValidationError):
            validate_scalar(bad, positive=True)


def test_golden_cli_and_allrun_render_and_provenance():
    result = render_cli_command("foundation", "12", "foamRun", REGISTRY,
                                case_path="my_case",
                                options={"-solver": "incompressibleFluid", "-parallel": None})
    assert result.text == "foamRun -solver incompressibleFluid -parallel -case my_case"
    assert _provenance_urls(result) == {"https://doc.cfd.direct/openfoam/user-guide-v12/running-applications"}
    allrun = render_allrun_fragment("foundation", "12",
                                    [{"command": "foamRun"}, {"command": "foamRun"}],
                                    REGISTRY, case_path="my_case")
    assert allrun.text == "foamRun -case my_case\nfoamRun -case my_case\n"
    assert len(allrun.entry_ids) == 1


def test_cli_and_allrun_fail_closed_on_unverified_or_unsafe_inputs():
    synthetic_unverified = {
        "entry_id": "esi.v2312.utility.syntheticDraftTool",
        "edition": "esi",
        "release": "v2312",
        "kind": "utility",
        "target_file": "",
        "key_path": "syntheticDraftTool",
        "parameters": [],
        "verification_status": "unverified",
        "parameter_status": "unknown",
        "field_evidence": [],
        "sources": [],
    }
    synthetic_registry = Registry([Pack("esi", "v2312", (synthetic_unverified,), {}, ROOT)])
    with pytest.raises(MissingEvidenceError, match="no documented command-line evidence"):
        render_cli_command("esi", "v2312", "syntheticDraftTool", synthetic_registry)
    sfe = render_cli_command(
        "esi", "v2312", "surfaceFeatureExtract", REGISTRY,
        options={"-dict": "system/surfaceFeatureExtractDict"},
    )
    assert sfe.text == "surfaceFeatureExtract -dict system/surfaceFeatureExtractDict"
    with pytest.raises(MissingEvidenceError, match="not documented"):
        render_cli_command("foundation", "12", "foamRun", REGISTRY,
                           options={"-unknownFlag": "value"})
    with pytest.raises(ValueError, match="does not take a value"):
        render_cli_command("foundation", "12", "foamRun", REGISTRY,
                           options={"-parallel": "yes"})
    for case in ("../outside", "/abs/path", "case;rm -rf", "case\nfoamRun", "C:/win"):
        with pytest.raises(ValidationError):
            render_cli_command("foundation", "12", "foamRun", REGISTRY, case_path=case)
    with pytest.raises(MissingEvidenceError, match="at least one Allrun step"):
        render_allrun_fragment("foundation", "12", [], REGISTRY)


def test_registry_cli_render_outputs_and_failure_codes(capsys):
    assert registry_main([
        "render-dictionary", "--edition", "foundation", "--release", "12",
        "--packs", str(ROOT / "src/openfoam_case_studio/data/packs"),
        "--target", "system/controlDict",
        "--value", "startFrom=latestTime", "--value", "stopAt=endTime",
        "--value", "deltaT=0.0001", "--value", "writeInterval=0.01",
    ]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert "startFrom       latestTime;" in payload["text"]
    assert payload["provenance"]
    assert registry_main([
        "render-cli", "--edition", "esi", "--release", "v2312",
        "--command", "nonexistentDraftTool",
    ]) == 1
