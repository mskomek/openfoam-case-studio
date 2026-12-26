"""Tests for G8: Turkish localization of generated diagnostic messages and suggested fixes."""

from __future__ import annotations

import pytest

from openfoam_case_studio.core.lint import lint_text
from openfoam_case_studio.core.lint_checks import check_decompose, check_patch_consistency
from openfoam_case_studio.gui import i18n
from openfoam_case_studio.gui.diagnostic_i18n import (
    EXACT_FIX_KEYS,
    EXACT_MESSAGE_KEYS,
    localize_fix,
    localize_message,
)


def test_exact_diagnostic_messages_and_fixes_have_turkish_translations():
    en_cat = i18n.catalog("en")
    tr_cat = i18n.catalog("tr")
    try:
        i18n.set_language("tr")
        for english, key in EXACT_MESSAGE_KEYS.items():
            assert en_cat[key] == english
            translated = localize_message(english)
            assert translated == tr_cat[key]
            assert translated != english
        for english, key in EXACT_FIX_KEYS.items():
            assert en_cat[key] == english
            translated = localize_fix(english)
            assert translated == tr_cat[key]
            assert translated != english
    finally:
        i18n.set_language("en")


def test_lint_text_and_cross_file_findings_localize_in_turkish():
    ctrl = "application simpleFoam;\n#codeStream { }\n#include \"../outside\"\n"
    ctrl_result = lint_text(ctrl, "system/controlDict", release="v2312")
    decomp = "numberOfSubdomains 4;\nmethod simple;\nsimpleCoeffs { n (2 1 1); }\n"
    decomp_diags = check_decompose(decomp, "system/decomposeParDict", "esi", "v2312")
    patch_diags = check_patch_consistency(
        {
            "system/blockMeshDict": "boundary ( inlet { type patch; } );",
            "0/U": "boundaryField { outlet { type zeroGradient; } }",
        },
        "esi",
        "v2312",
    )
    all_diags = list(ctrl_result.diagnostics) + list(decomp_diags) + list(patch_diags)
    assert len(all_diags) >= 5
    try:
        i18n.set_language("tr")
        for item in all_diags:
            tr_msg = localize_message(item.message)
            assert tr_msg != item.message, f"Untranslated message: {item.message}"
            if item.suggested_fix:
                tr_fix = localize_fix(item.suggested_fix)
                assert tr_fix != item.suggested_fix, f"Untranslated fix: {item.suggested_fix}"
        i18n.set_language("en")
        for item in all_diags:
            assert localize_message(item.message) == item.message
            assert localize_fix(item.suggested_fix) == item.suggested_fix
    finally:
        i18n.set_language("en")


def test_gui_diagnostics_and_details_show_localized_turkish_text():
    wx = pytest.importorskip("wx")
    from openfoam_case_studio.gui.details import RuleDetailsPane
    from openfoam_case_studio.gui.diagnostics import DiagnosticsPane

    app = wx.App.Get() or wx.App(False)
    _ = app
    frame = wx.Frame(None)
    try:
        diag = lint_text("application simpleFoam;\n", "system/controlDict", release="v2312").diagnostics[0]
        pane = DiagnosticsPane(frame, lambda _item, _activate: None)
        details = RuleDetailsPane(frame, lambda _item: None, lambda _item, _fix: None)
        i18n.set_language("tr")
        pane.set_language()
        pane.set_diagnostics([diag])
        details.show_diagnostic(diag)

        shown_msg = pane.list.GetItemText(0, 4)
        assert shown_msg == localize_message(diag.message)
        assert shown_msg != diag.message
        assert details.message.GetLabel().replace("\n", " ") == localize_message(diag.message)
        assert details.fix.GetValue() == localize_fix(diag.suggested_fix)
        assert details.fix.GetValue() != diag.suggested_fix

        i18n.set_language("en")
        pane.set_language()
        details.set_language()
        assert pane.list.GetItemText(0, 4) == diag.message
        assert details.fix.GetValue() == diag.suggested_fix
    finally:
        i18n.set_language("en")
        frame.Destroy()
