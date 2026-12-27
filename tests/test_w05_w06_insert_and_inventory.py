from __future__ import annotations

import json
from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

from openfoam_case_studio.core.openfoam_v2312 import pre_mesh_inventory  # noqa: E402
from openfoam_case_studio.core.registry import load_registry  # noqa: E402
from openfoam_case_studio.core.render.cli import render_cli_command  # noqa: E402
from openfoam_case_studio.core.render.dictionary import render_dictionary  # noqa: E402
from openfoam_case_studio.gui import i18n  # noqa: E402
from openfoam_case_studio.gui import frame as frame_module  # noqa: E402
from openfoam_case_studio.gui.frame import OpenFoamFrame  # noqa: E402
from openfoam_case_studio.gui.insert_dialog import InsertEntryDialog  # noqa: E402


def _frame(wx_app):
    frame = OpenFoamFrame()
    frame.Show()
    wx_app.Yield()
    return frame


def _catalog():
    path = Path(__file__).resolve().parents[1] / "src/openfoam_case_studio/data/command_catalog.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_w06_esi_v2312_pack_render_and_inventory():
    registry = load_registry()
    assert len(registry.find(edition="esi", release="v2312")) == 72
    block = render_cli_command("esi", "v2312", "blockMesh", registry,
                               options={"-case": "demo", "-no-clean": None})
    assert block.text == "blockMesh -case demo -no-clean"
    assert block.provenance and all("2312" in item["url"] for item in block.provenance)
    snappy = render_dictionary("esi", "v2312", "system/snappyHexMeshDict", {},
                               registry, include_defaults=True)
    assert "singleRegionName" in snappy.text and "yes;" in snappy.text
    assert "debug" in snappy.text and "0;" in snappy.text
    for item in pre_mesh_inventory.INVENTORY:
        assert item["status"] in {"documented", "inventory_only"}
        for url in item["evidence"]:
            assert url.startswith("https://doc.openfoam.com/2312/")
    comparison = pre_mesh_inventory.compare_with_local_catalog()
    assert set(comparison["documented"]) == {
        "blockMesh", "snappyHexMesh", "topoSet", "surfaceTransformPoints"}
    assert not comparison["missing_from_local"]
    assert registry.get("esi.v2312.utility.createPatch")["verification_status"] == "documented"


def test_insert_entry_dialog_typed_controls_preview_validation_and_draft(wx_app):
    registry = load_registry()
    frame = _frame(wx_app)
    block = registry.require("esi.v2312.utility.blockMesh", edition="esi", release="v2312")
    with InsertEntryDialog(frame, block, registry, edition="esi", release="v2312") as dialog:
        assert isinstance(dialog._controls["-case"][0], wx.TextCtrl)
        assert isinstance(dialog._controls["-no-clean"][0], wx.CheckBox)
        dialog._controls["-case"][0].SetValue("demo")
        assert dialog.result() == ("blockMesh -case demo\n", False)
        dialog._controls["-case"][0].SetValue("../escape")
        assert not dialog.ok_button.IsEnabled()
        assert dialog._validation_error
        dialog._controls["-case"][0].SetValue("demo")
        dialog.draft_checkbox.SetValue(True)
        dialog._revalidate()
        assert dialog.result()[1] is True
        assert dialog.result()[0].startswith("// draft: blockMesh")

    synthetic_unverified = {
        "entry_id": "esi.v2312.utility.syntheticDraftTool",
        "edition": "esi",
        "release": "v2312",
        "kind": "utility",
        "target_file": "",
        "key_path": "syntheticDraftTool",
        "parameters": [],
        "verification_status": "unverified",
        "parameter_status": "unknown",
        "field_evidence": [],
        "sources": [],
    }
    with InsertEntryDialog(frame, synthetic_unverified, registry, edition="esi", release="v2312") as dialog:
        assert not dialog.draft_checkbox.GetValue()
        assert dialog.result()[0].startswith("// draft:")

    sfe = registry.require("esi.v2312.utility.surfaceFeatureExtract", edition="esi", release="v2312")
    with InsertEntryDialog(frame, sfe, registry, edition="esi", release="v2312") as dialog:
        assert not dialog.draft_checkbox.GetValue()
        assert dialog.result() == ("surfaceFeatureExtract\n", False)
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_catalog_insert_undo_and_guards(wx_app, tmp_path, monkeypatch):
    frame = _frame(wx_app)
    path = tmp_path / "controlDict"
    path.write_text("application simpleFoam;\n", encoding="utf-8")
    frame.open_file(path)
    frame._show_catalog(_catalog())
    editor = frame._active_editor()
    editor.GotoPos(editor.GetTextLength())
    assert frame._insert_command("blockMesh") == "blockMesh\n"
    assert editor.GetText().endswith("blockMesh\n")
    assert i18n.text("status.inserted").format(text="blockMesh") in frame.GetStatusBar().GetStatusText(0)
    assert frame.undo_insert() is True
    assert editor.GetText() == "application simpleFoam;\n"

    frame.catalog_pane.list.Select(0)
    for row in range(frame.catalog_pane.list.GetItemCount()):
        if frame.catalog_pane.list.GetItemText(row) == "blockMesh":
            frame.catalog_pane.list.Select(row)
            break
    import openfoam_case_studio.gui.frame_insert as frame_insert
    monkeypatch.setattr(
        frame_insert, "InsertEntryDialog",
        lambda *_a, **_k: type("D", (), {
            "__enter__": lambda self: self,
            "__exit__": lambda self, *_: False,
            "ShowModal": lambda self: wx.ID_OK,
            "result": lambda self: ("blockMesh -case demo\n", False),
        })())
    frame.catalog_pane._insert_with_edit(None)
    assert "blockMesh -case demo" in editor.GetText()

    warnings = []
    monkeypatch.setattr(frame_module.wx, "MessageBox",
                        lambda message, *_a, **_k: warnings.append(message))
    monkeypatch.setattr(frame, "active_release", lambda: "Foundation 12")
    assert frame._insert_command("blockMesh") is None
    assert warnings and warnings[-1] == i18n.text("message.edition_mismatch")
    monkeypatch.setattr(frame, "active_release", lambda: "v2312")
    assert frame._insert_command("castellatedMesh") is None
    assert warnings[-1] == i18n.text("message.target_mismatch")
    assert frame.catalog_pane.insert_edit_button.GetLabel() == i18n.text("button.insert_with_edit")
    frame.set_language("tr")
    assert frame.catalog_pane.insert_edit_button.GetLabel() == "Düzenleyerek Ekle"
    frame.set_language("en")
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()
