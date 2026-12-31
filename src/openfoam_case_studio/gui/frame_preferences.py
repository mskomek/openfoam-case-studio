"""Settings, pane visibility, language, and status presentation mixin."""

from __future__ import annotations

import wx

from . import i18n
from .chrome import build_menus
from .preferences import PreferencesDialog, write_preferences


class FramePreferencesMixin:
    def _font_size_changed(self, size):
        if getattr(self, "_updating_font_size", False):
            return
        self._preferences["font_size"] = size
        self._updating_font_size = True
        try:
            for editor in self._editors():
                if editor.font_size != size:
                    editor.set_font_size(size)
        finally:
            self._updating_font_size = False
        write_preferences(self._config, self._preferences)

    def show_preferences(self):
        dialog = PreferencesDialog(self, self._preferences)
        if dialog.ShowModal() == wx.ID_OK:
            values = dialog.selected()
            self._preferences.update({key: values[key] for key in self._preferences})
            self._auto_lint = values["auto_lint"]
            self._preferences["auto_lint"] = self._auto_lint
            write_preferences(self._config, self._preferences)
            for editor in self._editors():
                editor.set_font_size(values["font_size"])
                editor.apply_theme(values["theme"])
            self.set_language(values["language"])
        dialog.Destroy()

    def set_language(self, language):
        self._language = language
        i18n.set_language(language)
        self.SetTitle(i18n.text("app.title"))
        for name, key in self._view_panes:
            self._aui.GetPane(name).Caption(i18n.text(key))
        self.case_tree.set_language()
        self.notebook.SetName(i18n.text("access.editor"))
        self.welcome.set_language()
        self.welcome.set_recent(self._recent)
        self.details.set_language()
        selected_diagnostic = self.diagnostics.selected()
        if selected_diagnostic:
            self.details.show_diagnostic(selected_diagnostic)
        self.workflow_pane.set_language()
        self.catalog_pane.set_language()
        self.diagnostics.set_language()
        if hasattr(self, "release_label"):
            self.release_label.SetLabel(i18n.text("label.release"))
        shortcuts = getattr(self, "_tool_shortcuts", {})
        for ident, key in self._tool_items if hasattr(self, "_tool_items") else []:
            shortcut = shortcuts.get(ident, "")
            tool = self.GetToolBar().FindById(ident)
            label = i18n.text(key)
            tip = f"{label} ({shortcut})" if shortcut else label
            tool.SetLabel(label)
            tool.SetShortHelp(tip)
            tool.SetLongHelp(tip)
        if hasattr(self, "lint_button"):
            self.lint_button.SetLabel(i18n.text("toolbar.lint"))
        build_menus(self)
        self._set_status_counts(self.diagnostics.counts())
        self._update_context(self._active_editor())
        self._aui.Update()

    def ensure_catalog(self):
        """Load the catalog once when its pane is visible, however it was opened."""
        if self._aui.GetPane("catalog").IsShown() and not self._catalog_requested:
            self.command_catalog()

    def sync_catalog_release(self, *, force: bool = False) -> bool:
        """Keep the Command Catalog filters aligned with the active toolbar release."""
        if not hasattr(self, "catalog_pane") or not hasattr(self, "release_choice"):
            return False
        return self.catalog_pane.sync_release(
            self.active_edition(), self.active_release(), force=force)

    def on_release_changed(self):
        """Propagate toolbar OpenFOAM release changes to status, workflow, and catalog."""
        self._update_context(self._active_editor())
        self.workflow_pane.refresh_status()
        self.sync_catalog_release()

    def toggle_pane(self, name, visible=None):
        pane = self._aui.GetPane(name)
        pane.Show(not pane.IsShown() if visible is None else visible)
        if hasattr(self, "_pane_menu_items") and name in self._pane_menu_items:
            self._pane_menu_items[name].Check(pane.IsShown())
        self._aui.Update()
        self.ensure_catalog()

    def reset_layout(self):
        self._aui.LoadPerspective(self._default_perspective)
        for name, item in getattr(self, "_pane_menu_items", {}).items():
            item.Check(self._aui.GetPane(name).IsShown())
        self._aui.Update()

    def show_about(self):
        wx.MessageBox(i18n.text("dialog.about"), i18n.text("action.about"),
                      wx.OK | wx.ICON_INFORMATION, self)

    def _show_summary(self):
        self.details.show_summary(self.diagnostics.counts(), self._context_label(self._active_editor()))

    def _context_label(self, editor):
        if not editor:
            return i18n.text("status.context_empty")
        label = i18n.text("status.context").format(
            dialect=i18n.text("dialect.openfoam"), release=self.release_choice.GetValue())
        encoding = getattr(editor, "file_encoding", "utf-8")
        eol = getattr(editor, "file_eol", "LF")
        label += i18n.text("status.encoding").format(
            encoding=_encoding_label(encoding), eol=eol)
        if getattr(editor, "read_only", False):
            label += " · " + i18n.text("status.readonly")
        return label

    def _update_context(self, editor):
        self.SetStatusText(self._context_label(editor), 1)
        if not self.diagnostics.selected():
            self._show_summary()

    def _cursor_changed(self, line, column):
        self.SetStatusText(i18n.text("status.cursor").format(line=line, column=column), 2)

    def _set_status_counts(self, counts):
        self.SetStatusText(i18n.summary(counts), 3)

    def _set_status(self, message):
        self.SetStatusText(message, 0)


def _encoding_label(encoding: str) -> str:
    from openfoam_case_studio.core.text_encoding import DISPLAY_NAMES
    return DISPLAY_NAMES.get(encoding, encoding.upper())
