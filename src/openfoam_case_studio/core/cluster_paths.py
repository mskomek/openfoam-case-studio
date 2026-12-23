"""HC3: cluster-safe relative path checks for OpenFOAM case content."""

from __future__ import annotations

import re
from pathlib import Path

_INCLUDE = re.compile(r"(?m)^\s*#include(?:Func|Etc)?\s+[\"<]([^\">]+)[\">]")
_DRIVE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]")
_BACKSLASH = re.compile(r"\\[A-Za-z0-9_.+-]")


def path_warnings(text: str) -> list[str]:
    """Flag local Windows paths and unsafe referenced file names (HC3)."""
    warnings: list[str] = []
    code_lines = [line for line in text.splitlines()
                  if not line.lstrip().startswith(("//", "# "))]
    body = "\n".join(code_lines)
    if _DRIVE.search(body) or _BACKSLASH.search(body):
        warnings.append("Local Windows drive or backslash path in case content; use case-relative paths.")
    for match in _INCLUDE.finditer(text):
        raw = match.group(1)
        if raw.startswith("/") or _DRIVE.search(raw) or "\\" in raw or ".." in Path(raw).parts:
            warnings.append(f"Include path escapes or is absolute: {raw}")
        if any(char.isspace() or ord(char) > 127 for char in raw):
            warnings.append(f"Referenced file has spaces or non-ASCII characters: {raw}")
    return list(dict.fromkeys(warnings))


__all__ = ["path_warnings"]
