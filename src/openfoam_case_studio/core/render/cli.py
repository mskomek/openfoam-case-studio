"""Evidence-gated offline OpenFOAM CLI command rendering (wx-free)."""

from __future__ import annotations

import shlex
from typing import Any

from ..registry import Registry
from .dictionary import MissingEvidenceError, RenderResult, is_evidenced, provenance_for
from .safety import validate_cli_token, validate_value, validate_word


def _find_command(edition: str, release: str, command: str, registry: Registry) -> dict[str, Any]:
    name = validate_word(command, label="command")
    matches = registry.find(edition=edition, release=release, key_path=name)
    commands = [entry for entry in matches
                if entry["kind"] in {"solver", "utility"} and entry.get("command_line")]
    if not commands:
        raise MissingEvidenceError(f"no documented command-line evidence for {edition}/{release} {name}")
    entry = commands[0]
    if not is_evidenced(entry):
        raise MissingEvidenceError(f"{entry['entry_id']}: unverified command cannot be rendered")
    return entry


def render_cli_command(edition: str, release: str, command: str, registry: Registry, *,
                       options: dict[str, str | None] | None = None,
                       case_path: str | None = None) -> RenderResult:
    """Render one shell-safe command line using documented options only."""
    entry = _find_command(edition, release, command, registry)
    command_line = entry["command_line"]
    if command_line.get("arguments"):
        raise MissingEvidenceError(f"{entry['entry_id']}: positional arguments are not evidenced")
    declared = {opt["flag"]: opt for opt in command_line["options"]}
    supplied = dict(options or {})
    if case_path is not None:
        if "-case" not in declared:
            raise MissingEvidenceError(f"{entry['entry_id']}: -case option is not documented")
        if "-case" in supplied:
            raise ValueError("-case supplied twice")
        supplied["-case"] = case_path
    tokens: list[str] = [validate_word(entry["key_path"], label="command")]
    for flag, value in supplied.items():
        if flag not in declared:
            raise MissingEvidenceError(f"{entry['entry_id']}: option {flag!r} is not documented")
        opt = declared[flag]
        if opt["takes_value"]:
            if value is None or str(value) == "":
                raise ValueError(f"option {flag!r} requires a value")
            rendered = validate_value(str(value), opt["value_type"],
                                      choices=opt.get("choices") or None, label=flag)
            tokens.extend((validate_cli_token(flag, label="option"), validate_cli_token(rendered, label=flag)))
        else:
            if value is not None:
                raise ValueError(f"option {flag!r} does not take a value")
            tokens.append(validate_cli_token(flag, label="option"))
    for flag, opt in declared.items():
        if opt.get("required") and flag not in supplied:
            raise MissingEvidenceError(f"{entry['entry_id']}: required option {flag!r} is missing")
    text = " ".join(shlex.quote(token) for token in tokens)
    return RenderResult(text, provenance_for(entry, registry), (entry["entry_id"],))
