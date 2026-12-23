"""Catalog Insert / Insert with Edit composition for the main frame (W05)."""

from __future__ import annotations

import wx

from openfoam_case_studio.core.render.cli import render_cli_command
from openfoam_case_studio.core.render.dictionary import render_dictionary
from . import i18n
from .insert_dialog import InsertEntryDialog


class FrameInsertMixin:
    """Edition-gated, evidence-checked insertion into the active editor."""

    def active_edition(self) -> str:
        return "esi" if self.release_choice.GetValue().startswith("v") else "foundation"

    def active_release(self) -> str:
        return self.release_choice.GetValue()

    def _insert_target_file(self, editor) -> str:
        if self._root is not None:
            try:
                return editor.file_path.resolve().relative_to(self._root).as_posix()
            except ValueError:
                pass
        return editor.file_path.name

    def _resolve_catalog_entry(self, command: str, edition: str, release: str):
        matches = self._registry.find(edition=edition, release=release, key_path=command)
        return matches[0] if matches else None

    def _insert_command_with_edit(self, command):
        return self._insert_command(command, with_edit=True)

    def _insert_command(self, command, *, with_edit: bool = False):
        editor = self._active_editor()
        if editor is None:
            return None
        edition, release = self.active_edition(), self.active_release()
        entry = self._resolve_catalog_entry(command, edition, release)
        if entry is None or entry["edition"] != edition or entry["release"] != release:
            wx.MessageBox(i18n.text("message.edition_mismatch"), i18n.text("dialog.insert_title"),
                          wx.OK | wx.ICON_WARNING, self)
            return None
        target_file = self._insert_target_file(editor)
        required = entry.get("target_file", "")
        if entry["kind"] == "keyword" and required not in ("", "*") and required != target_file:
            wx.MessageBox(i18n.text("message.target_mismatch"), i18n.text("dialog.insert_title"),
                          wx.OK | wx.ICON_WARNING, self)
            return None
        evidenced = bool(entry.get("sources")) and entry.get("verification_status") in {
            "documented", "runtime_verified"}
        if with_edit:
            with InsertEntryDialog(self, entry, self._registry, edition=edition, release=release,
                                   target_file=target_file) as dialog:
                if dialog.ShowModal() != wx.ID_OK:
                    return None
                text, draft = dialog.result()
        elif evidenced:
            try:
                if entry["kind"] == "keyword":
                    text = render_dictionary(edition, release, target_file, {}, self._registry,
                                             include_defaults=True).text
                else:
                    text = render_cli_command(edition, release, command, self._registry).text + "\n"
            except ValueError as exc:
                wx.MessageBox(str(exc), i18n.text("dialog.insert_title"),
                              wx.OK | wx.ICON_WARNING, self)
                return None
            draft = False
        else:
            text = f"// draft: {command} ({edition} {release}) - no exact-version evidence\n"
            draft = True
        return self._apply_insert(editor, text, draft, command)

    def _apply_insert(self, editor, text: str, draft: bool, name: str):
        editor._undo_insert_snapshot = editor.GetText()
        editor.InsertText(editor.GetCurrentPos(), text)
        editor.SetFocus()
        self._set_status(i18n.text("status.inserted_draft" if draft else "status.inserted").format(
            name=name, text=name))
        return text

    def undo_insert(self):
        editor = self._active_editor()
        if editor is None or not hasattr(editor, "_undo_insert_snapshot"):
            return False
        editor.SetText(editor._undo_insert_snapshot)
        del editor._undo_insert_snapshot
        editor.SetFocus()
        return True
