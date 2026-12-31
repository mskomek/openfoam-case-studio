"""Lead review after round 9: what a user sees in Case Setup after writing files."""

import time

import pytest

wx = pytest.importorskip("wx")

import openfoam_case_studio.gui.workflow_pane as workflow_pane  # noqa: E402
from openfoam_case_studio.core.lint_model import Diagnostic  # noqa: E402
from openfoam_case_studio.gui import i18n  # noqa: E402
from openfoam_case_studio.gui.frame import OpenFoamFrame  # noqa: E402


def _tree_files(tree, item=None):
    item = item or tree.GetRootItem()
    count = 0
    child, cookie = tree.GetFirstChild(item)
    while child.IsOk():
        count += _tree_files(tree, child) if tree.ItemHasChildren(child) else 1
        child, cookie = tree.GetNextChild(item, cookie)
    return count


def _wait(app, predicate, seconds=5):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not predicate():
        app.ProcessPendingEvents()
        wx.YieldIfNeeded()
        time.sleep(0.02)
    return predicate()


@pytest.fixture
def starter(wx_app, tmp_path, monkeypatch):
    monkeypatch.setattr(workflow_pane.wx, "MessageBox", lambda *_a, **_k: wx.YES)
    frame = OpenFoamFrame()
    frame.SetSize(1024, 720)
    frame.Show()
    frame.open_case(tmp_path)
    frame.show_workflow()
    _wait(wx_app, lambda: frame.tree.GetRootItem().IsOk())
    frame.workflow_pane.load_starter_case()
    yield frame
    frame.Destroy()
    wx_app.ProcessPendingEvents()


def test_starter_case_updates_steps_and_file_tree_without_an_open_editor(starter, wx_app, tmp_path):
    ok = i18n.text("workflow.status.ok")
    assert all(ok in label for label in starter.workflow_pane.steps.GetStrings())
    written = sum(path.is_file() for path in tmp_path.rglob("*"))
    assert written >= 12
    assert _wait(wx_app, lambda: _tree_files(starter.tree) == written)
    assert "simpleFoam" in starter.GetStatusBar().GetStatusText(0)


def test_a_finding_in_a_complete_file_is_still_shown_as_a_warning(starter):
    pane = starter.workflow_pane
    index = next(i for i, (_key, path) in enumerate(workflow_pane.STEPS) if path == "0/U")
    pane.set_diagnostics([Diagnostic(rule_id="X", severity="warning", message="x",
                                     file="0/U")])
    assert i18n.text("workflow.status.warning") in pane.steps.GetString(index)


def test_text_areas_and_buttons_stay_usable_in_a_small_window(starter, wx_app):
    pane = starter.workflow_pane
    _wait(wx_app, lambda: False, 0.3)
    minimum = pane.FromDIP(100)
    assert pane.content.GetSize().height >= minimum
    assert pane.preview_text.GetSize().height >= minimum
    width = pane.GetClientSize().width
    for button in (pane.preview_button, pane.preview_all_button, pane.apply_button,
                   pane.apply_all_button, pane.starter_button, pane.apply_fields_button):
        assert button.GetPosition().x + button.GetSize().width <= width
        assert button.GetSize().width >= button.GetBestSize().width


def test_workflow_steps_do_not_clip_status_at_1280x720(starter, wx_app):
    starter.SetSize(1280, 720)
    starter.SendSizeEvent()
    starter._aui.Update()
    pane = starter.workflow_pane
    if hasattr(pane, "_update_steps_width"):
        pane._update_steps_width()
    pane.Layout()
    _wait(wx_app, lambda: False, 0.3)
    steps_width = pane.steps.GetClientSize().width
    widest = max(pane.steps.GetTextExtent(label)[0] for label in pane.steps.GetStrings())
    if starter.GetSize().width >= 1200:
        assert steps_width >= widest
    else:
        assert steps_width >= 140


def test_catalog_pane_fills_however_it_was_opened(wx_app):
    frame = OpenFoamFrame()
    try:
        frame.Show()
        frame.toggle_pane("catalog", True)
        assert _wait(wx_app, lambda: frame.catalog_pane.tree.GetCount() > 1, 15)
    finally:
        frame.Destroy()
        wx_app.ProcessPendingEvents()


def test_closing_the_window_while_the_catalog_and_tree_load_is_safe(wx_app, tmp_path):
    (tmp_path / "system").mkdir()
    (tmp_path / "system" / "controlDict").write_text("application simpleFoam;\n", encoding="utf-8")
    for _round in range(5):
        frame = OpenFoamFrame()
        frame.Show()
        frame.open_case(tmp_path)
        frame.command_catalog()
        frame.Close()
        # The loader finishes before the window object itself is gone.
        frame._if_open(lambda: pytest.fail("deferred work ran on a closed window"))
        _wait(wx_app, lambda: False, 0.4)
