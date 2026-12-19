"""Bounded, local-only case file access helpers."""

from __future__ import annotations

import os
import hashlib
from pathlib import Path, PurePosixPath

MAX_DICTIONARY_BYTES = 2 * 1024 * 1024
MAX_CASE_FILES = 2000
SKIP_DIRS = frozenset({".git", ".venv", "venv", "__pycache__", "processor0"})


def safe_relative_path(value: str) -> Path:
    normalized = value.replace("\\", "/")
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or not pure.parts or any(part in {"", ".", ".."} for part in pure.parts):
        raise ValueError("case path must stay inside the selected case directory")
    if pure.parts[0].endswith(":"):
        raise ValueError("drive-qualified paths are not allowed")
    return Path(*pure.parts)


def discover_case_files(root: str | Path, *, limit: int = MAX_CASE_FILES) -> list[Path]:
    base = Path(root).resolve(strict=True)
    found: list[Path] = []
    for current, dirs, names in os.walk(base, followlinks=False):
        here = Path(current)
        dirs[:] = [name for name in dirs if name not in SKIP_DIRS and not (here / name).is_symlink()]
        for name in sorted(names):
            path = here / name
            if path.is_symlink() or not path.is_file():
                continue
            try:
                path.resolve(strict=True).relative_to(base)
            except (OSError, ValueError):
                continue
            found.append(path)
            if len(found) >= limit:
                return found
    return found


def read_dictionary(path: str | Path) -> str:
    file_path = Path(path)
    if file_path.is_symlink():
        raise ValueError("symbolic links are not read by the standalone case scanner")
    data = file_path.read_bytes()
    if len(data) > MAX_DICTIONARY_BYTES:
        raise ValueError(f"dictionary exceeds {MAX_DICTIONARY_BYTES} bytes")
    return data.decode("utf-8-sig", errors="replace")


def write_case_file(root: str | Path, relative: str, content: bytes, *, overwrite: bool = False,
                    expected_sha256: str | None = None) -> Path:
    base = Path(root).resolve(strict=True)
    target = (base / safe_relative_path(relative)).resolve(strict=False)
    try:
        target.relative_to(base)
    except ValueError as exc:
        raise ValueError("target escapes the selected case directory") from exc
    if target.is_symlink():
        raise ValueError("symbolic link targets are not written")
    if target.exists():
        if not overwrite:
            raise FileExistsError(target)
        if expected_sha256 is not None:
            actual = hashlib.sha256(target.read_bytes()).hexdigest()
            if actual != expected_sha256:
                raise ValueError("case file changed since its preview was built")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return target

