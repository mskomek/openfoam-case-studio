from __future__ import annotations

import pytest

from openfoam_case_studio.core import case_io, lint
from openfoam_case_studio.core.openfoam_core import FIELD_DIMS
from openfoam_case_studio.core.text_encoding import (
    convert_eol, decode_bytes, detect_eol, encode_text,
)


@pytest.mark.parametrize("encoding,text", [
    ("utf-8", "FoamFile\n{\n    object sıcaklık;\n}\n"),
    ("utf-8-sig", "FoamFile\n{\n    object sıcaklık;\n}\n"),
    ("cp1254", "FoamFile\n{\n    // sıcaklık ölçümü\n    object ızgara;\n}\n"),
    ("latin-1", "FoamFile\n{\n    // café température\n    object maillage;\n}\n"),
])
def test_encoding_roundtrip_without_replacement_chars(tmp_path, encoding, text):
    raw = text.encode(encoding)
    detected = "cp1254" if encoding == "latin-1" else encoding
    info = decode_bytes(raw)
    assert info.encoding == detected
    assert not info.read_only
    assert "\ufffd" not in info.text
    assert info.text == text
    path = tmp_path / "controlDict"
    path.write_bytes(raw)
    loaded = case_io.read_text_info(path)
    assert loaded.text == text and loaded.encoding == detected
    edited = loaded.text + "// yorum\n"
    result = case_io.atomic_write_text(path, edited, encoding=loaded.encoding,
                                       eol=loaded.eol)
    assert result.read_bytes().endswith("// yorum\n".encode("utf-8" if encoding == "utf-8-sig" else encoding))
    if encoding == "utf-8-sig":
        assert result.read_bytes().startswith(b"\xef\xbb\xbf")
    assert b"\xef\xbf\xbd" not in result.read_bytes()


def test_cp1254_save_preserves_turkish_bytes(tmp_path):
    original = "FoamFile\n{\n    // sıcaklık\n}\n".encode("cp1254")
    path = tmp_path / "0.T"
    path.write_bytes(original)
    info = case_io.read_text_info(path)
    assert info.encoding == "cp1254"
    case_io.atomic_write_text(path, info.text + "// güncellendi\n",
                              encoding=info.encoding, eol=info.eol)
    saved = path.read_bytes()
    assert saved.startswith(original)
    assert "güncellendi".encode("cp1254") in saved
    assert b"\xef\xbf\xbd" not in saved


def test_unsafe_binary_content_opens_read_only(tmp_path):
    raw = b"FoamFile\n{\n}\n\x00\x01\x02\x03"
    info = decode_bytes(raw)
    assert info.read_only and info.reason
    path = tmp_path / "brokenDict"
    path.write_bytes(raw)
    with pytest.raises(ValueError, match="cannot be decoded safely|binary"):
        case_io.read_dictionary(path)
    assert case_io.read_text_info(path).read_only


@pytest.mark.parametrize("raw,eol", [
    (b"a\nb\n", "LF"),
    (b"a\r\nb\r\n", "CRLF"),
    (b"a\r\nb\nc\r\n", "CRLF"),
    (b"no newlines", "LF"),
])
def test_eol_detection_and_conversion(raw, eol):
    assert detect_eol(raw) == eol
    assert detect_eol(encode_text(raw.decode("latin-1"), "latin-1", "LF")) == "LF"
    if b"\n" in raw:
        assert detect_eol(encode_text(raw.decode("latin-1"), "latin-1", "CRLF")) == "CRLF"


def test_lf_file_stays_lf_after_save(tmp_path):
    path = tmp_path / "controlDict"
    path.write_bytes(b"application simpleFoam;\nendTime 100;\n")
    info = case_io.read_text_info(path)
    assert info.eol == "LF"
    case_io.atomic_write_text(path, info.text + "deltaT 1;\n",
                              encoding=info.encoding, eol=info.eol)
    assert b"\r\n" not in path.read_bytes()
    convert_eol(info.text + "deltaT 1;\n", "CRLF")
    assert case_io.atomic_write_text(path, info.text, encoding=info.encoding,
                                     eol="CRLF").read_bytes().count(b"\r\n") == 2


def test_encoding_conversion_rejects_unrepresentable_chars():
    with pytest.raises(ValueError, match="cannot be encoded"):
        encode_text("object sıcaklık;\n", "latin-1", "LF")


@pytest.mark.parametrize("field,reference", sorted(FIELD_DIMS.items()))
def test_dimension_comparison_accepts_equivalent_spacing(field, reference):
    for variant in (reference, reference.replace("[", "[ ").replace("]", " ]"),
                    f"{reference} /* comment */", reference.replace(" ", "  ")):
        text = (f"FoamFile {{ object {field}; }}\n"
                f"dimensions {variant};\n"
                "internalField uniform 0;\n"
                "boundaryField { inlet { type zeroGradient; } }\n")
        result = lint.lint_text(text, field)
        assert not [item for item in result.diagnostics
                    if "dimensions" in item.message], (field, variant)


@pytest.mark.parametrize("field", sorted(FIELD_DIMS))
def test_dimension_comparison_rejects_wrong_exponent(field):
    exponents = lint.dimension_exponents(FIELD_DIMS[field])
    assert exponents is not None and len(exponents) == 7
    wrong = list(exponents)
    wrong[0] = wrong[0] + 1
    text = (f"dimensions [{' '.join(str(item) for item in wrong)}];\n"
            "boundaryField {}\n")
    diagnostics = lint.lint_text(text, field).diagnostics
    assert any("dimensions differ" in item.message for item in diagnostics)


@pytest.mark.parametrize("bad", ["[0 1 -1]", "[0 1 -1 0 0 0 0 0]", "[0 a -1 0 0 0 0]", "none"])
def test_dimension_comparison_rejects_malformed(bad):
    assert lint.dimension_exponents(bad) is None
    diagnostics = lint.lint_text(f"dimensions {bad};\nboundaryField {{}}\n", "U").diagnostics
    assert any("dimensions" in item.message for item in diagnostics)
