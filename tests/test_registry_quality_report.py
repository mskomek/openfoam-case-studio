from __future__ import annotations

import json
from pathlib import Path

from openfoam_case_studio.core.registry_quality import write_quality_report


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src/openfoam_case_studio/data"


def test_registry_quality_outputs_are_deterministic_and_lf_only(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    write_quality_report(DATA / "packs", DATA / "workflow_ontology.json", first)
    write_quality_report(DATA / "packs", DATA / "workflow_ontology.json", second)
    coverage = (first / "coverage.json").read_bytes()
    unresolved = (first / "unresolved.jsonl").read_bytes()
    assert coverage == (second / "coverage.json").read_bytes()
    assert unresolved == (second / "unresolved.jsonl").read_bytes()
    assert b"\r" not in unresolved
    report = json.loads(coverage)
    assert report["scope"] == "local-catalogue-only"
    assert report["official_denominator"] is None
    assert report["pack_count"] == 7
    assert report["entry_count"] == sum(item["entries"] for item in report["packs"])
    pending = [json.loads(line) for line in unresolved.decode().splitlines()]
    assert pending and all(item["reason"] for item in pending)
