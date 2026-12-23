from __future__ import annotations

import pytest

wx = pytest.importorskip("wx")

from openfoam_case_studio.core.studio import form_sync  # noqa: E402
from openfoam_case_studio.gui import frame_documents  # noqa: E402
from openfoam_case_studio.gui.frame import OpenFoamFrame  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    app = wx.App(False)
    yield app
    app.ExitMainLoop()


def _frame(wx_app):
    frame = OpenFoamFrame()
    frame.Show()
    wx_app.Yield()
    return frame


def test_cp1254_open_save_status_and_readonly(wx_app, tmp_path, monkeypatch):
    frame = _frame(wx_app)
    monkeypatch.setattr(frame_documents.wx, "MessageBox", lambda *_a, **_k: wx.ID_OK)
    path = tmp_path / "0.U"
    original = "FoamFile\n{\n    // sıcaklık\n}\n".encode("cp1254")
    path.write_bytes(original)
    frame.open_file(path)
    editor = frame._active_editor()
    assert editor.file_encoding == "cp1254"
    assert "CP1254" in frame.GetStatusBar().GetStatusText(1)
    assert "LF" in frame.GetStatusBar().GetStatusText(1)
    editor.AddText("// güncellendi\n")
    frame.save_current()
    assert "Saved" in frame.GetStatusBar().GetStatusText(0)
    assert not editor.GetModify()
    saved = path.read_bytes()
    assert saved.startswith(original)
    assert "güncellendi".encode("cp1254") in saved
    assert b"\xef\xbf\xbd" not in saved

    unsafe = tmp_path / "binaryDict"
    unsafe.write_bytes(b"FoamFile\n{\n}\n\x00\x01\x02")
    frame.open_file(unsafe)
    locked = frame._active_editor()
    assert locked.read_only and locked.GetReadOnly()
    assert "read-only" in frame.GetStatusBar().GetStatusText(1)
    locked.SetReadOnly(False)
    locked.AddText("// unsafe\n")
    assert frame._save_editor(locked) is False
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_eol_preservation_lf_new_file_and_conversion(wx_app, tmp_path, monkeypatch):
    frame = _frame(wx_app)
    lf_file = tmp_path / "controlDict"
    lf_file.write_bytes(b"application simpleFoam;\nendTime 20;\n")
    frame.open_file(lf_file)
    editor = frame._active_editor()
    assert editor.file_eol == "LF" and "LF" in frame.GetStatusBar().GetStatusText(1)
    editor.AddText("deltaT 1;\n")
    frame.save_current()
    assert b"\r\n" not in lf_file.read_bytes()

    monkeypatch.setattr(frame_documents, "ConvertDialog",
                        lambda *_a, **_k: type("D", (), {
                            "__enter__": lambda self: self,
                            "__exit__": lambda self, *_: False,
                            "ShowModal": lambda self: wx.ID_OK,
                            "selection": lambda self: ("utf-8", "CRLF"),
                        })())
    assert frame.convert_document() == ("utf-8", "CRLF")
    assert "CRLF" in frame.GetStatusBar().GetStatusText(1)
    frame.save_current()
    assert lf_file.read_bytes().count(b"\r\n") == 3
    crlf = tmp_path / "crlfDict"
    crlf.write_bytes(b"a;\r\nb;\r\n")
    frame.open_file(crlf)
    assert frame._active_editor().file_eol == "CRLF"
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_workflow_form_loads_existing_file_and_edits_only_changed_entries(wx_app, tmp_path):
    case = tmp_path / "case"
    (case / "system").mkdir(parents=True)
    (case / "0").mkdir()
    u = case / "0" / "U"
    u.write_text(
        "FoamFile\n{\n    object U;\n}\n"
        "dimensions [0 1 -1 0 0 0 0];\n"
        "internalField uniform (0 0 0);\n"
        "boundaryField\n{\n"
        "    // keep this comment\n"
        "    inlet { type fixedValue; value uniform (1 0 0); }\n"
        "    outlet { type zeroGradient; }\n"
        "    walls { type noSlip; }\n"
        "}\n", encoding="utf-8")
    frame = _frame(wx_app)
    frame.open_case(case)
    frame.show_workflow()
    pane = frame.workflow_pane
    pane.steps.SetSelection(2)
    pane._select_step(None)
    assert pane.form_controls["form.patch_name"].GetValue() == "inlet"
    assert pane.form_controls["form.velocity"].GetValue() == "(1 0 0)"
    pane.form_controls["form.velocity"].SetValue("(5 0 0)")
    pane._apply_form(None)
    updated = pane.content.GetValue()
    assert "inlet { type fixedValue; value uniform (5 0 0); }" in updated
    assert "outlet { type zeroGradient; }" in updated
    assert "walls { type noSlip; }" in updated
    assert "// keep this comment" in updated
    assert "object U;" in updated

    control = case / "system" / "controlDict"
    control.write_text(
        "FoamFile { object controlDict; }\n"
        "// site header\n"
        "application simpleFoam;\n"
        "startFrom startTime;\n"
        "endTime 20;\n"
        "deltaT 1;\n"
        "writeControl timeStep;\n"
        "writeInterval 50;\n", encoding="utf-8")
    pane.steps.SetSelection(4)
    pane._select_step(None)
    assert pane.form_controls["form.end_time"].GetValue() == "20"
    pane.form_controls["form.end_time"].SetValue("250")
    pane._apply_form(None)
    assert "endTime 250;" in pane.content.GetValue()
    assert "// site header" in pane.content.GetValue()
    assert "writeInterval 50;" in pane.content.GetValue()
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_form_sync_core_roundtrips():
    block = ("FoamFile\n{\n    object blockMeshDict;\n}\n"
             "convertToMeters 1;\n"
             "vertices ((0 0 0) (1 0 0) (1 1 0) (0 1 0) "
             "(0 0 1) (1 0 1) (1 1 1) (0 1 1));\n"
             "blocks (hex (0 1 2 3 4 5 6 7) (10 10 10) simpleGrading (1 1 1));\n"
             "edgeFormat midPoint;\n"
             "// comment\n")
    loaded = form_sync.load_form_values(0, block)
    assert loaded["form.length_x"] == "1" and loaded["form.cells_z"] == "10"
    changed = form_sync.apply_form_values(0, block, {"form.length_x": "2", "form.cells_y": "20"}, loaded)
    assert "(2 0 0)" in changed and "(2 1 0)" in changed and "(0 1 1)" in changed
    assert "(10 20 10) simpleGrading" in changed
    assert "edgeFormat midPoint;" in changed and "// comment" in changed

    schemes = "ddtSchemes { default Euler; }\n// note\ndivSchemes { default Gauss linear; }\n"
    loaded = form_sync.load_form_values(3, schemes)
    assert loaded["form.time_scheme"] == "Euler"
    assert form_sync.apply_form_values(3, schemes, {"form.time_scheme": "backward"}, loaded) == (
        "ddtSchemes { default backward; }\n// note\ndivSchemes { default Gauss linear; }\n")
