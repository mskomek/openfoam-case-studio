"""New document creation, dirty-change protection, and atomic saving for the frame."""

from __future__ import annotations

from pathlib import Path

import wx

from openfoam_case_studio.core.case_io import atomic_write_bytes
from openfoam_case_studio.core.document import (
    CASE_CONTROL_DICT,
    create_case,
    create_dictionary,
)
from openfoam_case_studio.core.text_encoding import encode_text
from . import i18n
from .convert_dialog import ConvertDialog
from .editor import CaseEditor
from .new_document_dialog import NewDocumentDialog


class FrameDocumentsMixin:
    """Document lifecycle composed into OpenFoamFrame."""

    def _confirm_discard_changes(self):
        dirty = [editor for editor in self._editors() if editor.GetModify()]
        if not dirty:
            return True
        with wx.MessageDialog(self, i18n.text("message.unsaved_changes"),
                              i18n.text("dialog.unsaved_changes"),
                              wx.YES_NO | wx.CANCEL | wx.ICON_QUESTION) as dialog:
            answer = dialog.ShowModal()
        if answer == wx.ID_CANCEL:
            return False
        if answer == wx.ID_YES:
            return all(self._save_editor(editor) for editor in dirty)
        return True

    def _save_editor(self, editor):
        path = getattr(editor, "file_path", None)
        if path is None:
            with wx.FileDialog(self, i18n.text("action.save"),
                               style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT) as dialog:
                if dialog.ShowModal() != wx.ID_OK:
                    return False
                path = Path(dialog.GetPath())
                editor.file_path = path
        if getattr(editor, "read_only", False):
            wx.MessageBox(editor.encoding_reason or i18n.text("status.readonly"),
                          i18n.text("action.save"), wx.OK | wx.ICON_WARNING, self)
            return False
        try:
            payload = encode_text(editor.GetText(), editor.file_encoding, editor.file_eol)
            atomic_write_bytes(path, payload)
        except (OSError, ValueError) as exc:
            wx.MessageBox(f"{i18n.text('message.save_failed')}\n{exc}",
                          i18n.text("action.save"), wx.OK | wx.ICON_ERROR, self)
            return False
        editor.SetSavePoint()
        self.SetStatusText(i18n.text("status.saved").format(name=path.name), 0)
        index = self.notebook.GetPageIndex(editor)
        if index != wx.NOT_FOUND:
            self.notebook.SetPageText(index, path.name)
        if self._root and path.resolve().is_relative_to(self._root):
            self.case_tree.scan(self._root)
        return True

    def save_current(self):
        editor = self._active_editor()
        if editor:
            self._save_editor(editor)

    def _close_page(self, event):
        page = self.notebook.GetPage(event.GetSelection())
        if isinstance(page, CaseEditor) and page.GetModify():
            if not self._confirm_discard_changes():
                event.Veto()
                return
        event.Skip()
        wx.CallAfter(self._if_open, self._sync_center)

    def _new_document_dialog(self, kind):
        with NewDocumentDialog(self, kind) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return None
            return dialog.result()

    def _create_document(self, kind):
        if not self._confirm_discard_changes():
            return None
        selection = self._new_document_dialog(kind)
        if not selection:
            return None
        chosen, name, parent = selection
        try:
            if chosen == "case":
                target = create_case(parent, name)
                self.open_case(target)
                self.open_file(target / CASE_CONTROL_DICT)
            else:
                target = create_dictionary(parent, name)
                if self._root != parent:
                    self.open_case(parent)
                self.open_file(target)
        except (OSError, ValueError) as exc:
            wx.MessageBox(f"{i18n.text('message.create_failed')}\n{exc}",
                          i18n.text("dialog.new_document"), wx.OK | wx.ICON_ERROR, self)
            return None
        self.SetStatusText(i18n.text("status.created").format(name=target.name), 0)
        return target

    def new_dictionary(self):
        return self._create_document("dictionary")

    def new_case(self):
        return self._create_document("case")

    def convert_document(self):
        """Offer encoding and LF/CRLF conversion for the active document."""
        editor = self._active_editor()
        if editor is None or editor.read_only:
            return None
        with ConvertDialog(self, editor.file_encoding, editor.file_eol) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return None
            encoding, eol = dialog.selection()
        try:
            editor.apply_conversion(encoding, eol)
        except (OSError, ValueError) as exc:
            wx.MessageBox(str(exc), i18n.text("dialog.convert"), wx.OK | wx.ICON_WARNING, self)
            return None
        self._update_context(editor)
        self._set_status(i18n.text("status.converted").format(
            encoding=editor.file_encoding, eol=editor.file_eol))
        return (editor.file_encoding, editor.file_eol)
