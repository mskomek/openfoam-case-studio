"""Deterministic registry scope and unresolved-record report generation."""

from __future__ import annotations

import json
import argparse
from collections import Counter
from pathlib import Path

from .registry import load_registry


def build_quality_report(packs_root: str | Path, ontology_path: str | Path) -> tuple[dict, list[dict]]:
    """Summarize verified local scope without implying complete official coverage."""
    registry = load_registry(packs_root)
    pack_summaries = []
    unresolved = []
    source_count = 0
    for pack in sorted(registry.packs, key=lambda item: item.pack_id):
        counts = Counter(entry["kind"] for entry in pack.entries)
        statuses = Counter(entry["verification_status"] for entry in pack.entries)
        pack_summaries.append({
            "pack_id": pack.pack_id,
            "edition": pack.edition,
            "release": pack.release,
            "entries": len(pack.entries),
            "kinds": dict(sorted(counts.items())),
            "verification_status": dict(sorted(statuses.items())),
            "provenance_sources": len(pack.sources),
        })
        source_count += len(pack.sources)
        for entry in sorted(pack.entries, key=lambda item: item["entry_id"]):
            if entry["verification_status"] != "unverified":
                continue
            unresolved.append({
                "edition": pack.edition,
                "release": pack.release,
                "entry_id": entry["entry_id"],
                "reason": "Registry record is explicitly marked unverified.",
            })
    ontology = json.loads(Path(ontology_path).read_text(encoding="utf-8"))
    for item in ontology.get("unresolved", []):
        unresolved.append({"edition": "mixed", "release": "mixed",
                           "entry_id": "workflow_ontology", "reason": item})
    return ({"schema_version": 1, "scope": "local-catalogue-only",
             "official_denominator": None,
             "official_denominator_note": "No complete exact-version official inventory was established.",
             "license_boundary": "Registry records contain factual metadata and short original summaries;"
             " no GPLv3 source or manual text is reproduced.",
             "pack_count": len(pack_summaries), "entry_count": sum(
                 item["entries"] for item in pack_summaries),
             "provenance_source_count": source_count, "packs": pack_summaries}, unresolved)


def write_quality_report(packs_root: str | Path, ontology_path: str | Path,
                         output_dir: str | Path) -> tuple[Path, Path]:
    """Write stable UTF-8 JSON and LF-only JSONL quality artifacts."""
    report, unresolved = build_quality_report(packs_root, ontology_path)
    target = Path(output_dir)
    target.mkdir(parents=True, exist_ok=True)
    coverage_path = target / "coverage.json"
    unresolved_path = target / "unresolved.jsonl"
    coverage_path.write_bytes((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode())
    lines = "".join(json.dumps(item, ensure_ascii=False, sort_keys=True) + "\n"
                    for item in unresolved)
    unresolved_path.write_bytes(lines.encode("utf-8"))
    return coverage_path, unresolved_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Write an offline registry quality report")
    parser.add_argument("--packs", default=None)
    parser.add_argument("--ontology", default=None)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    package_data = Path(__file__).resolve().parents[1] / "data"
    coverage, unresolved = write_quality_report(
        args.packs or package_data / "packs",
        args.ontology or package_data / "workflow_ontology.json", args.out)
    print(f"{coverage}\n{unresolved}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
