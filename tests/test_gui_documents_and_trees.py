from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

from openfoam_case_studio.core import case_io, document  # noqa: E402
from openfoam_case_studio.gui import i18n  # noqa: E402
from openfoam_case_studio.gui import frame_documents  # noqa: E402
from openfoam_case_studio.gui.catalog_pane import CatalogPane  # noqa: E402
from openfoam_case_studio.gui.frame import OpenFoamFrame  # noqa: E402
from openfoam_case_studio.gui.new_document_dialog import NewDocumentDialog  # noqa: E402
from openfoam_case_studio.gui.tree_support import TreeContextMenu, expanded_keys, tree_path  # noqa: E402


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


def test_foam_header_and_safe_document_names():
    header = document.foam_file_header("controlDict")
    assert header.startswith("FoamFile\n{\n")
    assert "version 2.0;" in header
    assert "format ascii;" in header
    assert "class dictionary;" in header
    assert "object controlDict;" in header
    assert document.new_dictionary_text("fvSchemes").endswith("object fvSchemes;\n}\n")
    assert document.safe_document_name("alpha.water") == "alpha.water"
    for bad in ("", "..", "../escape", "system/controlDict", "C:file", "NUL", ".hidden"):
        with pytest.raises(ValueError):
            document.safe_document_name(bad)


def test_create_dictionary_and_case_atomic_and_traversal(tmp_path):
    created = document.create_dictionary(tmp_path, "myDict")
    assert created == tmp_path / "myDict"
    assert created.read_text(encoding="utf-8") == document.new_dictionary_text("myDict")
    with pytest.raises(FileExistsError):
        document.create_dictionary(tmp_path, "myDict")
    with pytest.raises(ValueError):
        document.create_dictionary(tmp_path, "../escape")
    case_dir = document.create_case(tmp_path, "freshCase")
    assert case_dir == tmp_path / "freshCase"
    assert all((case_dir / name).is_dir() for name in document.CASE_DIRS)
    control = case_dir / document.CASE_CONTROL_DICT
    assert control.read_text(encoding="utf-8") == document.new_dictionary_text("controlDict")
    with pytest.raises(FileExistsError):
        document.create_case(tmp_path, "freshCase")


def test_atomic_write_preserves_existing_on_failure(tmp_path):
    target = tmp_path / "controlDict"
    case_io.atomic_write_text(target, "original\n")
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    with pytest.raises(ValueError):
        case_io.atomic_write_text(target, "replacement\n", expected_sha256="0" * 64)
    assert target.read_text(encoding="utf-8") == "original\n"
    case_io.atomic_write_text(target, "updated\n", expected_sha256=digest)
    assert target.read_text(encoding="utf-8") == "updated\n"
    assert not list(tmp_path.glob("*.tmp"))


def test_toolbar_new_actions_are_left_of_open_and_localized(wx_app):
    frame = _frame(wx_app)
    keys = [key for _ident, key in frame._tool_items]
    assert keys[:4] == ["action.new_dictionary", "action.new_case", "action.open", "action.open_case"]
    toolbar = frame.GetToolBar()
    positions = [toolbar.GetToolPos(ident) for ident, key in frame._tool_items[:4]]
    assert positions == sorted(positions)
    file_menu = frame.GetMenuBar().GetMenu(0)
    labels = [item.GetItemLabelText() for item in file_menu.GetMenuItems()]
    assert i18n.text("action.new_dictionary") in labels
    assert i18n.text("action.new_case") in labels
    assert labels.index(i18n.text("action.new_dictionary")) < labels.index(i18n.text("action.open"))
    frame.set_language("tr")
    assert frame.GetToolBar().FindById(frame._tool_items[0][0]).GetLabel() == "Yeni Sözlük"
    assert frame.GetToolBar().FindById(frame._tool_items[1][0]).GetLabel() == "Yeni Vaka"
    frame.set_language("en")
    frame.Close()
    wx_app.Yield()


def test_new_document_dialog_validation(wx_app, tmp_path):
    frame = _frame(wx_app)
    dialog = NewDocumentDialog(frame, "case")
    assert dialog.kind() == "case"
    dialog.location_field.SetValue(str(tmp_path))
    with pytest.raises(ValueError):
        dialog.selection()
    dialog.name_field.SetValue("../escape")
    with pytest.raises(ValueError):
        dialog.selection()
    dialog.name_field.SetValue("freshCase")
    assert dialog.selection() == ("case", "freshCase", tmp_path.resolve())
    dialog.Destroy()
    frame.Close()
    wx_app.Yield()


def test_new_dictionary_and_new_case_lifecycle(wx_app, tmp_path, monkeypatch):
    frame = _frame(wx_app)
    monkeypatch.setattr(frame, "_new_document_dialog",
                        lambda kind: ("dictionary", "customDict", tmp_path))
    target = frame.new_dictionary()
    wx_app.Yield()
    assert target == tmp_path / "customDict"
    assert target.read_text(encoding="utf-8") == document.new_dictionary_text("customDict")
    editor = frame._active_editor()
    assert editor is not None and not editor.GetModify()
    assert editor.GetText() == document.new_dictionary_text("customDict")
    monkeypatch.setattr(frame, "_new_document_dialog",
                        lambda kind: ("case", "newCase", tmp_path))
    case_dir = frame.new_case()
    wx_app.Yield()
    assert case_dir == tmp_path / "newCase"
    assert frame._root == case_dir
    assert (case_dir / document.CASE_CONTROL_DICT).is_file()
    assert frame._active_editor().file_path == case_dir / document.CASE_CONTROL_DICT
    assert not frame._active_editor().GetModify()
    monkeypatch.setattr(frame, "_new_document_dialog", lambda kind: None)
    assert frame.new_case() is None
    frame.Close()
    wx_app.Yield()


def _fake_message_dialog(monkeypatch, answer):
    class FakeDialog:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def ShowModal(self):
            return answer

        def Destroy(self):
            pass

    monkeypatch.setattr(frame_documents.wx, "MessageDialog", FakeDialog)


def test_dirty_guard_cancel_save_discard_and_close_veto(wx_app, tmp_path, monkeypatch):
    frame = _frame(wx_app)
    monkeypatch.setattr(frame_documents.wx, "MessageBox", lambda *_args, **_kwargs: wx.ID_OK)
    path = tmp_path / "controlDict"
    path.write_text(document.new_dictionary_text("controlDict"), encoding="utf-8")
    frame.open_file(path)
    editor = frame._active_editor()
    editor.AddText("// edited\n")
    assert editor.GetModify()

    _fake_message_dialog(monkeypatch, wx.ID_CANCEL)
    assert frame._confirm_discard_changes() is False
    assert editor.GetModify()
    assert "// edited" not in path.read_text(encoding="utf-8")

    class FakeCloseEvent:
        def __init__(self, index):
            self.index, self.vetoed, self.skipped = index, False, False

        def GetSelection(self):
            return self.index

        def Veto(self):
            self.vetoed = True

        def Skip(self):
            self.skipped = True

    close_event = FakeCloseEvent(frame.notebook.GetSelection())
    frame._close_page(close_event)
    assert close_event.vetoed and not close_event.skipped
    assert frame.notebook.GetPageCount() == 1

    _fake_message_dialog(monkeypatch, wx.ID_YES)
    assert frame._confirm_discard_changes() is True
    assert not editor.GetModify()
    assert "// edited" in path.read_text(encoding="utf-8")
    assert not list(tmp_path.glob("*.tmp"))

    editor.AddText("// discarded\n")
    _fake_message_dialog(monkeypatch, wx.ID_NO)
    assert frame._confirm_discard_changes() is True
    assert "// discarded" not in path.read_text(encoding="utf-8")
    assert editor.GetModify()  # discard leaves the in-memory buffer untouched
    frame._confirm_discard_changes = lambda: True
    frame.Close()
    wx_app.Yield()


def test_case_tree_context_menu_and_state_preservation(wx_app):
    case = Path(__file__).parent / "fixtures" / "simple_case"
    frame = _frame(wx_app)
    frame.open_case(case)
    wx_app.Yield()
    tree = frame.case_tree.tree
    menu_obj = frame.case_tree.context_menu
    root = tree.GetRootItem()
    assert isinstance(menu_obj, TreeContextMenu)
    expected_node = "action.collapse_node" if tree.IsExpanded(root) else "action.expand_node"
    menu, ids = menu_obj.build_menu(root)
    assert set(ids) == {"action.expand_all", "action.collapse_all", expected_node}
    assert menu.GetLabel(ids["action.expand_all"]) == i18n.text("action.expand_all")
    menu.Destroy()
    frame.set_language("tr")
    menu, ids = menu_obj.build_menu(root)
    assert menu.GetLabel(ids["action.expand_all"]) == "Tümünü Genişlet"
    menu.Destroy()
    frame.set_language("en")

    calls = []
    monkeypatch_popup = menu_obj.popup
    menu_obj.popup = lambda item, position=None: calls.append(item)
    wx.PostEvent(tree, wx.TreeEvent(wx.wxEVT_TREE_ITEM_MENU, tree, root))
    wx_app.Yield()
    assert calls and calls[0] == root
    menu_obj.popup = monkeypatch_popup

    menu_obj.run("action.collapse_all", root)
    assert not expanded_keys(tree)
    menu_obj.run("action.expand_all", root)
    assert () in expanded_keys(tree)
    assert ("system",) in expanded_keys(tree)
    menu_obj.run("action.collapse_node", root)
    assert not tree.IsExpanded(root)
    menu_obj.run("action.expand_node", root)
    assert () in expanded_keys(tree)
    assert ("system",) in expanded_keys(tree)
    menu, ids = menu_obj.build_menu(root)
    wx.PostEvent(tree, wx.CommandEvent(wx.wxEVT_MENU, ids["action.collapse_all"]))
    wx_app.Yield()
    menu.Destroy()
    assert not tree.IsExpanded(root)
    menu_obj.run("action.expand_all", root)

    opened = []
    frame.case_tree._on_open = opened.append
    system_item = frame.case_tree._items.get((case / "system" / "controlDict").resolve())
    assert system_item is not None and system_item.IsOk()
    frame.case_tree._activate(wx.TreeEvent(wx.wxEVT_TREE_ITEM_ACTIVATED, tree, system_item))
    assert opened == [(case / "system" / "controlDict").resolve()]

    frame.case_tree._toggle_filter(None)
    for _ in range(50):
        wx_app.Yield()
        if ("system",) in expanded_keys(tree):
            break
    assert () in expanded_keys(tree)
    assert ("system",) in expanded_keys(tree)
    frame.Close()
    wx_app.Yield()


def test_catalog_tree_context_menu_and_filter_state(wx_app):
    commands = [
        {"name": "blockMesh", "category": "Mesh", "description": "mesh generator"},
        {"name": "checkMesh", "category": "Mesh", "description": "mesh check"},
        {"name": "simpleFoam", "category": "Solver", "description": "solver"},
    ]
    frame = _frame(wx_app)
    pane = CatalogPane(frame, lambda command: None)
    pane.set_commands(commands)
    tree = pane.tree
    root = tree.GetRootItem()
    assert tree_path(tree, root) == ()
    expected_node = "action.collapse_node" if tree.IsExpanded(root) else "action.expand_node"
    menu, ids = pane.context_menu.build_menu(root)
    assert set(ids) == {"action.expand_all", "action.collapse_all", expected_node}
    menu.Destroy()
    pane.context_menu.run("action.expand_all", root)
    assert ("Mesh",) in expanded_keys(tree)
    assert ("Solver",) in expanded_keys(tree)
    assert pane.list.GetItemCount() == 3

    pane.search.SetValue("blockMesh")
    pane._filter()
    assert pane.list.GetItemCount() == 1
    pane.search.SetValue("")
    pane._filter()
    assert ("Mesh",) in expanded_keys(tree)
    assert ("Solver",) in expanded_keys(tree)
    assert pane.list.GetItemCount() == 3

    pane.context_menu.run("action.collapse_all", root)
    assert not expanded_keys(tree)
    pane.context_menu.run("action.expand_all", root)
    category_node = pane._find_tree_item(("Mesh",))
    assert category_node.IsOk()
    pane._tree_selected(wx.TreeEvent(wx.wxEVT_TREE_SEL_CHANGED, tree, category_node))
    assert pane._category_filter == "Mesh"
    assert pane.list.GetItemCount() == 2
    pane._tree_selected(wx.TreeEvent(wx.wxEVT_TREE_SEL_CHANGED, tree, tree.GetRootItem()))
    assert pane._category_filter is None
    assert pane.list.GetItemCount() == 3
    i18n.set_language("tr")
    pane.set_language()
    assert pane.tree.GetItemText(pane.tree.GetRootItem()) == "Tüm kategoriler"
    i18n.set_language("en")
    pane.Destroy()
    frame.Close()
    wx_app.Yield()
