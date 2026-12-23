"""Strict schema rules for offline Registry v2 manifests and entries."""

from __future__ import annotations

import re
from typing import Any

SCHEMA_VERSION = 2
EDITIONS = frozenset({"esi", "foundation"})
KINDS = frozenset({
    "solver", "utility", "dictionary", "keyword", "boundaryCondition",
    "functionObject", "fvScheme", "fvSolution",
})
VERIFICATION_STATUS = frozenset({"unverified", "documented", "runtime_verified"})
PARAMETER_STATUS = frozenset({"unknown", "partial", "complete"})
DEFAULT_STATUS = frozenset({"unknown", "documented", "runtime_contextual"})
VALUE_TYPES = frozenset({
    "word", "switch", "scalar", "label", "dimensionSet", "dimensionedScalar",
    "dimensionedVector", "vector", "tensor", "list", "subdict", "path",
})
ENTRY_FIELDS = frozenset({
    "entry_id", "edition", "release", "kind", "target_file", "key_path",
    "parameters", "verification_status", "parameter_status", "field_evidence",
    "sources", "value_type", "dimensions", "required", "default_status",
    "default_value", "choices", "workflow_stage", "command_line", "legacy",
})
MANIFEST_FIELDS = frozenset({
    "schema_version", "pack_id", "edition", "release", "algorithm",
    "files", "entry_count", "provenance",
})
SOURCE_FIELDS = frozenset({"source_id", "url", "locator", "accessed_utc"})
_NAME = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")
_ENTRY_ID = re.compile(r"^(esi|foundation)\.[A-Za-z0-9_.-]+\.[A-Za-z]+\.[A-Za-z0-9_.-]+$")
_TARGET = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./+-]*$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


class RegistryError(ValueError):
    """Base error for registry data integrity failures."""


class SchemaError(RegistryError):
    """A manifest or entry violates the Registry v2 contract."""


def _require_dict(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise SchemaError(f"{label} must be an object")
    return value


def _require_str(value: Any, label: str, pattern: re.Pattern[str] | None = None) -> str:
    if not isinstance(value, str) or not value or "\r" in value or "\n" in value or "\0" in value:
        raise SchemaError(f"{label} must be a non-empty single-line string")
    if pattern is not None and not pattern.fullmatch(value):
        raise SchemaError(f"{label} has an invalid format: {value!r}")
    return value


def validate_source(source: Any, *, label: str = "source",
                    allow_extras: frozenset[str] = frozenset()) -> dict[str, Any]:
    data = _require_dict(source, label)
    if not SOURCE_FIELDS <= set(data) or not set(data) <= (SOURCE_FIELDS | allow_extras):
        raise SchemaError(f"{label} must declare {sorted(SOURCE_FIELDS)} and no other keys")
    result = {
        "source_id": _require_str(data["source_id"], f"{label}.source_id", _NAME),
        "url": _require_str(data["url"], f"{label}.url"),
        "locator": _require_str(data["locator"], f"{label}.locator"),
        "accessed_utc": _require_str(data["accessed_utc"], f"{label}.accessed_utc", _DATE),
    }
    if not result["url"].startswith(("https://", "http://")):
        raise SchemaError(f"{label}.url must be an official http(s) URL")
    return result


def validate_parameter(param: Any, source_ids: set[str], *, label: str = "parameter") -> dict[str, Any]:
    data = _require_dict(param, label)
    allowed = {"name", "value_type", "required", "default_status", "default_value",
               "choices", "dimensions", "source_ids"}
    if not set(data) <= allowed or "name" not in data or "value_type" not in data:
        raise SchemaError(f"{label} has invalid keys")
    name = _require_str(data["name"], f"{label}.name", _NAME)
    value_type = _require_str(data["value_type"], f"{label}.value_type")
    if value_type not in VALUE_TYPES:
        raise SchemaError(f"{label}.value_type unsupported: {value_type}")
    default_status = data.get("default_status", "unknown")
    if default_status not in DEFAULT_STATUS:
        raise SchemaError(f"{label}.default_status unsupported: {default_status}")
    refs = data.get("source_ids", [])
    if not isinstance(refs, list) or any(ref not in source_ids for ref in refs):
        raise SchemaError(f"{label}.source_ids must reference record sources")
    choices = data.get("choices", [])
    if not isinstance(choices, list) or any(not isinstance(c, str) or "\n" in c for c in choices):
        raise SchemaError(f"{label}.choices must be a list of single-line strings")
    required = data.get("required", False)
    if not isinstance(required, bool):
        raise SchemaError(f"{label}.required must be a boolean")
    return {
        "name": name,
        "value_type": value_type,
        "required": required,
        "default_status": default_status,
        "default_value": data.get("default_value"),
        "choices": choices,
        "dimensions": data.get("dimensions"),
        "source_ids": refs,
    }


def validate_entry(entry: Any, *, edition: str, release: str,
                   manifest_sources: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Validate one v2 entry; edition/release must match the pack exactly."""
    data = _require_dict(entry, "entry")
    unknown = set(data) - ENTRY_FIELDS
    if unknown:
        raise SchemaError(f"entry has unknown fields: {sorted(unknown)}")
    required = {"entry_id", "edition", "release", "kind", "target_file", "key_path",
                "parameters", "verification_status", "parameter_status", "field_evidence", "sources"}
    if not required <= set(data):
        raise SchemaError(f"entry missing fields: {sorted(required - set(data))}")
    if data["edition"] != edition or data["release"] != release:
        raise SchemaError("entry edition/release does not match its pack")
    entry_id = _require_str(data["entry_id"], "entry.entry_id", _ENTRY_ID)
    if not entry_id.startswith(f"{edition}.{release}."):
        raise SchemaError(f"entry_id {entry_id} does not match {edition}/{release}")
    kind = data["kind"]
    if kind not in KINDS:
        raise SchemaError(f"entry.kind unsupported: {kind}")
    verification = data["verification_status"]
    parameter_status = data["parameter_status"]
    if verification not in VERIFICATION_STATUS or parameter_status not in PARAMETER_STATUS:
        raise SchemaError("entry has invalid verification or parameter status")
    default_status = data.get("default_status", "unknown")
    if default_status not in DEFAULT_STATUS:
        raise SchemaError(f"entry.default_status unsupported: {default_status}")
    sources = data["sources"]
    if not isinstance(sources, list):
        raise SchemaError("entry.sources must be a list")
    validated_sources = [validate_source(src, label="entry.source") for src in sources]
    source_ids = [src["source_id"] for src in validated_sources]
    if len(source_ids) != len(set(source_ids)):
        raise SchemaError("entry has duplicate source_id values")
    if manifest_sources is not None:
        for src in validated_sources:
            expected = manifest_sources.get(src["source_id"])
            if (expected is None or expected["url"] != src["url"]
                    or expected["accessed_utc"] != src["accessed_utc"]):
                raise SchemaError(f"source {src['source_id']} is not declared in the pack manifest")
    evidenced = verification in {"documented", "runtime_verified"}
    if evidenced and (not validated_sources or parameter_status == "unknown"):
        raise SchemaError("documented entries need sources and a known parameter status")
    if not evidenced and (validated_sources or parameter_status != "unknown"
                          or default_status != "unknown" or data.get("default_value") is not None
                          or data.get("choices") or data.get("parameters")
                          or data.get("command_line") or data.get("field_evidence")):
        raise SchemaError("unverified entries must not assert evidence, defaults or parameters")
    if default_status == "documented" and (not evidenced or data.get("default_value") is None):
        raise SchemaError("documented default requires an evidenced entry and a default_value")
    params = data["parameters"]
    field_evidence = data["field_evidence"]
    if not isinstance(params, list) or not isinstance(field_evidence, list):
        raise SchemaError("parameters and field_evidence must be lists")
    for item in field_evidence:
        field = _require_dict(item, "field_evidence item")
        if not set(field) <= {"field", "value", "source_ids"} or "field" not in field:
            raise SchemaError("invalid field_evidence item")
        if any(ref not in source_ids for ref in field.get("source_ids", [])):
            raise SchemaError("field_evidence references an unknown source_id")
    for param in params:
        validate_parameter(param, set(source_ids))
    if data.get("command_line") is not None:
        _validate_command_line(data["command_line"], set(source_ids))
    target = data["target_file"]
    if target == "*" or (target == "" and kind in {"solver", "utility"}):
        pass
    elif (not isinstance(target, str) or not _TARGET.fullmatch(target)
          or target.endswith("/") or ".." in target.split("/")
          or "" in target.split("/")):
        raise SchemaError("target_file must be '*' or a relative case path without traversal")
    _require_str(data["key_path"], "entry.key_path")
    if data.get("required") is not None and not isinstance(data["required"], bool):
        raise SchemaError("entry.required must be a boolean")
    if data.get("choices") is not None:
        choices = data["choices"]
        if not isinstance(choices, list) or any(not isinstance(c, str) or "\n" in c for c in choices):
            raise SchemaError("entry.choices must be a list of single-line strings")
    if not evidenced and kind in {"solver", "utility"}:
        # Legacy stubs are allowed to name commands without claiming verified options.
        pass
    return dict(data)


def _validate_command_line(command_line: Any, source_ids: set[str]) -> dict[str, Any]:
    data = _require_dict(command_line, "command_line")
    if not set(data) <= {"options", "arguments"}:
        raise SchemaError("command_line has unknown fields")
    options = data.get("options", [])
    arguments = data.get("arguments", [])
    if not isinstance(options, list) or not isinstance(arguments, list):
        raise SchemaError("command_line options and arguments must be lists")
    for option in options:
        item = _require_dict(option, "command_line option")
        if not set(item) <= {"flag", "takes_value", "value_type", "required", "choices", "source_ids"}:
            raise SchemaError("command_line option has unknown fields")
        _require_str(item.get("flag"), "option.flag")
        if not isinstance(item.get("takes_value"), bool):
            raise SchemaError("option.takes_value must be a boolean")
        if item.get("value_type") is not None and item["value_type"] not in VALUE_TYPES:
            raise SchemaError("option.value_type unsupported")
        if any(ref not in source_ids for ref in item.get("source_ids", [])):
            raise SchemaError("option references an unknown source_id")
    return data


def validate_manifest(manifest: Any) -> dict[str, Any]:
    data = _require_dict(manifest, "manifest")
    if set(data) != MANIFEST_FIELDS:
        raise SchemaError(f"manifest must declare exactly {sorted(MANIFEST_FIELDS)}")
    if data["schema_version"] != SCHEMA_VERSION:
        raise SchemaError("unsupported manifest schema_version")
    edition = _require_str(data["edition"], "manifest.edition")
    if edition not in EDITIONS:
        raise SchemaError(f"unsupported edition: {edition}")
    release = _require_str(data["release"], "manifest.release", _NAME)
    if data["pack_id"] != f"{edition}.{release}":
        raise SchemaError("manifest.pack_id must equal '<edition>.<release>'")
    if data["algorithm"] != "sha256":
        raise SchemaError("manifest.algorithm must be sha256")
    files = _require_dict(data["files"], "manifest.files")
    if "entries.json" not in files:
        raise SchemaError("manifest.files must list entries.json")
    for name, digest in files.items():
        _require_str(name, "manifest file name", _NAME)
        _require_str(digest, "manifest file digest", _HEX64)
    if not isinstance(data["entry_count"], int) or isinstance(data["entry_count"], bool) \
            or data["entry_count"] < 0:
        raise SchemaError("manifest.entry_count must be a non-negative integer")
    provenance = data["provenance"]
    if not isinstance(provenance, list):
        raise SchemaError("manifest.provenance must be a list")
    sources: dict[str, dict[str, Any]] = {}
    for item in provenance:
        src = validate_source(item, label="manifest provenance",
                              allow_extras=frozenset({"edition", "release", "summary"}))
        if item.get("edition") != edition or item.get("release") != release:
            raise SchemaError(f"source {src['source_id']} edition/release does not match pack")
        if src["source_id"] in sources:
            raise SchemaError("duplicate source_id in manifest provenance")
        sources[src["source_id"]] = src
    return {"manifest": data, "sources": sources}
