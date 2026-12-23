"""Matched runtime English and Turkish catalogs."""

from __future__ import annotations

import json
from importlib.resources import files

_language = "en"
_catalogs: dict[str, dict[str, str]] = {}


def catalog(language: str) -> dict[str, str]:
    if language not in _catalogs:
        path = files("openfoam_case_studio").joinpath("locales", f"{language}.json")
        _catalogs[language] = json.loads(path.read_text(encoding="utf-8"))
    return _catalogs[language]


def set_language(language: str) -> None:
    global _language
    if language not in {"en", "tr"}:
        raise ValueError(f"unsupported language {language!r}")
    _language = language


def language() -> str:
    return _language


def text(key: str) -> str:
    return catalog(_language).get(key, key)


def summary(counts: dict[str, int], *, prefix: str = "status") -> str:
    """G7: English singular/plural counts; Turkish stays singular after numbers."""
    err, warn, inf = (counts.get("error", 0), counts.get("warning", 0), counts.get("info", 0))
    values = {"errors": err, "warnings": warn, "info": inf,
              "error": err, "warning": warn}
    if _language == "tr":
        return text(f"{prefix}.summary").format(**values)
    singles = tuple(name for name, value in (("error", err), ("warning", warn), ("info", inf))
                    if value == 1)
    key = f"{prefix}.summary"
    if singles:
        candidate = f"{prefix}.summary_1_" + "_1_".join(singles)
        if text(candidate) != candidate:
            key = candidate
    return text(key).format(**values)


__all__ = ["catalog", "language", "set_language", "summary", "text"]
