"""Bounded, local-only case file access and atomic writes."""

from __future__ import annotations

import contextlib
import hashlib
import os
import tempfile
from pathlib import Path, PurePosixPath

from .text_encoding import TextInfo, decode_bytes, encode_text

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


def read_text_info(path: str | Path) -> TextInfo:
    """Read a dictionary and report its encoding, EOL style and read-only status."""
    file_path = Path(path)
    if file_path.is_symlink():
        raise ValueError("symbolic links are not read by the standalone case scanner")
    data = file_path.read_bytes()
    if len(data) > MAX_DICTIONARY_BYTES:
        raise ValueError(f"dictionary exceeds {MAX_DICTIONARY_BYTES} bytes")
    return decode_bytes(data)


def read_dictionary(path: str | Path) -> str:
    info = read_text_info(path)
    if info.read_only:
        raise ValueError(info.reason or "dictionary cannot be decoded safely")
    return info.text


def _atomic_write_bytes(target: Path, content: bytes) -> None:
    """Write via a sibling temp file and replace; never leave a half-written target."""
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp",
                                     dir=str(target.parent))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temp_name)
        raise


def _check_existing(target: Path, overwrite: bool, expected_sha256: str | None) -> None:
    if target.is_symlink():
        raise ValueError("symbolic link targets are not written")
    if not target.exists():
        return
    if not overwrite:
        raise FileExistsError(target)
    if expected_sha256 is not None:
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual != expected_sha256:
            raise ValueError("case file changed since its preview was built")


def _check_size(content: bytes) -> None:
    if len(content) > MAX_DICTIONARY_BYTES:
        raise ValueError(f"dictionary exceeds {MAX_DICTIONARY_BYTES} bytes")


def atomic_write_bytes(path: str | Path, content: bytes, *, overwrite: bool = True,
                       expected_sha256: str | None = None) -> Path:
    """Atomically write bytes to an explicit local path, refusing symlinks."""
    file_path = Path(path).resolve(strict=False)
    _check_existing(file_path, overwrite, expected_sha256)
    _check_size(content)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_bytes(file_path, content)
    return file_path


def atomic_write_text(path: str | Path, content: str, *, overwrite: bool = True,
                      expected_sha256: str | None = None,
                      encoding: str = "utf-8", eol: str = "LF") -> Path:
    """Atomically write encoded text to an explicit local path, refusing symlinks."""
    data = encode_text(content, encoding, eol)
    return atomic_write_bytes(path, data, overwrite=overwrite,
                              expected_sha256=expected_sha256)


def write_case_file(root: str | Path, relative: str, content: bytes, *, overwrite: bool = False,
                    expected_sha256: str | None = None) -> Path:
    base = Path(root).resolve(strict=True)
    relative_path = safe_relative_path(relative)
    current = base
    for part in relative_path.parts[:-1]:
        current = current / part
        if current.is_symlink():
            raise ValueError("symbolic link directories are not written")
    target = (base / relative_path).resolve(strict=False)
    try:
        target.relative_to(base)
    except ValueError as exc:
        raise ValueError("target escapes the selected case directory") from exc
    _check_existing(target, overwrite, expected_sha256)
    _check_size(content)
    target.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_bytes(target, content)
    return target
