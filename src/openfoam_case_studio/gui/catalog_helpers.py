"""Pure (wx-independent) helpers for the Catalog Browser pane."""

from __future__ import annotations

VERIFIED_STATUSES = frozenset({"documented", "runtime_verified"})


def is_record_verified(record: dict) -> bool:
    """Return True when a catalog record is verified or has a legacy source URL."""
    status = record.get("verification_status")
    if status is not None and str(status).strip():
        return str(status).strip() in VERIFIED_STATUSES
    return bool(str(record.get("source_url") or "").strip())


def format_catalog_count(shown: int, total: int, template: str) -> str:
    """Format the visible/total catalog match count using a localized template."""
    return template.format(shown=shown, total=total)
