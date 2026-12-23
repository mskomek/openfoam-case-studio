"""Backward-compatible migration of legacy command_catalog.json into Registry v2."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .schema import RegistryError, validate_entry

_CATEGORY_KIND = {
    "Mesh": "utility",
    "Parallel": "utility",
    "Solver": "solver",
    "Postprocessing": "utility",
}
_SLUG = re.compile(r"[^A-Za-z0-9_.-]+")


def migrate_legacy_catalog(items: Any, *, edition: str = "esi", release: str = "v2312",
                           legacy_name: str = "command_catalog.json") -> dict[str, Any]:
    """Convert legacy draft-only catalog items into unverified v2 entries.

    Legacy names are carried as unconfirmed candidates: no parameter, default or
    option claim is migrated, so evidence-gated rendering fails closed on them.
    """
    if not isinstance(items, list):
        raise RegistryError("legacy catalog must be a JSON list")
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in items:
        if not isinstance(raw, dict) or not isinstance(raw.get("name"), str) or not raw["name"]:
            raise RegistryError("legacy item must declare a non-empty name")
        name = raw["name"]
        if "\r" in name or "\n" in name or "\0" in name:
            raise RegistryError("legacy name must be single-line")
        category = raw.get("category", "")
        kind = _CATEGORY_KIND.get(category, "utility")
        slug = _SLUG.sub("_", name).strip("._")
        if not slug:
            raise RegistryError(f"cannot derive an entry slug for {name!r}")
        entry_id = f"{edition}.{release}.{kind}.{slug}"
        if entry_id in seen:
            raise RegistryError(f"duplicate migrated entry_id: {entry_id}")
        seen.add(entry_id)
        entry: dict[str, Any] = {
            "entry_id": entry_id,
            "edition": edition,
            "release": release,
            "kind": kind,
            "target_file": "",
            "key_path": name,
            "parameters": [],
            "verification_status": "unverified",
            "parameter_status": "unknown",
            "field_evidence": [],
            "sources": [],
            "legacy": {
                "file": legacy_name,
                "category": category,
                "source": raw.get("source", ""),
                "execution": raw.get("execution", ""),
            },
        }
        validate_entry(entry, edition=edition, release=release)
        entries.append(entry)
    return {
        "schema_version": 2,
        "migrated_from": legacy_name,
        "edition": edition,
        "release": release,
        "entry_count": len(entries),
        "entries": entries,
    }


def migrate_legacy_file(path: str | Path, *, edition: str = "esi",
                        release: str = "v2312") -> dict[str, Any]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return migrate_legacy_catalog(raw, edition=edition, release=release,
                                  legacy_name=Path(path).name)
