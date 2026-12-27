from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from openfoam_case_studio.core.registry import (
    ChecksumError,
    EditionMismatchError,
    RegistryError,
    SchemaError,
    load_registry,
    migrate_legacy_catalog,
    migrate_legacy_file,
    validate_entry,
    validate_manifest,
    verify_pack,
)
from openfoam_case_studio.core.registry_cli import main as registry_main

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "src/openfoam_case_studio/data/packs"
LEGACY = ROOT / "src/openfoam_case_studio/data/command_catalog.json"


def _load(pack_dir: Path) -> tuple[dict, list]:
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    entries = json.loads((pack_dir / "entries.json").read_text(encoding="utf-8"))
    return manifest, entries


def _write_pack(folder: Path, manifest: dict, entries: list) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "entries.json").write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    manifest = copy.deepcopy(manifest)
    manifest["files"] = {"entries.json": hashlib.sha256(
        (folder / "entries.json").read_bytes()).hexdigest()}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return folder


def test_all_shipped_packs_verify_and_stay_edition_isolated():
    registry = load_registry(PACKS)
    assert {pack.pack_id for pack in registry.packs} == {
        "esi.v2312", "esi.v2406", "esi.v2412", "esi.v2506",
        "foundation.11", "foundation.12", "foundation.13",
    }
    foundation = registry.require("foundation.12.keyword.controlDict.writeFormat",
                                  edition="foundation", release="12")
    assert foundation["default_value"] == "ascii"
    assert registry.get(foundation["entry_id"], edition="esi", release="v2312") is None
    with pytest.raises(EditionMismatchError):
        registry.require(foundation["entry_id"], edition="esi", release="v2312")
    esi = registry.require("esi.v2312.utility.blockMesh", edition="esi", release="v2312")
    assert esi["verification_status"] == "documented"
    assert esi["sources"] and all("doc.openfoam.com/2312/" in s["url"] for s in esi["sources"])
    assert registry.require("esi.v2312.utility.createPatch", edition="esi",
                            release="v2312")["verification_status"] == "documented"
    assert not [
        entry for entry in registry.find(edition="esi", release="v2312")
        if entry["verification_status"] == "unverified"
    ]


def test_manifest_checksum_rejects_corrupted_and_extra_files(tmp_path):
    manifest, entries = _load(PACKS / "foundation" / "12")
    pack_dir = _write_pack(tmp_path / "foundation" / "12", manifest, entries)
    assert verify_pack(pack_dir).pack_id == "foundation.12"
    (pack_dir / "entries.json").write_text(
        (pack_dir / "entries.json").read_text(encoding="utf-8") + " ", encoding="utf-8")
    with pytest.raises(ChecksumError, match="SHA-256 mismatch"):
        verify_pack(pack_dir)
    _write_pack(pack_dir, manifest, entries)
    (pack_dir / "extra.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ChecksumError, match="file sets differ"):
        verify_pack(pack_dir)


def test_manifest_rejects_bad_algorithm_version_and_unregistered_provenance(tmp_path):
    manifest, entries = _load(PACKS / "foundation" / "12")
    for mutate in (
        lambda m: m.update({"algorithm": "md5"}),
        lambda m: m.update({"schema_version": 1}),
        lambda m: m.update({"pack_id": "esi.12"}),
        lambda m: m["provenance"][0].update({"edition": "esi"}),
    ):
        bad = copy.deepcopy(manifest)
        mutate(bad)
        with pytest.raises(SchemaError):
            validate_manifest(bad)
    assert validate_manifest(manifest)["manifest"]["pack_id"] == "foundation.12"
    unregistered = copy.deepcopy(manifest)
    unregistered["provenance"][0]["source_id"] = "unregistered-source"
    broken = _write_pack(tmp_path / "foundation" / "12", unregistered, entries)
    with pytest.raises(SchemaError, match="not declared in the pack manifest"):
        verify_pack(broken)


def test_entry_validation_enforces_mandatory_fields_and_evidence_gating():
    manifest, entries = _load(PACKS / "foundation" / "12")
    sources = validate_manifest(manifest)["sources"]
    base = copy.deepcopy(entries[1])
    assert validate_entry(base, edition="foundation", release="12",
                          manifest_sources=sources)["entry_id"] == base["entry_id"]
    for field in ("entry_id", "edition", "release", "kind", "target_file", "key_path",
                  "parameters", "verification_status", "parameter_status",
                  "field_evidence", "sources"):
        broken = copy.deepcopy(base)
        broken.pop(field)
        with pytest.raises(SchemaError):
            validate_entry(broken, edition="foundation", release="12", manifest_sources=sources)
    unverified = copy.deepcopy(base)
    unverified.update({"verification_status": "unverified", "parameter_status": "unknown",
                       "sources": [], "choices": [], "required": False})
    assert validate_entry(unverified, edition="foundation", release="12",
                          manifest_sources=sources)["entry_id"] == unverified["entry_id"]
    unverified["default_status"] = "documented"
    unverified["default_value"] = "0"
    with pytest.raises(SchemaError, match="unverified"):
        validate_entry(unverified, edition="foundation", release="12", manifest_sources=sources)
    documented_no_source = copy.deepcopy(base)
    documented_no_source["sources"] = []
    with pytest.raises(SchemaError, match="documented"):
        validate_entry(documented_no_source, edition="foundation", release="12",
                       manifest_sources=sources)
    bad_ref = copy.deepcopy(base)
    bad_ref["sources"][0]["source_id"] = "unknown-source"
    with pytest.raises(SchemaError, match="not declared"):
        validate_entry(bad_ref, edition="foundation", release="12", manifest_sources=sources)
    traversal = copy.deepcopy(base)
    traversal["target_file"] = "../outside/controlDict"
    with pytest.raises(SchemaError, match="traversal"):
        validate_entry(traversal, edition="foundation", release="12", manifest_sources=sources)


def test_legacy_migration_is_backward_compatible_and_unverified():
    legacy = json.loads(LEGACY.read_text(encoding="utf-8"))
    migrated = migrate_legacy_catalog(legacy)
    assert migrated["schema_version"] == 2
    assert migrated["entry_count"] == len(legacy) == 18
    assert migrated["migrated_from"] == "command_catalog.json"
    ids = [item["entry_id"] for item in migrated["entries"]]
    assert len(set(ids)) == 18
    assert all(item["edition"] == "esi" and item["release"] == "v2312" for item in migrated["entries"])
    assert all(item["verification_status"] == "unverified"
               and item["parameter_status"] == "unknown"
               and item.get("default_value") is None
               and item["sources"] == [] for item in migrated["entries"])
    assert migrate_legacy_file(LEGACY)["entries"] == migrated["entries"]
    with pytest.raises(RegistryError):
        migrate_legacy_catalog([{"name": "bad\ncommand"}])


def test_registry_cli_validate_prints_pack_and_migration_summary(capsys):
    assert registry_main(["validate", "--packs", str(PACKS), "--legacy", str(LEGACY)]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "PASS"
    assert output["legacy"] == {"file": "command_catalog.json", "entries": 18}
    assert {item["pack_id"] for item in output["packs"]} == {
        "esi.v2312", "esi.v2406", "esi.v2412", "esi.v2506",
        "foundation.11", "foundation.12", "foundation.13",
    }
