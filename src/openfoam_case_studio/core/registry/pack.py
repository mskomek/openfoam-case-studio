"""SHA-256 verified offline Registry v2 pack loader and isolated lookup."""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .schema import EDITIONS, SchemaError, validate_entry, validate_manifest

DEFAULT_PACKS = Path(__file__).resolve().parents[2] / "data" / "packs"


class ChecksumError(ValueError):
    """A pack file is missing, unexpected or fails its SHA-256 manifest check."""


class EditionMismatchError(ValueError):
    """An entry from one distribution/release was requested under another."""


@dataclass(frozen=True)
class Pack:
    edition: str
    release: str
    entries: tuple[dict[str, Any], ...]
    sources: dict[str, dict[str, Any]]
    root: Path

    @property
    def pack_id(self) -> str:
        return f"{self.edition}.{self.release}"


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SchemaError(f"cannot read {path}: {exc}") from exc


def verify_pack(pack_dir: str | Path) -> Pack:
    """Verify manifest checksums and validate every entry before exposing a pack."""
    root = Path(pack_dir)
    manifest = validate_manifest(_read_json(root / "manifest.json"))
    data = manifest["manifest"]
    declared = data["files"]
    actual = {path.name: path for path in root.iterdir() if path.name != "manifest.json"}
    if set(declared) != set(actual):
        raise ChecksumError(f"{root}: declared and present file sets differ")
    for name, expected in declared.items():
        digest = _sha256_file(actual[name])
        if not hmac.compare_digest(digest, expected):
            raise ChecksumError(f"{root / name}: SHA-256 mismatch")
    raw_entries = _read_json(actual["entries.json"])
    if not isinstance(raw_entries, list):
        raise SchemaError("entries.json must contain a list of entries")
    entries = [validate_entry(entry, edition=data["edition"], release=data["release"],
                              manifest_sources=manifest["sources"]) for entry in raw_entries]
    ids = [entry["entry_id"] for entry in entries]
    if len(ids) != len(set(ids)):
        raise SchemaError("duplicate entry_id in pack")
    if len(entries) != data["entry_count"]:
        raise SchemaError("manifest.entry_count does not match entries.json")
    sources = dict(manifest["sources"])
    for entry in entries:
        for src in entry["sources"]:
            if src["source_id"] not in sources:
                raise SchemaError(f"entry {entry['entry_id']} has an unregistered source")
    return Pack(data["edition"], data["release"], tuple(entries), sources, root)


class Registry:
    """Collection of verified packs with strict edition/release isolation."""

    def __init__(self, packs: list[Pack] | None = None) -> None:
        self._packs: dict[tuple[str, str], Pack] = {}
        self._by_id: dict[str, dict[str, Any]] = {}
        for pack in packs or []:
            key = (pack.edition, pack.release)
            if key in self._packs:
                raise SchemaError(f"duplicate pack {key}")
            self._packs[key] = pack
            for entry in pack.entries:
                self._by_id[entry["entry_id"]] = entry

    @property
    def packs(self) -> tuple[Pack, ...]:
        return tuple(self._packs.values())

    def get(self, entry_id: str, *, edition: str | None = None,
            release: str | None = None) -> dict[str, Any] | None:
        entry = self._by_id.get(entry_id)
        if entry is None:
            return None
        if edition is not None and entry["edition"] != edition:
            return None
        if release is not None and entry["release"] != release:
            return None
        return entry

    def require(self, entry_id: str, *, edition: str, release: str) -> dict[str, Any]:
        entry = self._by_id.get(entry_id)
        if entry is None:
            raise SchemaError(f"unknown entry_id: {entry_id}")
        if entry["edition"] != edition or entry["release"] != release:
            raise EditionMismatchError(
                f"{entry_id} belongs to {entry['edition']}/{entry['release']}, "
                f"not {edition}/{release}")
        return entry

    def find(self, *, edition: str, release: str, kind: str | None = None,
             target_file: str | None = None, key_path: str | None = None) -> list[dict[str, Any]]:
        pack = self._packs.get((edition, release))
        if pack is None:
            return []
        return [entry for entry in pack.entries
                if (kind is None or entry["kind"] == kind)
                and (target_file is None or entry["target_file"] == target_file)
                and (key_path is None or entry["key_path"] == key_path)]

    def sources(self, *, edition: str, release: str) -> dict[str, dict[str, Any]]:
        pack = self._packs.get((edition, release))
        return dict(pack.sources) if pack else {}


def load_registry(root: str | Path | None = None) -> Registry:
    """Load and verify every pack under data/packs/<edition>/<release>/."""
    base = Path(root) if root is not None else DEFAULT_PACKS
    if not base.is_dir():
        raise SchemaError(f"pack root does not exist: {base}")
    packs: list[Pack] = []
    for edition in sorted(EDITIONS):
        edition_dir = base / edition
        if not edition_dir.is_dir():
            continue
        for release_dir in sorted(path for path in edition_dir.iterdir() if path.is_dir()):
            packs.append(verify_pack(release_dir))
    return Registry(packs)
