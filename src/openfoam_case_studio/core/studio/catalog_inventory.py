"""Source-pinned v2312 command inventory and coverage summaries."""

from __future__ import annotations

from .catalog_inventory_data import (
    ARCHIVE_BYTES as ARCHIVE_BYTES,
    ARCHIVE_NAME as ARCHIVE_NAME,
    ARCHIVE_SHA256 as ARCHIVE_SHA256,
    DOC_BASE as DOC_BASE,
    FUNCTION_OBJECT_CONFIG_COUNT as FUNCTION_OBJECT_CONFIG_COUNT,
    LEGACY_8 as LEGACY_8,
    NON_EXE_CONFIG_COUNT as NON_EXE_CONFIG_COUNT,
    SOURCE_MANIFEST as SOURCE_MANIFEST,
    SOURCE_TAG as SOURCE_TAG,
    SOURCE_TAG_ALIAS as SOURCE_TAG_ALIAS,
    SOLVER_EXE_COUNT as SOLVER_EXE_COUNT,
    UTILITY_EXE_COUNT as UTILITY_EXE_COUNT,
    _CURATED as _CURATED,
    _MODULE_TAXONOMY as _MODULE_TAXONOMY,
    _REASON_RAW as _REASON_RAW,
    _REASON_TYPED as _REASON_TYPED,
    _SOURCE_SOLVERS as _SOURCE_SOLVERS,
    _SOURCE_UTILS as _SOURCE_UTILS,
    _UTIL_TAXONOMY as _UTIL_TAXONOMY,
)

def _solver_taxonomy(srcdir: str) -> tuple:
    """Derive (family, subcategory) from a solver source dir (deterministic)."""
    tail = srcdir.split("/solvers/", 1)[1].split("/")
    return tail[0], tail[-2] if len(tail) > 2 else tail[0]

def _util_taxonomy(srcdir: str) -> tuple:
    """Derive (category, subcategory, kind) from a utility source dir."""
    parts = srcdir.split("/")
    if parts[0] == "modules":
        cat, sub = _MODULE_TAXONOMY[parts[1]]
        return cat, sub, "utility"
    rest = srcdir.split("/utilities/", 1)[1].split("/")
    top = rest[0]
    cat, fixed = _UTIL_TAXONOMY[top]
    if top == "mesh":
        kind = "converter" if "conversion" in rest else "utility"
        sub = rest[1] if len(rest) > 2 else "general"
        return cat, sub, kind
    sub = rest[1] if (fixed is None and len(rest) > 2) else (fixed or "general")
    return cat, sub, "utility"

def _row(name, cat, sub, kind, proof, avail, family, src, reason):
    if not reason:
        reason = _REASON_TYPED if avail == "ACTIVE-TYPED" else _REASON_RAW
    return {
        "uid": "of2312:" + name, "edition": "esi", "release": "v2312",
        "category": cat, "subcategory": sub, "command_name": name,
        "kind": kind, "controlled_file": "",
        "proof_level": proof, "availability": avail,
        "solver_family": family,
        "documentation_url": DOC_BASE, "source_revision": SOURCE_TAG,
        "source_path": src, "reason": reason,
        "legacy_021": name in LEGACY_8,
    }

def inventory() -> list[dict]:
    rows = [_row(*entry) for entry in _CURATED]
    for name, src in _SOURCE_SOLVERS:
        family, sub = _solver_taxonomy(src)
        rows.append(_row(name, "solver", sub, "solver", "V2312-SOURCE",
                         "RAW-ADVANCED", family, src, ""))
    for name, src in _SOURCE_UTILS:
        cat, sub, kind = _util_taxonomy(src)
        rows.append(_row(name, cat, sub, kind, "V2312-SOURCE",
                         "RAW-ADVANCED", "", src, ""))
    rows.sort(key=lambda r: r["uid"])
    return rows

def coverage_counts() -> dict:
    rows = inventory()
    by_avail: dict[str, int] = {}
    for row in rows:
        by_avail[row["availability"]] = by_avail.get(row["availability"], 0) + 1
    return {
        "discovered_in_scope": len(rows),
        "classified": len(rows),
        "by_availability": by_avail,
        "legacy_021_preserved": len(LEGACY_8),
        "active_typed": sum(1 for r in rows if r["availability"] == "ACTIVE-TYPED"),
        "denominator": {
            "solver_exe": SOLVER_EXE_COUNT,
            "utility_exe": UTILITY_EXE_COUNT,
            "non_exe_configs": NON_EXE_CONFIG_COUNT,
        },
        "archive": {
            "name": ARCHIVE_NAME, "sha256": ARCHIVE_SHA256,
            "bytes": ARCHIVE_BYTES, "source_revision": SOURCE_TAG,
        },
        "site_binaries": "BLOCKED_ENV: no v2312 runtime on site VM; binaries_on_path all null",
        "note": "source-derived 305 (122 solver EXE + 175 utility EXE + 8 non-EXE configs); exhaustive site-binary claim BLOCKED_ENV without v2312 host",
    }
