"""Safe creation of new OpenFOAM dictionaries and empty case scaffolds."""

from __future__ import annotations

import re
from pathlib import Path

from .case_io import write_case_file

# Header fields match the repository's v2312 fixtures and the OpenFOAM file-format
# documentation: version 2.0, ascii encoding, class dictionary, object file name.
FOAM_HEADER_VERSION = "2.0"
FOAM_HEADER_FORMAT = "ascii"
FOAM_HEADER_CLASS = "dictionary"
CASE_DIRS = ("0", "constant", "system")
CASE_CONTROL_DICT = "system/controlDict"
_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.+-]*$")
_RESERVED_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL"} | {f"COM{n}" for n in range(1, 10)}
    | {f"LPT{n}" for n in range(1, 10)})


def safe_document_name(name: str) -> str:
    """Validate a single dictionary or case name; never allow path separators."""
    candidate = name.strip()
    if (not candidate or len(candidate) > 80 or not _NAME_PATTERN.fullmatch(candidate)
            or candidate.split(".")[0].upper() in _RESERVED_NAMES):
        raise ValueError("invalid document name")
    return candidate


def foam_file_header(object_name: str) -> str:
    validated = safe_document_name(object_name)
    return "\n".join((
        "FoamFile",
        "{",
        f"    version {FOAM_HEADER_VERSION};",
        f"    format {FOAM_HEADER_FORMAT};",
        f"    class {FOAM_HEADER_CLASS};",
        f"    object {validated};",
        "}",
    ))


def new_dictionary_text(object_name: str) -> str:
    """A header-only dictionary; no solver, physics, or keyword defaults are invented."""
    return foam_file_header(object_name) + "\n"


def create_dictionary(parent: str | Path, name: str) -> Path:
    validated = safe_document_name(name)
    return write_case_file(parent, validated, new_dictionary_text(validated).encode("utf-8"),
                           overwrite=False)


def create_case(parent: str | Path, name: str) -> Path:
    """Create a new case scaffold with 0/, constant/, system/ and a header-only controlDict."""
    validated = safe_document_name(name)
    base = Path(parent).resolve(strict=True)
    case_dir = base / validated
    if case_dir.exists() or case_dir.is_symlink():
        raise FileExistsError(case_dir)
    case_dir.mkdir()
    for folder in CASE_DIRS:
        (case_dir / folder).mkdir()
    write_case_file(case_dir, CASE_CONTROL_DICT,
                    new_dictionary_text("controlDict").encode("utf-8"), overwrite=False)
    return case_dir
