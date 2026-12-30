"""Pure, wx-independent view-model helpers for InsertEntryDialog."""

from __future__ import annotations

from dataclasses import dataclass
import shlex

from openfoam_case_studio.core.render.safety import (
    ValidationError,
    reject_unsafe_text,
    validate_cli_token,
    validate_value,
    validate_word,
)

_TYPE_PLACEHOLDERS: dict[str, str] = {
    "vector": "(0 0 0)",
    "tensor": "(0 0 0 0 0 0 0 0 0)",
    "dimensionSet": "[0 0 0 0 0 0 0]",
    "dimensionedScalar": "name [0 0 0 0 0 0 0] 0.0",
    "dimensionedVector": "name [0 0 0 0 0 0 0] (0 0 0)",
    "scalar": "0.0",
    "label": "1",
    "int": "1",
    "integer": "1",
    "path": "path/to/file",
    "word": "value",
}


@dataclass(frozen=True)
class EntryHeaderInfo:
    """Structured header and context text for an entry in InsertEntryDialog."""

    title: str
    target: str
    description: str

    def context_text(self, *, target_label: str = "") -> str:
        parts: list[str] = []
        if self.target:
            parts.append(f"{target_label}: {self.target}" if target_label else self.target)
        if self.description:
            parts.append(self.description)
        return " · ".join(parts)


def build_entry_header(entry: dict, *, edition: str, release: str,
                       target_file: str = "") -> EntryHeaderInfo:
    """Build title, target file, and description without inventing missing metadata."""
    key_path = str(entry.get("key_path") or "").strip()
    title = f"{key_path} ({edition} {release})".strip()
    raw_target = (target_file or entry.get("target_file") or "").strip()
    target = "" if raw_target == "*" else raw_target
    description = str(entry.get("summary") or entry.get("description") or "").strip()
    return EntryHeaderInfo(title=title, target=target, description=description)


def format_spec_hint(spec: dict, *, required_text: str = "required",
                     optional_text: str = "optional", default_label: str = "default",
                     units_label: str = "units") -> str:
    """Format a concise human-readable hint from documented spec fields only."""
    value_type = str(spec.get("value_type") or "word").strip()
    parts = [value_type, required_text if spec.get("required") else optional_text]
    units = spec.get("units")
    if units is not None and str(units).strip():
        parts.append(f"{units_label}: {str(units).strip()}")
    dimensions = spec.get("dimensions")
    if dimensions is not None and str(dimensions).strip():
        parts.append(str(dimensions).strip())
    default_value = spec.get("default_value")
    if default_value is not None and str(default_value).strip() != "":
        parts.append(f"{default_label}: {str(default_value).strip()}")
    return " · ".join(parts)


def placeholder_for_type(value_type: str, spec: dict | None = None) -> str:
    """Return a non-intrusive format hint for TextCtrl.SetHint (never sets a value)."""
    if spec is not None:
        default_value = spec.get("default_value")
        if default_value is not None and str(default_value).strip() != "":
            return str(default_value).strip()
    return _TYPE_PLACEHOLDERS.get(str(value_type or "").strip(), "")


def default_choice_index(choices: list[str] | tuple[str, ...], spec: dict) -> int | None:
    """Return the index of spec['default_value'] in choices, or None if undocumented."""
    if not choices:
        return None
    default_value = spec.get("default_value")
    if default_value is None:
        return None
    target = str(default_value)
    for idx, choice in enumerate(choices):
        if str(choice) == target:
            return idx
    return None


def spec_tooltip(spec: dict, *, hint: str = "") -> str:
    """Combine documented parameter description/summary with its formatted hint."""
    desc = str(spec.get("description") or spec.get("summary") or "").strip()
    hint_text = hint.strip()
    if desc and hint_text:
        return f"{desc}\n{hint_text}"
    return desc or hint_text


def initial_control_value(spec: dict, *, entry_kind: str):
    """Compute the initial/reset state for a parameter control from documented spec only."""
    value_type = spec.get("value_type", "word")
    choices = spec.get("choices") or []
    if value_type == "switch" and entry_kind == "keyword":
        return 0
    if value_type == "switch":
        return False
    if choices:
        return default_choice_index(choices, spec)
    default_value = spec.get("default_value")
    return str(default_value) if default_value is not None else ""


def can_copy_preview(rendered: str, validation_error: str) -> bool:
    """Preview can be copied only when valid and non-empty."""
    return not validation_error and bool(rendered and rendered.strip())


def is_custom_choice_value(value: str, spec: dict) -> bool:
    """Return True when spec defines stock choices and value is a non-empty value outside them."""
    choices = spec.get("choices") or []
    return bool(choices) and bool(value) and value not in choices


def format_custom_dictionary_entry(
    key_path: str,
    value: str,
    *,
    value_type: str = "word",
) -> str:
    """Validate and format a dictionary entry when the user enters a custom value outside choices."""
    safe_key = validate_word(str(key_path), label="key_path")
    if ".." in safe_key:
        raise ValidationError(f"key_path must not contain path traversal ('..'): {key_path!r}")
    safe_value = validate_value(str(value), value_type, choices=None, label=safe_key)
    if value_type != "path" and ".." in safe_value:
        raise ValidationError(f"{safe_key} must not contain path traversal ('..'): {value!r}")
    width = max(16, len(safe_key) + 2)
    return f"{safe_key:<{width}}{safe_value};\n"


def validate_custom_cli_args(raw_args: str, *, label: str = "custom_args") -> str:
    """Validate optional space-separated CLI flags/arguments safely."""
    if not isinstance(raw_args, str):
        raise ValidationError(f"{label} must be a string")
    if not raw_args:
        return ""
    reject_unsafe_text(raw_args, label)
    stripped = raw_args.strip()
    if not stripped:
        return ""
    tokens: list[str] = []
    for token in stripped.split():
        if ".." in token:
            raise ValidationError(f"{label} must not contain path traversal ('..'): {token!r}")
        tokens.append(validate_cli_token(token, label=label))
    return " ".join(tokens)


def format_custom_cli_command(key_path: str, raw_args: str = "") -> str:
    """Render a solver/utility command with optional validated custom CLI arguments."""
    safe_cmd = validate_word(str(key_path), label="command")
    safe_args = validate_custom_cli_args(raw_args)
    if safe_args:
        return f"{safe_cmd} {safe_args}\n"
    return f"{safe_cmd}\n"


def format_custom_cli_options(key_path: str, options: dict[str, str | None]) -> str:
    """Render a CLI command with validated options when a custom choice value is used."""
    tokens = [validate_word(str(key_path), label="command")]
    for flag, value in options.items():
        tokens.append(validate_cli_token(flag, label="option"))
        if value is not None:
            if ".." in value:
                raise ValidationError(f"{flag} must not contain path traversal ('..'): {value!r}")
            tokens.append(validate_cli_token(value, label=flag))
    return " ".join(shlex.quote(token) for token in tokens) + "\n"


__all__ = [
    "EntryHeaderInfo",
    "build_entry_header",
    "can_copy_preview",
    "default_choice_index",
    "format_custom_cli_command",
    "format_custom_cli_options",
    "format_custom_dictionary_entry",
    "format_spec_hint",
    "initial_control_value",
    "is_custom_choice_value",
    "placeholder_for_type",
    "spec_tooltip",
    "validate_custom_cli_args",
]
