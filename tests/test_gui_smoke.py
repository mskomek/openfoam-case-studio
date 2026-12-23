from __future__ import annotations

from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

from openfoam_case_studio.gui import i18n  # noqa: E402
from openfoam_case_studio.gui.editor import stc  # noqa: E402
from openfoam_case_studio.gui.editor import INDICATORS, MARKERS  # noqa: E402
from openfoam_case_studio.gui.frame import OpenFoamFrame  # noqa: E402
from openfoam_case_studio.gui.preferences import read_preferences, write_preferences  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    app = wx.App(False)
    yield app
    app.ExitMainLoop()


def test_frame_open_lint_localize_close(wx_app):
    fixture = Path(__file__).parent / "fixtures" / "simple_case" / "system" / "controlDict"
    frame = OpenFoamFrame()
    frame.Show()
    wx_app.Yield()
    frame.open_file(fixture)
    assert frame.notebook.GetPageCount() == 1
    diagnostics = frame.run_lint_sync()
    assert diagnostics
    assert frame.diagnostics.list.GetItemCount() > 0
    assert frame.diagnostics.list.GetItem(0).GetImage() >= 0
    assert frame.GetStatusBar().GetFieldsCount() == 4
    assert frame.GetStatusBar().GetStatusText(3) == i18n.text("status.summary").format(
        errors=0, warnings=1, info=0)
    assert frame._aui.GetPane("workflow").IsOk()
    assert frame._aui.GetPane("catalog").IsOk()
    editor = frame._active_editor()
    system_text = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
    assert editor.StyleGetForeground(stc.STC_C_WORD) != system_text
    frame.set_language("tr")
    assert frame.GetTitle() == i18n.catalog("tr")["app.title"]
    assert frame.diagnostics.filter_label.GetLabel() == i18n.catalog("tr")["label.filter"]
    frame.set_language("en")
    frame.Close()
    wx_app.Yield()


def test_markers_details_welcome_setup_catalog_and_preferences(wx_app, tmp_path):
    case = Path(__file__).parent / "fixtures" / "simple_case"
    frame = OpenFoamFrame()
    frame.Show()
    wx_app.Yield()
    assert frame.center_book.GetSelection() == 0
    frame.open_case(case)
    frame.open_file(case / "system" / "controlDict")
    editor = frame._active_editor()
    editor.SetText("{ value 1; }\n" * 10000)
    editor.mark_diagnostic(1, severity="error", message="bad token")
    editor.mark_diagnostic(2, severity="warning", message="review value")
    editor.mark_diagnostic(3, severity="info", message="note")
    assert len(set(MARKERS.values())) == len(set(INDICATORS.values())) == 3
    expected_shapes = {"error": stc.STC_MARK_CIRCLE,
                       "warning": stc.STC_MARK_SHORTARROW,
                       "info": stc.STC_MARK_SMALLRECT}
    for line, severity in enumerate(("error", "warning", "info")):
        assert editor.MarkerGet(line) & (1 << MARKERS[severity])
        assert editor._messages[line]
        assert editor.GetMarkerSymbolDefined(MARKERS[severity]) == expected_shapes[severity]
        assert editor.IndicatorGetStyle(INDICATORS[severity]) == stc.STC_INDIC_SQUIGGLE
    indicator_colours = {editor.IndicatorGetForeground(value).Get() for value in INDICATORS.values()}
    assert len(indicator_colours) == 3
    assert editor.GetMarginWidth(0) > editor.FromDIP(48)
    diagnostics = frame.run_lint_sync()
    assert diagnostics
    frame._on_diagnostic(diagnostics[0])
    assert frame.details.card.IsShown()
    frame.details.show_summary(frame.diagnostics.counts(), "OpenFOAM · v2312")
    assert frame.details.placeholder.IsShown()
    assert "select" in frame.details.placeholder.GetLabel().casefold()
    frame.show_workflow()
    assert frame._aui.GetPane("workflow").IsShown()
    assert frame.workflow_pane.steps.GetCount() == 7
    frame.workflow_pane.steps.SetSelection(4)
    frame.workflow_pane._select_step(None)
    frame.workflow_pane.form_controls["form.end_time"].SetValue("250")
    frame.workflow_pane._apply_form(None)
    assert "endTime 250;" in frame.workflow_pane.content.GetValue()
    frame.workflow_pane.build_preview()
    assert frame.workflow_pane.preview_text.GetValue()
    frame._show_catalog([{"name": "blockMesh", "category": "Mesh",
                          "verification_status": "source-inventory", "source": "ESI v2312"}])
    assert frame._aui.GetPane("catalog").IsShown()
    assert frame.catalog_pane.list.GetItemCount() == 1
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_preferences_file_config_round_trip(wx_app, tmp_path):
    path = str(tmp_path / "studio.ini")
    config = wx.FileConfig("StudioTests", "Codex", path, "", wx.CONFIG_USE_LOCAL_FILE)
    expected = {"theme": "dark", "font_size": 16, "auto_lint": True, "debounce_ms": 1200}
    write_preferences(config, expected)
    config.Flush()
    restored = wx.FileConfig("StudioTests", "Codex", path, "", wx.CONFIG_USE_LOCAL_FILE)
    assert read_preferences(restored) == expected
