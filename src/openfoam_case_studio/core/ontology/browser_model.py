"""Browser records, views and edition/release/category filters (W14).

Records come exclusively from verified Registry v2 packs plus unclassified
legacy entries; no command, keyword or default is invented here.
"""

from __future__ import annotations

from typing import Any, Iterable

from .workflow_ontology import classify_entry, stage_ids


def build_records(registry: Any, legacy_commands: list[dict] | None = None) -> list[dict]:
    """Flatten verified registry packs and legacy entries into browser records."""
    records: list[dict] = []
    known_names: set[str] = set()
    for pack in registry.packs:
        sources = pack.sources
        for entry in pack.entries:
            classification = classify_entry(entry)
            primary = entry["sources"][0] if entry.get("sources") else {}
            source = sources.get(primary.get("source_id", ""), {})
            name = str(entry.get("key_path") or entry["entry_id"].split(".")[-1])
            known_names.add(name)
            records.append({
                "name": name,
                "entry_id": entry["entry_id"],
                "category": classification["category"],
                "kind": entry["kind"],
                "edition": pack.edition,
                "release": pack.release,
                "target_file": entry["target_file"],
                "branch": classification["branch"],
                "stage_id": classification["stage_id"],
                "stage_order": _stage_order(classification["stage_id"]),
                "verification_status": entry["verification_status"],
                "source_url": primary.get("url") or source.get("url", ""),
                "description": source.get("summary") or primary.get("locator", ""),
                "parameters": [str(item["name"]) for item in entry.get("parameters", [])],
                "unclassified": classification["stage_id"] == "Unclassified"
                or classification["branch"] == "Unclassified"
                or classification["category"] == "Unclassified",
            })
    for legacy in legacy_commands or []:
        name = str(legacy.get("name", ""))
        if not name or name in known_names:
            continue
        classification = classify_entry({"kind": "utility" if " " not in name else "",
                                         "key_path": name,
                                         "target_file": ""})
        records.append({
            "name": name,
            "entry_id": "",
            "category": str(legacy.get("category", "") or "Unclassified"),
            "kind": "legacy",
            "edition": "",
            "release": "",
            "target_file": "",
            "branch": "Unclassified",
            "stage_id": "Unclassified",
            "stage_order": 99,
            "verification_status": str(legacy.get("verification_status", "unverified")),
            "source_url": str(legacy.get("source_url") or legacy.get("source") or ""),
            "description": str(legacy.get("description", "")),
            "parameters": [str(item) for item in legacy.get("parameters", [])]
            if isinstance(legacy.get("parameters"), list) else [],
            "unclassified": True,
        })
    return records


def _stage_order(stage_id: str) -> int:
    order = stage_ids()
    return order.index(stage_id) + 1 if stage_id in order else 99


def build_search_index(records: Iterable[dict]) -> tuple[tuple[dict, str], ...]:
    """Cache the searchable projection so keystrokes do not rebuild record text."""
    fields = ("name", "category", "target_file", "edition", "release", "description")
    return tuple((item, " ".join(str(item.get(key, "")) for key in fields).casefold())
                 for item in records)


def filter_index(index: Iterable[tuple[dict, str]], *, view: str = "workflow",
                 edition: str = "", release: str = "", category: str = "",
                 query: str = "") -> list[dict]:
    """Apply filters to an indexed catalog projection."""
    needle = query.casefold().strip()
    result = []
    for item, search_text in index:
        if needle and needle not in search_text:
            continue
        if edition and item.get("edition", "") and item["edition"] != edition:
            continue
        if release and item.get("release", "") and item["release"] != release:
            continue
        if category and item.get("category", "") and item["category"] != category:
            continue
        result.append(item)
    if view == "workflow":
        return sorted(result, key=lambda item: (item["stage_order"], item["name"].casefold()))
    if view == "dictionary":
        order = {branch: position for position, branch in enumerate(
            ("0/", "constant/", "system/", "CLI", "Unclassified"))}
        return sorted(result, key=lambda item: (order.get(item["branch"], 99),
                                                item["target_file"].casefold(),
                                                item["name"].casefold()))
    return sorted(result, key=lambda item: item["name"].casefold())


def filter_records(records: list[dict], *, view: str = "workflow",
                   edition: str = "", release: str = "", category: str = "",
                   query: str = "") -> list[dict]:
    """Apply view, edition, category and text filters to catalog records.

    Unclassified records stay visible in their own group; they are never hidden
    by a classification filter (an explicit text query still applies).
    """
    return filter_index(build_search_index(records), view=view, edition=edition,
                        release=release, category=category, query=query)


def group_records(records: list[dict], view: str) -> list[tuple[str, list[dict]]]:
    """Group filtered records into ordered, labelled browser sections."""
    if view == "workflow":
        keys = [("stage_id", stage_id) for stage_id in stage_ids()]
    elif view == "dictionary":
        keys = [("branch", branch) for branch in ("0/", "constant/", "system/", "CLI")]
    else:
        keys = []
    groups: list[tuple[str, list[dict]]] = []
    buckets: dict[str, list[dict]] = {}
    for item in records:
        key = item.get("stage_id") if view == "workflow" else item.get("branch")
        buckets.setdefault(str(key or "Unclassified"), []).append(item)
    used: set[int] = set()
    for field, value in keys:
        matched = buckets.get(value, [])
        used.update(id(item) for item in matched)
        if matched:
            groups.append((value, matched))
    leftover = [item for item in records if id(item) not in used]
    if leftover:
        groups.append(("Unclassified", leftover))
    return groups
