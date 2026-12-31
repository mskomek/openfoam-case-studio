from __future__ import annotations

import hashlib
import json
from pathlib import Path

from openfoam_case_studio.plugin_export import export_payload, main


def _manifest(path: Path) -> dict:
    value = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    for entry in value["files"]:
        content = (path / entry["path"]).read_bytes()
        assert len(content) == entry["size"]
        assert hashlib.sha256(content).hexdigest() == entry["sha256"]
    return value


def test_openfoam_plugins_export_declarative_contracts(tmp_path):
    linter, studio = export_payload(tmp_path / "payloads")
    lint_manifest = _manifest(linter)
    studio_manifest = _manifest(studio)
    assert lint_manifest["id"] == "org.hpcclient.openfoamlint"
    assert lint_manifest["version"] == "0.5.0"
    assert lint_manifest["plugin_api"] == 1
    assert "entrypoints" in lint_manifest
    assert lint_manifest["entrypoints"]["lint_index"] == "data/lint-index.json"
    index = json.loads((linter / "data/lint-index.json").read_text(encoding="utf-8"))
    assert index["rules"]
    rules_path = linter / index["rule_files"][0]["path"]
    assert hashlib.sha256(rules_path.read_bytes()).hexdigest() == index["rule_files"][0]["sha256"]
    assert studio_manifest["id"] == "org.hpcclient.openfoamcasestudio"
    assert studio_manifest["version"] == "0.6.0"
    assert studio_manifest["plugin_api"] == 1
    assert set(studio_manifest["capabilities"]) == {"application-tools", "job-template"}
    assert not list(linter.rglob("*.py"))
    assert not list(studio.rglob("*.py"))
    assert all((Path(item["path"]).suffix != ".py") for item in
               lint_manifest["files"] + studio_manifest["files"])


def test_openfoam_export_cli_writes_both_plugin_payloads(tmp_path, capsys):
    assert main(["--out", str(tmp_path / "cli-payloads")]) == 0
    output = capsys.readouterr().out.splitlines()
    assert len(output) == 2
    assert all((Path(item) / "manifest.json").is_file() for item in output)
