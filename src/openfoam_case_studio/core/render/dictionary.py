"""Evidence-gated offline OpenFOAM dictionary rendering (wx-free)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..registry import EditionMismatchError, Registry, SchemaError
from .safety import ValidationError, validate_value

_EVIDENCED = frozenset({"documented", "runtime_verified"})
_KNOWN_PARAMS = frozenset({"partial", "complete"})


class RenderError(ValueError):
    """Rendering refused because the registry lacks sufficient evidence."""


class MissingEvidenceError(RenderError):
    """A keyword, default, value or edition/release has no verified evidence."""


@dataclass(frozen=True)
class RenderResult:
    text: str
    provenance: tuple[dict[str, Any], ...]
    entry_ids: tuple[str, ...]


def is_evidenced(entry: dict[str, Any]) -> bool:
    return (entry["verification_status"] in _EVIDENCED
            and entry["parameter_status"] in _KNOWN_PARAMS
            and bool(entry["sources"]))


def provenance_for(entry: dict[str, Any], registry: Registry) -> list[dict[str, Any]]:
    if not is_evidenced(entry):
        return []
    pack_sources = registry.sources(edition=entry["edition"], release=entry["release"])
    records: list[dict[str, Any]] = []
    for src in entry["sources"]:
        meta = pack_sources.get(src["source_id"], {})
        records.append({
            "entry_id": entry["entry_id"],
            "source_id": src["source_id"],
            "url": src["url"],
            "locator": src["locator"],
            "accessed_utc": src["accessed_utc"],
            "edition": meta.get("edition", entry["edition"]),
            "release": meta.get("release", entry["release"]),
        })
    return records


def _dedupe(provenance: list[dict[str, Any]]) -> tuple[dict[str, Any], ...]:
    seen: set[tuple[Any, ...]] = set()
    unique: list[dict[str, Any]] = []
    for item in provenance:
        key = tuple(sorted(item.items()))
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return tuple(unique)


def _pack_exists(registry: Registry, edition: str, release: str) -> None:
    if not registry.find(edition=edition, release=release):
        raise MissingEvidenceError(f"no verified pack for {edition}/{release}")


def _parameter(params: dict[str, dict[str, Any]], name: str, entry_id: str) -> dict[str, Any]:
    if name not in params:
        raise MissingEvidenceError(f"{entry_id}: no evidence for header field '{name}'")
    return params[name]


def render_foam_file_header(object_name: str, *, edition: str, release: str,
                            registry: Registry, format: str = "ascii",
                            class_name: str = "dictionary",
                            version: str | None = None) -> RenderResult:
    """Render a FoamFile header using only evidenced header fields."""
    entry = registry.require(f"{edition}.{release}.dictionary.FoamFile",
                             edition=edition, release=release)
    if not is_evidenced(entry):
        raise MissingEvidenceError(f"{entry['entry_id']}: header is not evidenced")
    params = {param["name"]: param for param in entry["parameters"]}
    obj = _parameter(params, "object", entry["entry_id"])
    fmt = _parameter(params, "format", entry["entry_id"])
    cls = _parameter(params, "class", entry["entry_id"])
    ver = _parameter(params, "version", entry["entry_id"])
    if version is None:
        if ver["default_status"] != "documented" or ver["default_value"] is None:
            raise MissingEvidenceError(f"{entry['entry_id']}: no documented version")
        version_text = validate_value(str(ver["default_value"]), ver["value_type"],
                                      label="version")
    else:
        version_text = validate_value(version, ver["value_type"], label="version")
    lines = (
        "FoamFile",
        "{",
        f"    version {version_text};",
        f"    format {validate_value(format, fmt['value_type'], choices=fmt['choices'], label='format')};",
        f"    class {validate_value(class_name, cls['value_type'], choices=cls['choices'], label='class')};",
        f"    object {validate_value(object_name, obj['value_type'], label='object')};",
        "}",
    )
    return RenderResult("\n".join(lines),
                        _dedupe(provenance_for(entry, registry)),
                        (entry["entry_id"],))


def render_dictionary(edition: str, release: str, target_file: str,
                      values: dict[str, str], registry: Registry, *,
                      include_header: bool = False, object_name: str | None = None,
                      include_defaults: bool = True) -> RenderResult:
    """Render evidenced keyword entries for one target file; unknown keys fail closed."""
    _pack_exists(registry, edition, release)
    entries = registry.find(edition=edition, release=release, kind="keyword",
                            target_file=target_file)
    if not entries:
        raise MissingEvidenceError(f"no keyword evidence for {edition}/{release} {target_file}")
    by_key = {entry["key_path"]: entry for entry in entries}
    unknown = sorted(set(values) - set(by_key))
    if unknown:
        raise MissingEvidenceError(f"no registry evidence for key(s): {', '.join(unknown)}")
    lines: list[str] = []
    provenance: list[dict[str, Any]] = []
    used_entries: list[str] = []
    width = max(16, max(len(item) for item in by_key) + 2)
    for key in sorted(by_key):
        entry = by_key[key]
        if not is_evidenced(entry):
            raise MissingEvidenceError(f"{entry['entry_id']}: unverified entry cannot be rendered")
        value_text: str | None = None
        if key in values:
            value_text = validate_value(str(values[key]), entry["value_type"],
                                        choices=entry.get("choices") or None, label=key)
        elif entry.get("required"):
            if entry["default_status"] == "documented" and entry["default_value"] is not None:
                value_text = validate_value(str(entry["default_value"]), entry["value_type"],
                                            choices=entry.get("choices") or None, label=key)
            else:
                raise MissingEvidenceError(f"{entry['entry_id']}: required key '{key}' has no value "
                                           "and no documented default")
        elif include_defaults and entry.get("default_status") == "documented" \
                and entry.get("default_value") is not None:
            value_text = validate_value(str(entry["default_value"]), entry["value_type"],
                                        choices=entry.get("choices") or None, label=key)
        if value_text is None:
            continue
        lines.append(f"{key:<{width}}{value_text};")
        provenance.extend(provenance_for(entry, registry))
        if entry["entry_id"] not in used_entries:
            used_entries.append(entry["entry_id"])
    body = "\n".join(lines) + "\n"
    if include_header:
        header = render_foam_file_header(
            object_name or Path(target_file).name,
            edition=edition, release=release, registry=registry)
        body = header.text + "\n" + body
        provenance.extend(header.provenance)
        used_entries.extend(eid for eid in header.entry_ids if eid not in used_entries)
    return RenderResult(body, _dedupe(provenance), tuple(used_entries))


__all__ = [
    "MissingEvidenceError",
    "RenderError",
    "RenderResult",
    "is_evidenced",
    "provenance_for",
    "render_dictionary",
    "render_foam_file_header",
    "ValidationError",
    "EditionMismatchError",
    "SchemaError",
]
