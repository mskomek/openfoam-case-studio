from __future__ import annotations

from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

from openfoam_case_studio.core.studio.starter_cases import build_starter_case  # noqa: E402
from openfoam_case_studio.gui import i18n, prepare_dialog  # noqa: E402
from openfoam_case_studio.gui.editor import stc  # noqa: E402
from openfoam_case_studio.gui.editor import INDICATORS, MARKERS  # noqa: E402
from openfoam_case_studio.gui.frame import OpenFoamFrame  # noqa: E402
from openfoam_case_studio.gui.prepare_dialog import PrepareRunDialog  # noqa: E402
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
    assert frame.GetStatusBar().GetStatusText(3) == i18n.summary(
        {"error": 0, "warning": 1, "info": 0})
    assert "1 warning" in frame.GetStatusBar().GetStatusText(3)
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


def _starter_case(tmp_path):
    case = tmp_path / "case"
    for rel, text in build_starter_case("simpleFoam").items():
        target = case / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return case


def test_hc4_prepare_dialog_shows_checks_and_saves_drafts_together(wx_app, tmp_path, monkeypatch):
    prompts = []
    monkeypatch.setattr(prepare_dialog.wx, "MessageBox",
                        lambda *_a, **_k: (prompts.append(1), wx.YES)[1])
    case = _starter_case(tmp_path)
    frame = OpenFoamFrame()
    frame.Show()
    frame.open_case(case)
    dialog = PrepareRunDialog(frame, case, edition="esi", release="v2312", solver="simpleFoam")
    dialog.cores.SetValue(4)
    dialog.target.SetSelection(1)
    dialog.refresh()
    assert dialog.draft is not None
    assert all(check.ok for check in dialog.draft.checks)
    assert set(dialog.draft.files) == {"Allrun", "system/decomposeParDict", "slurm-draft.sh"}
    assert "set -e" in dialog.preview.GetValue()
    assert "Draft only" in dialog.status.GetLabel()
    event = wx.CommandEvent(wx.wxEVT_COMMAND_BUTTON_CLICKED, wx.ID_OK)
    dialog.save_all(event)
    assert len(prompts) == 1  # HO5: ask once before replacing existing Allrun
    assert (case / "Allrun").is_file()
    assert "numberOfSubdomains  4;" in (case / "system" / "decomposeParDict").read_text(encoding="utf-8")
    assert "exec bash ./Allrun" in (case / "slurm-draft.sh").read_text(encoding="utf-8")
    assert "draft file" in frame.GetStatusBar().GetStatusText(0).lower()
    dialog.Destroy()
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_ho5_ho6_ho7_batch_preview_and_single_confirmation(wx_app, tmp_path, monkeypatch):
    case = _starter_case(tmp_path)
    frame = OpenFoamFrame()
    frame.Show()
    frame.open_case(case)
    frame.show_workflow()
    pane = frame.workflow_pane
    confirmations = []
    monkeypatch.setattr(prepare_dialog.wx, "MessageBox",
                        lambda *_a, **_k: (confirmations.append(1), wx.YES)[1])
    assert not pane.apply_button.IsEnabled()
    pane.steps.SetSelection(4)
    pane._select_step(None)
    pane.form_controls["form.end_time"].SetValue("250")
    pane._apply_form(None)
    assert "endTime         250;" in pane.content.GetValue()
    pane.preview_all()
    assert "# 0/U" in pane.preview_text.GetValue()
    assert "# Allrun" in pane.preview_text.GetValue()
    assert "endTime         250;" in pane.preview_text.GetValue()
    assert pane.apply_button.IsEnabled()
    pane.apply_all(None)
    assert len(confirmations) == 1
    assert "endTime         250;" in (case / "system" / "controlDict").read_text(encoding="utf-8")
    assert "Saved 7" in frame.GetStatusBar().GetStatusText(0)

    pane.steps.SetSelection(6)
    pane._select_step(None)
    assert pane.form_controls["form.module"].GetValue() == ""
    pane.form_controls["form.ranks"].SetValue("4")
    pane.form_controls["form.module"].SetValue("")
    pane._apply_form(None)
    allrun = pane.content.GetValue()
    assert "set -e" in allrun and "mpirun -np 4" in allrun
    assert "decomposePar" in allrun and "reconstructPar" in allrun
    import re
    assert not re.search(r"(?m)^module load\s*$", allrun)
    pane.build_preview()
    pane.apply_changes(None)
    assert "set -e" in (case / "Allrun").read_text(encoding="utf-8")
    assert frame.release_choice.GetValue().startswith("ESI ")
    assert "Foundation 12" in frame.release_choice.GetItems()
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_gui_review_diagnostics_details_welcome_and_catalog(wx_app, tmp_path):
    from openfoam_case_studio.core.lint import Diagnostic
    from openfoam_case_studio.gui import i18n

    frame = OpenFoamFrame()
    frame.Show()
    item = Diagnostic("OF-BC-001", "warning", "Field U needs review.", "0/U")
    frame.diagnostics.set_diagnostics([item])
    frame._set_status_counts(frame.diagnostics.counts())
    assert "1 warning" in frame.GetStatusBar().GetStatusText(3)
    frame.set_language("tr")
    assert "1 uyarı" in frame.GetStatusBar().GetStatusText(3)
    frame.set_language("en")

    first = tmp_path / "case1" / "controlDict"
    second = tmp_path / "case2" / "controlDict"
    frame.welcome.set_recent([str(first), str(first), str(second)])
    assert len(frame.welcome.recent.GetStrings()) == 2
    assert "FILE" in frame.welcome.recent.GetStrings()[0]
    assert i18n.text("welcome.missing") in frame.welcome.recent.GetStrings()[0]
    frame.welcome.set_recent([])
    assert frame.welcome.empty_state.IsShown()

    frame._on_diagnostic(item)
    assert frame.details.title.GetLabel() == ""
    assert frame.details.message.GetLabel() == "Field U needs review."
    frame.diagnostics.set_diagnostics([item])
    assert frame.diagnostics.list.GetColumnWidth(4) > frame.diagnostics.FromDIP(220)

    frame._show_catalog([{"name": "blockMesh", "category": "Mesh",
                          "verification_status": "source-inventory",
                          "source_url": "https://doc.openfoam.com/2312/",
                          "description": "Mesh generator"}])
    pane = frame.catalog_pane
    pane.list.Select(0)
    pane._select(None)
    assert "source-inventory" not in pane.detail.GetValue()
    assert "Documented in official sources" in pane.detail.GetValue()
    assert "https://doc.openfoam.com/2312/" in pane.detail.GetValue()
    assert pane.detail_label.GetLabel() == "blockMesh"
    toolbar = frame.GetToolBar()
    tips = [toolbar.FindById(ident).GetShortHelp() for ident, _key in frame._tool_items]
    assert len(tips) == len(set(tips))
    assert any("Ctrl+S" in tip for tip in tips)
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_round7_severity_contrast_and_localized_rule(wx_app):
    from openfoam_case_studio.core.lint import Diagnostic

    def luminance(colour):
        channels = [value / 255 for value in colour.Get()[:3]]
        linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
                  for value in channels]
        return sum(weight * value for weight, value in zip((0.2126, 0.7152, 0.0722), linear))

    def contrast(left, right):
        first, second = sorted((luminance(left), luminance(right)), reverse=True)
        return (first + 0.05) / (second + 0.05)

    frame = OpenFoamFrame()
    frame.SetSize((1024, 700))
    frame.Show()
    item = Diagnostic("OF-CTRL-001", "warning", "controlDict is missing 'writeInterval'.",
                      "system/controlDict", explanation="The controlDict is missing a required run control.")
    frame.details.show_diagnostic(item)
    warning = frame.details.badge.GetForegroundColour()
    assert contrast(warning, wx.Colour(255, 255, 255)) >= 4.5
    assert contrast(warning, wx.Colour(220, 220, 220)) >= 4.5
    assert frame.details.badge.GetLabel() == "Warning"
    assert all(frame.details.card.FindWindowById(button.GetId()) for button in (
        frame.details.copy_button, frame.details.apply_button, frame.details.docs_button))
    frame.set_language("tr")
    frame.details.show_diagnostic(item)
    assert frame.details.explanation.GetLabel() == "controlDict içinde gerekli bir çalıştırma denetimi eksik."
    info_item = Diagnostic("OF-HPC-001", "info", "Site settings need review.", "Allrun")
    frame.details.show_diagnostic(info_item)
    info = frame.details.badge.GetForegroundColour()
    assert info.Red() == info.Green() == info.Blue()
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_frame_app_fallback_is_reused(monkeypatch):
    from openfoam_case_studio.gui import frame as frame_module

    class FakeApp:
        pass

    monkeypatch.setattr(frame_module, "_fallback_app", None)
    monkeypatch.setattr(frame_module.wx, "GetApp", lambda: None)
    monkeypatch.setattr(frame_module.wx, "App", FakeApp)
    app = frame_module._ensure_wx_app()
    assert isinstance(app, FakeApp)
    assert frame_module._ensure_wx_app() is app
