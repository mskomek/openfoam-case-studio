"""Strict token and value validation for offline dictionary/CLI rendering."""

from __future__ import annotations

import math
import re

_WORD = re.compile(r"^[A-Za-z_][A-Za-z0-9_.+-]*$")
_SCALAR = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
_LABEL = re.compile(r"^[+-]?\d+$")
_CLI_TOKEN = re.compile(r"^[A-Za-z0-9_@%+=:,./-]+$")
_PATH = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./+-]*$")
_DIMENSION = re.compile(r"^[+-]?\d+$")
_DIMENSION_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SWITCHES = frozenset({"yes", "no", "true", "false", "on", "off"})
_MAX_LENGTH = 256


class ValidationError(ValueError):
    """A value fails token safety or type validation."""


def reject_unsafe_text(value: str, label: str = "value") -> str:
    if not isinstance(value, str) or not value:
        raise ValidationError(f"{label} must be a non-empty string")
    if len(value) > _MAX_LENGTH:
        raise ValidationError(f"{label} exceeds {_MAX_LENGTH} characters")
    for char in value:
        if ord(char) < 0x20 or ord(char) == 0x7F:
            raise ValidationError(f"{label} contains a control character")
    return value


def validate_word(value: str, *, label: str = "word") -> str:
    reject_unsafe_text(value, label)
    if not _WORD.fullmatch(value):
        raise ValidationError(f"{label} is not a safe OpenFOAM word: {value!r}")
    return value


def validate_scalar(value: str, *, positive: bool = False, label: str = "scalar") -> str:
    reject_unsafe_text(value, label)
    if not _SCALAR.fullmatch(value) or not math.isfinite(float(value)):
        raise ValidationError(f"{label} is not a finite scalar: {value!r}")
    if positive and float(value) <= 0:
        raise ValidationError(f"{label} must be positive: {value!r}")
    return value


def validate_label(value: str, *, positive: bool = False, label: str = "label") -> str:
    reject_unsafe_text(value, label)
    if not _LABEL.fullmatch(value) or abs(int(value)) > 2**63 - 1:
        raise ValidationError(f"{label} is not a 64-bit integer: {value!r}")
    if positive and int(value) <= 0:
        raise ValidationError(f"{label} must be positive: {value!r}")
    return value


def validate_switch(value: str, *, label: str = "switch") -> str:
    reject_unsafe_text(value, label)
    if value not in _SWITCHES:
        raise ValidationError(f"{label} is not a switch: {value!r}")
    return value


def validate_dimensions(value: str, *, label: str = "dimensionSet") -> str:
    reject_unsafe_text(value, label)
    if not (value.startswith("[") and value.endswith("]")):
        raise ValidationError(f"{label} must be enclosed in square brackets")
    parts = value[1:-1].split()
    if len(parts) != 7 or not all(_DIMENSION.fullmatch(part) for part in parts):
        raise ValidationError(f"{label} must hold 7 integer base exponents")
    return "[" + " ".join(parts) + "]"


def _vector(value: str, count: int, label: str) -> str:
    reject_unsafe_text(value, label)
    if not (value.startswith("(") and value.endswith(")")):
        raise ValidationError(f"{label} must be enclosed in round brackets")
    parts = value[1:-1].split()
    if len(parts) != count:
        raise ValidationError(f"{label} requires {count} scalars")
    return "(" + " ".join(validate_scalar(part, label=label) for part in parts) + ")"


def validate_path(value: str, *, label: str = "path") -> str:
    reject_unsafe_text(value, label)
    if value.startswith(("/", "\\")) or ":" in value or ".." in value.split("/"):
        raise ValidationError(f"{label} must be a relative path without traversal: {value!r}")
    if "\\" in value or not _PATH.fullmatch(value) or value.endswith("/"):
        raise ValidationError(f"{label} contains unsafe path characters: {value!r}")
    if any(segment in ("", ".") for segment in value.split("/")):
        raise ValidationError(f"{label} has an empty or dot segment: {value!r}")
    return value


def validate_cli_token(value: str, *, label: str = "argument") -> str:
    reject_unsafe_text(value, label)
    if not _CLI_TOKEN.fullmatch(value):
        raise ValidationError(f"{label} contains shell-unsafe characters: {value!r}")
    return value


def validate_value(value: str, value_type: str, *, choices: list[str] | None = None,
                   label: str = "value") -> str:
    """Validate a render value and return its canonical dictionary/CLI text."""
    if value_type == "word":
        result = validate_word(str(value), label=label)
    elif value_type == "path":
        result = validate_path(str(value), label=label)
    elif value_type == "scalar":
        result = validate_scalar(str(value), label=label)
    elif value_type == "label":
        result = validate_label(str(value), label=label)
    elif value_type == "switch":
        result = validate_switch(str(value), label=label)
    elif value_type == "dimensionSet":
        result = validate_dimensions(str(value), label=label)
    elif value_type == "vector":
        result = _vector(str(value), 3, label)
    elif value_type == "tensor":
        result = _vector(str(value), 9, label)
    elif value_type == "dimensionedScalar":
        parts = str(value).split()
        if len(parts) != 3 or parts[0] != validate_word(parts[0], label=label):
            raise ValidationError(f"{label} must be '<name> [exponents] <scalar>'")
        result = f"{parts[0]} {validate_dimensions(parts[1], label=label)} " \
                 f"{validate_scalar(parts[2], label=label)}"
    elif value_type == "dimensionedVector":
        parts = str(value).split()
        if len(parts) != 3 or parts[0] != validate_word(parts[0], label=label):
            raise ValidationError(f"{label} must be '<name> [exponents] (x y z)'")
        result = f"{parts[0]} {validate_dimensions(parts[1], label=label)} " \
                 f"{_vector(parts[2], 3, label)}"
    else:
        raise ValidationError(f"unsupported render value_type: {value_type}")
    if choices and result not in choices:
        raise ValidationError(f"{label} {result!r} is not among documented choices")
    return result
