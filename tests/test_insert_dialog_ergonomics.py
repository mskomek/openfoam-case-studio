"""Fast non-wx unit tests for InsertEntryDialog ergonomics helpers and EN/TR i18n parity."""

from __future__ import annotations

import pytest

from openfoam_case_studio.gui import i18n
from openfoam_case_studio.gui.insert_dialog_model import (
    build_entry_header,
    can_copy_preview,
    default_choice_index,
    format_spec_hint,
    initial_control_value,
    placeholder_for_type,
    spec_tooltip,
)


def test_build_entry_header_with_target_and_summary():
    entry = {
        "key_path": "mergePatchFaces",
        "target_file": "system/snappyHexMeshDict",
        "summary": "Merge faces on patches.",
    }
    info = build_entry_header(entry, edition="esi", release="v2312")
    assert info.title == "mergePatchFaces (esi v2312)"
    assert info.target == "system/snappyHexMeshDict"
    assert info.description == "Merge faces on patches."
    assert info.context_text(target_label="Target file") == (
        "Target file: system/snappyHexMeshDict · Merge faces on patches."
    )


def test_build_entry_header_prefers_explicit_target_and_ignores_wildcard():
    entry = {"key_path": "blockMesh", "target_file": "*"}
    info = build_entry_header(entry, edition="esi", release="v2312")
    assert info.title == "blockMesh (esi v2312)"
    assert info.target == ""
    assert info.description == ""
    assert info.context_text(target_label="Target file") == ""

    explicit = build_entry_header(entry, edition="esi", release="v2312",
                                  target_file="system/blockMeshDict")
    assert explicit.target == "system/blockMeshDict"


def test_format_spec_hint_does_not_invent_defaults():
    spec = {
        "name": "liftDir",
        "value_type": "vector",
        "required": True,
        "default_value": None,
    }
    assert format_spec_hint(spec) == "vector · required"


def test_format_spec_hint_includes_documented_units_dimensions_and_default():
    spec = {
        "name": "nu",
        "value_type": "scalar",
        "required": False,
        "units": "m^2/s",
        "dimensions": "[0 2 -1 0 0 0 0]",
        "default_value": "1e-5",
    }
    hint = format_spec_hint(
        spec,
        required_text="zorunlu",
        optional_text="isteğe bağlı",
        default_label="varsayılan",
        units_label="birim",
    )
    assert hint == "scalar · isteğe bağlı · birim: m^2/s · [0 2 -1 0 0 0 0] · varsayılan: 1e-5"


@pytest.mark.parametrize(
    ("value_type", "expected"),
    [
        ("vector", "(0 0 0)"),
        ("tensor", "(0 0 0 0 0 0 0 0 0)"),
        ("dimensionSet", "[0 0 0 0 0 0 0]"),
        ("dimensionedScalar", "name [0 0 0 0 0 0 0] 0.0"),
        ("dimensionedVector", "name [0 0 0 0 0 0 0] (0 0 0)"),
        ("scalar", "0.0"),
        ("label", "1"),
        ("int", "1"),
        ("path", "path/to/file"),
        ("word", "value"),
        ("unknownType", ""),
    ],
)
def test_placeholder_for_openfoam_types(value_type, expected):
    assert placeholder_for_type(value_type) == expected


def test_placeholder_prefers_documented_default_when_present():
    assert placeholder_for_type("label", {"default_value": "0"}) == "0"
    assert placeholder_for_type("vector", {"default_value": None}) == "(0 0 0)"
    assert placeholder_for_type("scalar", {"default_value": ""}) == "0.0"


def test_default_choice_index_selects_only_documented_choice():
    choices = ["steadyState", "Euler", "backward"]
    assert default_choice_index(choices, {"default_value": "Euler"}) == 1
    assert default_choice_index(choices, {"default_value": None}) is None
    assert default_choice_index(choices, {"default_value": "CrankNicolson"}) is None
    assert default_choice_index([], {"default_value": "Euler"}) is None


def test_spec_tooltip_combines_description_and_hint():
    assert spec_tooltip({"description": "Mesh debug level"}, hint="label · optional") == (
        "Mesh debug level\nlabel · optional"
    )
    assert spec_tooltip({"summary": "Switch option"}, hint="") == "Switch option"
    assert spec_tooltip({}, hint="word · optional") == "word · optional"
    assert spec_tooltip({}, hint="") == ""


def test_initial_control_value_for_reset_and_init():
    assert initial_control_value({"value_type": "switch"}, entry_kind="keyword") == 0
    assert initial_control_value({"value_type": "switch"}, entry_kind="utility") is False
    assert initial_control_value(
        {"value_type": "word", "choices": ["a", "b"], "default_value": "b"},
        entry_kind="keyword",
    ) == 1
    assert initial_control_value(
        {"value_type": "word", "choices": ["a", "b"], "default_value": None},
        entry_kind="keyword",
    ) is None
    assert initial_control_value(
        {"value_type": "label", "default_value": "0"},
        entry_kind="keyword",
    ) == "0"
    assert initial_control_value(
        {"value_type": "label", "default_value": None},
        entry_kind="keyword",
    ) == ""


def test_can_copy_preview():
    assert can_copy_preview("debug 0;\n", "") is True
    assert can_copy_preview("   \n", "") is False
    assert can_copy_preview("", "") is False
    assert can_copy_preview("debug 0;\n", "invalid value") is False


def test_en_tr_locale_key_parity_including_insert_dialog_keys():
    en = i18n.catalog("en")
    tr = i18n.catalog("tr")
    assert set(en.keys()) == set(tr.keys())
    for key in (
        "button.copy",
        "button.reset",
        "label.target_file",
        "hint.required",
        "hint.optional",
        "hint.default",
        "hint.units",
        "status.preview_copied",
    ):
        assert en[key].strip()
        assert tr[key].strip()
