"""Encoding and line-ending detection for byte-preserving case edits (HC1/HC2)."""

from __future__ import annotations

from dataclasses import dataclass

CANDIDATE_ENCODINGS = ("utf-8-sig", "utf-8", "cp1254", "latin-1")
DISPLAY_NAMES = {"utf-8-sig": "UTF-8 BOM", "utf-8": "UTF-8",
                 "cp1254": "CP1254", "latin-1": "Latin-1"}
EOL_STYLES = ("LF", "CRLF")
CONTROL_WHITELIST = frozenset("\t\n\r\f\b")


@dataclass(frozen=True)
class TextInfo:
    """Decoded text plus the bytes-level facts needed to save without loss."""

    text: str
    encoding: str
    eol: str
    bom: bool
    read_only: bool
    reason: str = ""

    @property
    def encoding_label(self) -> str:
        return DISPLAY_NAMES.get(self.encoding, self.encoding.upper())


def detect_eol(data: bytes) -> str:
    crlf = data.count(b"\r\n")
    lone_lf = data.count(b"\n") - crlf
    return "CRLF" if crlf > 0 and crlf >= lone_lf else "LF"


def _unsafe_controls(text: str) -> bool:
    if "\0" in text or "\ufffd" in text:
        return True
    controls = sum(1 for ch in text if ord(ch) < 32 and ch not in CONTROL_WHITELIST)
    return controls > max(2, len(text) * 0.02)


def decode_bytes(data: bytes) -> TextInfo:
    """Decode strictly, preferring UTF-8 then single-byte legacy encodings."""
    bom = data.startswith(b"\xef\xbb\xbf")
    candidates = ("utf-8-sig", "utf-8", "cp1254", "latin-1")
    if not bom:
        candidates = ("utf-8", "cp1254", "latin-1")
    for codec in candidates:
        try:
            text = data.decode(codec, errors="strict")
        except UnicodeDecodeError:
            continue
        unsafe = _unsafe_controls(text)
        reason = ("File contains binary or unsafe control characters; "
                  "opened read-only to prevent data loss.") if unsafe else ""
        return TextInfo(text, codec, detect_eol(data), bom, unsafe, reason)
    return TextInfo("", "utf-8", detect_eol(data), bom, True,
                    "Encoding could not be decoded safely; opened read-only.")


def convert_eol(text: str, eol: str) -> str:
    """Normalise line endings to ``LF`` or ``CRLF``."""
    if eol not in EOL_STYLES:
        raise ValueError(f"unsupported EOL style: {eol!r}")
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalised.replace("\n", "\r\n") if eol == "CRLF" else normalised


def encode_text(text: str, encoding: str = "utf-8", eol: str = "LF") -> bytes:
    """Encode text without replacement characters, preserving the requested EOL."""
    if encoding not in DISPLAY_NAMES:
        raise ValueError(f"unsupported encoding: {encoding!r}")
    payload = convert_eol(text, eol)
    try:
        return payload.encode(encoding, errors="strict")
    except UnicodeEncodeError as exc:
        raise ValueError(
            f"character at position {exc.start} cannot be encoded as {encoding}; "
            "convert the document encoding before saving") from exc
