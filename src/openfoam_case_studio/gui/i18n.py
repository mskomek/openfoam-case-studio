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
