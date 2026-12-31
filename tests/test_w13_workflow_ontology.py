from __future__ import annotations

from openfoam_case_studio.core.ontology import (
    classify_entry,
    edition_contract,
    load_ontology,
    order_commands,
    provenance_for,
    stage_ids,
    stage_label,
    stage_provenance,
    stages,
    stages_for_command,
    validate_sequence,
)


def test_w13_seven_ordered_stages_with_en_tr_labels_and_sources():
    data = load_ontology()
    assert stage_ids() == ["geometry", "mesh", "fields", "physics",
                           "parallel", "solve", "post"]
    assert [item["order"] for item in stages()] == list(range(1, 8))
    for stage in stages():
        assert stage["en"] and stage["tr"] and stage["en"] != stage["tr"]
        assert stage["requires"] == stage_ids()[:stage["order"] - 1]
        assert stage["sources"]
        provenance = stage_provenance(stage["stage_id"])
        assert len(provenance) == len(stage["sources"])
        for item in provenance:
            assert item["url"].startswith("https://")
            assert item["locator"] and item["accessed_utc"] == data["accessed_utc"]
            assert item["edition"] in {"esi", "foundation"}
            assert item["release"]
    assert stage_label("mesh", "tr") == "Ağ oluşturma ve kontrol"


def test_w13_source_records_match_existing_provenance_format():
    data = load_ontology()
    assert data["schema_version"] == 2
    for sid, src in data["sources"].items():
        assert {"url", "edition", "release", "locator", "summary", "accessed_utc"} <= set(src)
        assert src["url"].startswith("https://")
        if src["edition"] == "esi":
            assert sid.startswith("w13-esi-") and src["release"] == "v2312"
            assert "openfoam.com" in src["url"] or "gitlab.com/openfoam/core/openfoam/-/raw/OpenFOAM-v2312" in src["url"]
        else:
            assert sid.startswith("w13-f12-") and src["release"] == "12"
            assert "doc.cfd.direct/openfoam/user-guide-v12" in src["url"] or "OpenFOAM-12" in src["url"]
    assert len(provenance_for(["w13-esi-case", "w13-f12-case"])) == 2


def test_w13_edition_contracts_stay_separate():
    esi = edition_contract("esi")
    foundation = edition_contract("foundation")
    assert esi["solver_key"] == "application"
    assert foundation["solver_key"] == "solver"
    assert esi["transport_file"] == "constant/transportProperties"
    assert foundation["transport_file"] == "constant/physicalProperties"
    assert esi["turbulence_file"] == "constant/turbulenceProperties"
    assert foundation["turbulence_file"] == "constant/momentumTransport"
    assert esi["post_utility"] == "postProcess"
    assert foundation["post_utility"] == "foamPostProcess"
    assert esi["sources"] and foundation["sources"]


def test_w13_usage_order_engine_detects_out_of_order_commands():
    assert stages_for_command("blockMesh") == ["mesh"]
    assert stages_for_command("simpleFoam") == ["solve"]
    assert stages_for_command("reconstructPar") == ["post"]
    planned = ["reconstructPar", "simpleFoam", "decomposePar", "blockMesh", "postProcess", "unknownTool"]
    ordered = order_commands(planned)
    assert ordered[:4] == ["blockMesh", "decomposePar", "simpleFoam", "reconstructPar"]
    assert ordered[-1] == "unknownTool"
    violations = validate_sequence(planned)
    assert any("reconstructPar" in item and "blockMesh" in item for item in violations)
    assert not validate_sequence(["blockMesh", "checkMesh", "decomposePar", "simpleFoam", "postProcess"])


def test_w13_classify_entry_maps_registry_records_to_stage_and_branch():
    assert classify_entry({"kind": "utility", "key_path": "blockMesh", "target_file": ""}) == {
        "stage_id": "mesh", "branch": "CLI", "category": "utility"}
    assert classify_entry({"kind": "dictionary", "key_path": "decomposeParDict",
                           "target_file": "system/decomposeParDict"})["stage_id"] == "parallel"
    assert classify_entry({"kind": "keyword", "key_path": "nu",
                           "target_file": "constant/transportProperties"})["branch"] == "constant/"
    assert classify_entry({"kind": "boundaryCondition", "key_path": "noSlip",
                           "target_file": "*"})["branch"] == "0/"
    assert classify_entry({"kind": "keyword", "key_path": "type", "target_file": "0/U"})["stage_id"] == "fields"
    assert classify_entry({"kind": "functionObject", "key_path": "probes",
                           "target_file": "system/functions"})["stage_id"] == "post"
    assert classify_entry({"key_path": "mystery"})["stage_id"] == "Unclassified"


def test_registry_has_zero_unclassified_records():
    from openfoam_case_studio.core.ontology import build_records
    from openfoam_case_studio.core.registry import load_registry

    records = build_records(load_registry())
    assert records
    assert sum(1 for item in records if item.get("unclassified")) == 0
    valid_stages = set(stage_ids())
    for item in records:
        assert item["stage_id"] in valid_stages
        assert 1 <= item["stage_order"] <= len(valid_stages)
    by_name = {item["name"]: item["stage_id"] for item in records}
    assert by_name["surfaceTransformPoints"] == "geometry"
    assert by_name["createPatch"] == "mesh"
    assert by_name["renumberMesh"] == "mesh"
    assert by_name["transformPoints"] == "mesh"
    assert by_name["setFields"] == "fields"
    assert by_name["createViewFactors"] == "physics"
    assert by_name["FoamFile"] == "physics"
    assert by_name["redistributePar"] == "parallel"
    assert by_name["rhoSimpleFoam"] == "solve"
    assert by_name["potentialFoam"] == "solve"
    assert by_name["chtMultiRegionFoam"] == "solve"
