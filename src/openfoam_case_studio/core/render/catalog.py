"""Evidence-gated W10-W12 rendering of boundary conditions, functions and parallel dicts."""

from __future__ import annotations

import re
from typing import Any

from ..registry import Registry
from .dictionary import MissingEvidenceError, RenderResult, is_evidenced, provenance_for, render_dictionary
from .safety import ValidationError, reject_unsafe_text, validate_value

_WORD = re.compile(r"^[A-Za-z_][A-Za-z0-9_.+-]*$")
_QUOTED_WORD = re.compile(r'^"([A-Za-z0-9_.+-]+)"$|^([A-Za-z0-9_.+-]+)$')
_LIST_TYPES = frozenset({"list"})


def _dedupe(provenance: list[dict[str, Any]]) -> tuple[dict[str, Any], ...]:
    seen: set[tuple[Any, ...]] = set()
    unique: list[dict[str, Any]] = []
    for item in provenance:
        key = tuple(sorted(item.items()))
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return tuple(unique)


def validate_list(value: str, *, label: str = "list") -> str:
    """Validate a flat parenthesised list of words or quoted library names."""
    text = reject_unsafe_text(str(value), label)
    if not (text.startswith("(") and text.endswith(")")):
        raise ValidationError(f"{label} must be enclosed in round brackets")
    items = text[1:-1].split()
    if not items:
        raise ValidationError(f"{label} must not be empty")
    clean: list[str] = []
    for item in items:
        match = _QUOTED_WORD.fullmatch(item)
        if match is None:
            raise ValidationError(f"{label} contains an unsafe token: {item!r}")
        clean.append(f'"{match.group(1) or match.group(2)}"' if item.startswith('"') else item)
    return "(" + " ".join(clean) + ")"


def _render_value(value: str, param: dict[str, Any], label: str) -> str:
    value_type = param["value_type"]
    if value_type in _LIST_TYPES:
        rendered = validate_list(value, label=label)
        choices = param.get("choices") or None
        if choices and rendered not in choices:
            raise ValidationError(f"{label} {rendered!r} is not among documented choices")
        return rendered
    text = str(value)
    uniform = ""
    if value_type in {"scalar", "vector"} and text.startswith("uniform "):
        uniform = "uniform "
        text = text[len("uniform "):]
    return uniform + validate_value(text, value_type,
                                    choices=param.get("choices") or None, label=label)


def render_subdict(edition: str, release: str, kind: str, name: str,
                   values: dict[str, str], registry: Registry, *,
                   block_name: str | None = None, indent: str = "    ") -> RenderResult:
    """Render one evidenced boundaryCondition or functionObject sub-dictionary."""
    if kind not in {"boundaryCondition", "functionObject"}:
        raise MissingEvidenceError(f"unsupported subdict kind: {kind}")
    entry = registry.require(f"{edition}.{release}.{kind}.{name}", edition=edition, release=release)
    if not is_evidenced(entry):
        raise MissingEvidenceError(f"{entry['entry_id']}: unverified entry cannot be rendered")
    params = {param["name"]: param for param in entry["parameters"]}
    unknown = sorted(set(values) - set(params))
    if unknown:
        raise MissingEvidenceError(f"{entry['entry_id']}: no evidence for key(s): {', '.join(unknown)}")
    lines = [f"{indent}{block_name or name}", f"{indent}{{"]
    provenance = list(provenance_for(entry, registry))
    chosen: list[str] = []
    for param_name, param in params.items():
        text: str | None = None
        if param_name in values:
            text = _render_value(values[param_name], param, f"{name}.{param_name}")
        elif param.get("required"):
            if param["default_status"] == "documented" and param["default_value"] is not None:
                text = _render_value(str(param["default_value"]), param, f"{name}.{param_name}")
            else:
                raise MissingEvidenceError(
                    f"{entry['entry_id']}: required key '{param_name}' has no value")
        if text is not None:
            lines.append(f"{indent}    {param_name:<18}{text};")
            chosen.append(param_name)
    if "type" not in chosen:
        raise MissingEvidenceError(f"{entry['entry_id']}: no evidenced type entry")
    lines.append(f"{indent}}}")
    return RenderResult("\n".join(lines) + "\n", _dedupe(provenance), (entry["entry_id"],))


def render_boundary_condition(edition: str, release: str, bc_type: str,
                              registry: Registry, *, patch: str = "patch",
                              values: dict[str, str] | None = None) -> RenderResult:
    """Render a patch boundaryField entry from documented BC parameters."""
    if not _WORD.fullmatch(patch):
        raise ValidationError("patch name is not a safe OpenFOAM word")
    supplied = {"type": bc_type, **(values or {})}
    return render_subdict(edition, release, "boundaryCondition", bc_type, supplied,
                          registry, block_name=patch)


def render_function_object(edition: str, release: str, fo_type: str,
                           registry: Registry, *, name: str = "functionObject1",
                           values: dict[str, str] | None = None) -> RenderResult:
    """Render a functionObject sub-dictionary for system/functions."""
    if not _WORD.fullmatch(name):
        raise ValidationError("function object name is not a safe OpenFOAM word")
    supplied = {"type": fo_type, **(values or {})}
    return render_subdict(edition, release, "functionObject", fo_type, supplied,
                          registry, block_name=name)


def render_decompose_par_dict(edition: str, release: str, *, ranks: int,
                              method: str = "scotch", registry: Registry,
                              include_header: bool = False) -> RenderResult:
    """Render a validated system/decomposeParDict with matching subdomain count."""
    if not isinstance(ranks, int) or isinstance(ranks, bool) or ranks < 1 or ranks > 512:
        raise ValidationError("ranks must be an integer between 1 and 512")
    result = render_dictionary(edition, release, "system/decomposeParDict",
                               {"numberOfSubdomains": str(ranks), "method": method},
                               registry, include_header=include_header,
                               object_name="decomposeParDict")
    body = result.text
    provenance = list(result.provenance)
    entry_ids = list(result.entry_ids)
    if method in {"simple", "hierarchical"}:
        body += "\ncoeffs\n{\n    n   (" + f"{ranks} 1 1" + ");\n}\n"
        method_entry = registry.find(edition=edition, release=release, kind="keyword",
                                     target_file="system/decomposeParDict", key_path="method")
        provenance.extend(provenance_for(method_entry[0], registry))
    return RenderResult(body, _dedupe(provenance), tuple(entry_ids))


def render_function_include(edition: str, *, functions_file: str = "functions") -> str:
    """Return the edition-appropriate controlDict include for runtime functions."""
    if not _WORD.fullmatch(functions_file):
        raise ValidationError("functions include name is not a safe OpenFOAM word")
    return f'#include "{functions_file}"\n' if edition == "esi" else "#includeFunc "


__all__ = [
    "MissingEvidenceError",
    "ValidationError",
    "render_boundary_condition",
    "render_decompose_par_dict",
    "render_function_include",
    "render_function_object",
    "render_subdict",
    "validate_list",
]
