"""Non-wx unit tests for stock-default + custom-value parameter editing ergonomics."""

from __future__ import annotations

import pytest

from openfoam_case_studio.core.render.safety import ValidationError
from openfoam_case_studio.gui import i18n
from openfoam_case_studio.gui.insert_dialog_model import (
    format_custom_cli_command,
    format_custom_cli_options,
    format_custom_dictionary_entry,
    is_custom_choice_value,
    validate_custom_cli_args,
)


def test_is_custom_choice_value():
    spec = {"name": "startFrom", "value_type": "word", "choices": ["startTime", "latestTime"]}
    assert is_custom_choice_value("startTime", spec) is False
    assert is_custom_choice_value("", spec) is False
    assert is_custom_choice_value("firstTime", spec) is True
    assert is_custom_choice_value("custom", {"name": "debug", "value_type": "label"}) is False


def test_format_custom_dictionary_entry_accepts_safe_values():
    rendered = format_custom_dictionary_entry("startFrom", "customTime")
    assert rendered == "startFrom       customTime;\n"
    long_rendered = format_custom_dictionary_entry("veryLongKeywordName", "myScheme")
    assert long_rendered == "veryLongKeywordName  myScheme;\n"
    scalar_rendered = format_custom_dictionary_entry("deltaT", "0.005", value_type="scalar")
    assert scalar_rendered == "deltaT          0.005;\n"


@pytest.mark.parametrize(
    "bad_value",
    [
        "foo; rm -rf /",
        "../escape",
        "line1\nline2",
        "val\x00null",
        "foo..bar",
        "bad value with space",
    ],
)
def test_format_custom_dictionary_entry_rejects_unsafe_values(bad_value):
    with pytest.raises(ValidationError):
        format_custom_dictionary_entry("startFrom", bad_value)


@pytest.mark.parametrize(
    ("raw_args", "expected"),
    [
        ("", ""),
        ("   ", ""),
        ("-parallel", "-parallel"),
        ("-region fluid", "-region fluid"),
        ("  -case   myCase   -parallel ", "-case myCase -parallel"),
        ("-dict system/blockMeshDict", "-dict system/blockMeshDict"),
    ],
)
def test_validate_custom_cli_args_accepts_safe_flags(raw_args, expected):
    assert validate_custom_cli_args(raw_args) == expected


@pytest.mark.parametrize(
    "bad_args",
    [
        "; rm -rf",
        "-parallel; rm -rf /",
        "-case ../escape",
        "../escape",
        "-parallel | cat",
        "-parallel && whoami",
        "-parallel\nwhoami",
        "-parallel\x00",
        "$(whoami)",
        "`whoami`",
    ],
)
def test_validate_custom_cli_args_rejects_unsafe_input(bad_args):
    with pytest.raises(ValidationError):
        validate_custom_cli_args(bad_args)


def test_format_custom_cli_command_stock_and_custom():
    assert format_custom_cli_command("simpleFoam", "") == "simpleFoam\n"
    assert format_custom_cli_command("simpleFoam", "   ") == "simpleFoam\n"
    assert format_custom_cli_command("simpleFoam", "-parallel") == "simpleFoam -parallel\n"
    assert (
        format_custom_cli_command("simpleFoam", "-case myCase -region fluid")
        == "simpleFoam -case myCase -region fluid\n"
    )
    with pytest.raises(ValidationError):
        format_custom_cli_command("simpleFoam", "; rm -rf /")


def test_format_custom_cli_options():
    assert (
        format_custom_cli_options("blockMesh", {"-case": "demo", "-no-clean": None})
        == "blockMesh -case demo -no-clean\n"
    )
    with pytest.raises(ValidationError):
        format_custom_cli_options("blockMesh", {"-case": "../escape"})


def test_en_tr_locale_key_parity_for_custom_value_keys():
    en = i18n.catalog("en")
    tr = i18n.catalog("tr")
    assert set(en.keys()) == set(tr.keys())
    assert en["status.custom_value_hint"] == "Custom value (outside stock choices)"
    assert tr["status.custom_value_hint"] == "Özel değer (stok seçenekler dışında)"
    for key in ("label.custom_args", "hint.custom_args", "status.custom_value_hint"):
        assert en[key].strip()
        assert tr[key].strip()
