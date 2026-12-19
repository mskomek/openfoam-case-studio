"""JSON, Markdown, and SARIF report formatting."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from urllib.parse import urlparse

ALLOWED_DOC_DOMAINS = frozenset({"doc.openfoam.com", "openfoam.com", "openfoam.org"})


def allowed_documentation_url(url: str) -> bool:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and any(host == domain or host.endswith("." + domain)
                                             for domain in ALLOWED_DOC_DOMAINS)


def _plain(item):
    if is_dataclass(item):
        return {key: _plain(value) for key, value in asdict(item).items()}
    if isinstance(item, dict):
        return {str(key): _plain(value) for key, value in item.items()}
    if isinstance(item, (tuple, list)):
        return [_plain(value) for value in item]
    return item


def to_json(diagnostics) -> str:
    return json.dumps([_plain(item) for item in diagnostics], ensure_ascii=False, indent=2)


def to_markdown(diagnostics) -> str:
    lines = ["# OpenFOAM Case Studio lint report", ""]
    for item in diagnostics:
        raw = _plain(item)
        lines.append(f"- **{raw['severity'].upper()} {raw['rule_id']}** "
                     f"{raw['file']}:{raw['line']} {raw['message']}")
    return "\n".join(lines) + "\n"


def to_sarif(diagnostics) -> str:
    results = []
    for item in diagnostics:
        raw = _plain(item)
        results.append({
            "ruleId": raw["rule_id"],
            "level": {"error": "error", "warning": "warning", "info": "note"}.get(raw["severity"], "note"),
            "message": {"text": raw["message"]},
            "locations": [{"physicalLocation": {"artifactLocation": {"uri": raw["file"]},
                           "region": {"startLine": raw["line"], "startColumn": raw["column"]}}}],
        })
    return json.dumps({"version": "2.1.0", "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
                       "runs": [{"tool": {"driver": {"name": "OpenFOAM Case Studio"}}, "results": results}]},
                      ensure_ascii=False, indent=2)
