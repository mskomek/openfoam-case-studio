"""Pure Python OpenFOAM dictionary parser and byte-safe patch primitives."""

from __future__ import annotations

from .boundary import FIELD_DIMS, allowed_bc
from .case_scan import CaseScan, classify_case_path, scan_case
from .lexer import EXEC_DIRECTIVES, LexToken, contains_executable_directive, lex
from .parser import ParseIssue, ParsedDictionary, parse_text
from .physics import required_fields_for
from .safe_patch import byte_identity_ok, sha256_bytes, single_token_patch

__all__ = [
    "CaseScan", "EXEC_DIRECTIVES", "FIELD_DIMS", "LexToken", "ParseIssue",
    "ParsedDictionary", "allowed_bc", "byte_identity_ok", "classify_case_path",
    "contains_executable_directive", "lex", "parse_text", "required_fields_for",
    "scan_case", "sha256_bytes", "single_token_patch",
]

