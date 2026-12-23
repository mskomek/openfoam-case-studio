"""Offline OpenFOAM Registry v2 (edition/release isolated packs)."""

from .migration import migrate_legacy_catalog, migrate_legacy_file
from .pack import ChecksumError, EditionMismatchError, Pack, Registry, load_registry, verify_pack
from .schema import RegistryError, SchemaError, validate_entry, validate_manifest, validate_source

__all__ = [
    "ChecksumError",
    "EditionMismatchError",
    "Pack",
    "Registry",
    "RegistryError",
    "SchemaError",
    "load_registry",
    "migrate_legacy_catalog",
    "migrate_legacy_file",
    "validate_entry",
    "validate_manifest",
    "validate_source",
    "verify_pack",
]
