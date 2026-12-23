"""Evidence-gated offline Allrun fragment rendering (wx-free)."""

from __future__ import annotations

from typing import Any

from ..registry import Registry
from .cli import render_cli_command
from .dictionary import MissingEvidenceError, RenderResult


def render_allrun_fragment(edition: str, release: str, steps: list[dict[str, Any]],
                           registry: Registry, *, case_path: str | None = None) -> RenderResult:
    """Render one shell-safe command line per evidenced Allrun step.

    Each step is a mapping with 'command' and optional 'options' mapping. No
    shebang, redirection or shell control flow is invented: only documented
    commands and their documented options appear in the output.
    """
    if not isinstance(steps, list) or not steps:
        raise MissingEvidenceError("at least one Allrun step is required")
    lines: list[str] = []
    provenance: list[dict[str, Any]] = []
    entry_ids: list[str] = []
    for step in steps:
        if not isinstance(step, dict) or "command" not in step:
            raise MissingEvidenceError("each Allrun step must declare a command")
        if not set(step) <= {"command", "options"}:
            raise MissingEvidenceError("Allrun step has unsupported fields")
        rendered = render_cli_command(
            edition, release, str(step["command"]), registry,
            options=step.get("options"),
            case_path=case_path,
        )
        lines.append(rendered.text)
        provenance.extend(rendered.provenance)
        for entry_id in rendered.entry_ids:
            if entry_id not in entry_ids:
                entry_ids.append(entry_id)
    seen: set[tuple[Any, ...]] = set()
    unique_provenance: list[dict[str, Any]] = []
    for item in provenance:
        key = tuple(sorted(item.items()))
        if key not in seen:
            seen.add(key)
            unique_provenance.append(item)
    return RenderResult("\n".join(lines) + "\n", tuple(unique_provenance), tuple(entry_ids))
