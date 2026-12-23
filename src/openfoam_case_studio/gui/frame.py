"""Dockable OpenFOAM case editor, linter, and guided Case Setup workbench."""

from __future__ import annotations

import json
import threading
import webbrowser
from pathlib import Path

import wx
import wx.aui as aui

from openfoam_case_studio.core.case_io import read_text_info
from openfoam_case_studio.core.lint import Diagnostic, lint_case, lint_text
from openfoam_case_studio.core.ontology import build_records
from openfoam_case_studio.core.registry import load_registry
from openfoam_case_studio.core.text_encoding import TextInfo
from . import i18n
from .catalog_pane import CatalogPane
from .chrome import build_menus, build_toolbar
from .frame_preferences import FramePreferencesMixin
from .details import RuleDetailsPane
from .diagnostics import DiagnosticsPane
from .editor import CaseEditor
from .frame_documents import FrameDocumentsMixin
from .frame_insert import FrameInsertMixin
from .frame_run import FrameRunMixin
from .preferences import (read_catalog_preferences, read_preferences,
                          write_catalog_preferences, write_preferences)
from .project_tree import CaseTree
from .reports import allowed_documentation_url
from .welcome import WelcomePanel
from .workflow_pane import WorkflowPane


class OpenFoamFrame(FramePreferencesMixin, FrameDocumentsMixin, FrameInsertMixin,
                    FrameRunMixin, wx.Frame):
    """Main case editor with background scanning and local-only workflow writes."""

    def __init__(self, parent=None, initial_path: str | Path | None = None):
        super().__init__(parent, title=i18n.text("app.title"), size=wx.Size(1280, 820))
        self.SetName(i18n.text("access.main_window"))
        self._aui = aui.AuiManager(self)
        self._cancel = threading.Event()
        self._root: Path | None = None
        self._recent: list[str] = []
        self._diagnostics: list[Diagnostic] = []
        self._catalog_commands: list[dict] = []
        self._registry = load_registry()
        self._config = wx.Config("OpenFoamCaseStudio")
        self._preferences = read_preferences(self._config)
        self._auto_lint = self._preferences["auto_lint"]
        self._language = "en"
        i18n.set_language(self._language)
        self._build_controls()
        self._default_perspective = self._aui.SavePerspective()
        self._restore_layout()
        build_menus(self)
        build_toolbar(self)
        self.set_language(self._language)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        if initial_path:
            path = Path(initial_path)
            self.open_case(path) if path.is_dir() else self.open_file(path)

    def _build_controls(self):
        self.case_tree = CaseTree(self, self.open_file, self._set_status)
        self.tree = self.case_tree.tree
        self.center = wx.Panel(self)
        center_sizer = wx.BoxSizer(wx.VERTICAL)
        self.center_book = wx.Simplebook(self.center)
        self.welcome = WelcomePanel(self.center_book, self._open_file_dialog,
                                    self._open_case_dialog, self.show_workflow,
                                    self.open_recent, self.new_case, self.new_dictionary,
                                    self._remove_recent)
        self.notebook = aui.AuiNotebook(
            self.center_book, style=aui.AUI_NB_DEFAULT_STYLE | aui.AUI_NB_CLOSE_ON_ACTIVE_TAB)
        self.notebook.SetName(i18n.text("access.editor"))
        self.center_book.AddPage(self.welcome, "welcome")
        self.center_book.AddPage(self.notebook, "editor")
        center_sizer.Add(self.center_book, 1, wx.EXPAND)
        self.center.SetSizer(center_sizer)
        self.notebook.Bind(aui.EVT_AUINOTEBOOK_PAGE_CLOSE, self._close_page)
        self.notebook.Bind(aui.EVT_AUINOTEBOOK_PAGE_CHANGED, self._page_changed)
        self.diagnostics = DiagnosticsPane(self, self._on_diagnostic)
        self.details = RuleDetailsPane(self, self._open_doc_item, self._apply_fix)
        self.workflow_pane = WorkflowPane(self, None)
        self.catalog_pane = CatalogPane(
            self, self._insert_command, self._insert_command_with_edit,
            initial_state=read_catalog_preferences(self._config),
            on_state_change=self._save_catalog_state)
        self._view_panes = (("case", "pane.case"), ("diagnostics", "pane.diagnostics"),
                            ("details", "pane.details"), ("workflow", "pane.workflow"),
                            ("catalog", "pane.catalog"))
        self._aui.AddPane(self.case_tree, aui.AuiPaneInfo().Left().Name("case")
                          .Caption(i18n.text("pane.case")).BestSize(self.FromDIP(wx.Size(250, 470))))
        self._aui.AddPane(self.center, aui.AuiPaneInfo().CenterPane().Name("editor"))
        self._aui.AddPane(self.diagnostics, aui.AuiPaneInfo().Bottom().Name("diagnostics")
                          .Caption(i18n.text("pane.diagnostics")).BestSize(self.FromDIP(wx.Size(700, 220))))
        self._aui.AddPane(self.details, aui.AuiPaneInfo().Right().Name("details")
                          .Caption(i18n.text("pane.details")).BestSize(self.FromDIP(wx.Size(320, 420))))
        self._aui.AddPane(self.workflow_pane, aui.AuiPaneInfo().Right().Position(1).Name("workflow")
                          .Caption(i18n.text("pane.workflow")).BestSize(self.FromDIP(wx.Size(500, 520)))
                          .MinSize(self.FromDIP(wx.Size(500, 350))).Hide())
        self._aui.AddPane(self.catalog_pane, aui.AuiPaneInfo().Left().Position(2).Name("catalog")
                          .Caption(i18n.text("pane.catalog")).BestSize(self.FromDIP(wx.Size(350, 480))).Hide())
        self._aui.Update()
        self.CreateStatusBar(4)
        self.SetStatusWidths([-3, -2, -1, -2])
        self.SetStatusText(i18n.text("status.ready"), 0)
        self.SetStatusText(i18n.text("status.context_empty"), 1)
        self.SetStatusText(i18n.text("status.cursor").format(line=1, column=1), 2)
        self._set_status_counts({"error": 0, "warning": 0, "info": 0})

    def _restore_layout(self):
        self.SetSize((self._config.ReadInt("width", self.FromDIP(1280)),
                      self._config.ReadInt("height", self.FromDIP(820))))
        x, y = self._config.ReadInt("x", -1), self._config.ReadInt("y", -1)
        if x >= 0 and y >= 0:
            self.SetPosition((x, y))
        self._language = self._config.Read("language", "en")
        i18n.set_language(self._language)
        self._recent = json.loads(self._config.Read("recent", "[]"))[:10]
        perspective = self._config.Read("perspective", "")
        if perspective:
            self._aui.LoadPerspective(perspective)
        self.welcome.set_recent(self._recent)

    def _on_close(self, event):
        if not self._confirm_discard_changes():
            event.Veto()
            return
        self.cancel_work()
        self.case_tree.cancel()
        self.diagnostics._save_widths()
        self._config.WriteInt("width", self.GetSize().width)
        self._config.WriteInt("height", self.GetSize().height)
        self._config.WriteInt("x", self.GetPosition().x)
        self._config.WriteInt("y", self.GetPosition().y)
        self._config.Write("language", self._language)
        self._config.Write("recent", json.dumps(self._recent))
        self._config.Write("perspective", self._aui.SavePerspective())
        write_preferences(self._config, self._preferences)
        self._aui.UnInit()
        event.Skip()

    def _open_file_dialog(self):
        with wx.FileDialog(self, i18n.text("dialog.open"), wildcard=
                           "OpenFOAM dictionaries|*Dict;*.dict;*Properties|All files|*.*") as dialog:
            if dialog.ShowModal() == wx.ID_OK:
                self.open_file(dialog.GetPath())

    def _open_case_dialog(self):
        with wx.DirDialog(self, i18n.text("dialog.case")) as dialog:
            if dialog.ShowModal() == wx.ID_OK:
                self.open_case(dialog.GetPath())

    def open_dropped(self, paths):
        for raw in paths:
            path = Path(raw)
            self.open_case(path) if path.is_dir() else self.open_file(path)

    def open_recent(self, raw):
        path = Path(raw)
        self.open_case(path) if path.is_dir() else self.open_file(path)

    def open_case(self, folder: str | Path):
        if not self._confirm_discard_changes():
            return
        self._root = Path(folder).resolve()
        self.case_tree.scan(self._root)
        self.workflow_pane.set_case(self._root)
        self._remember(self._root)
        self.SetStatusText(f"{self._root.name} · {i18n.text('status.case')}", 1)

    def open_file(self, path: str | Path, content: str | None = None):
        if not self._confirm_discard_changes():
            return
        file_path = Path(path).resolve()
        for index in range(self.notebook.GetPageCount()):
            editor = self.notebook.GetPage(index)
            if getattr(editor, "file_path", None) == file_path:
                self.notebook.SetSelection(index)
                self.center_book.SetSelection(1)
                self._update_context(editor)
                return
        try:
            info = read_text_info(file_path)
        except (OSError, ValueError) as exc:
            wx.MessageBox(str(exc), i18n.text("dialog.open"), wx.OK | wx.ICON_ERROR, self)
            return
        if content is not None:
            info = TextInfo(content, info.encoding, info.eol, info.bom,
                            info.read_only, info.reason)
        editor = CaseEditor(self.notebook, on_change=lambda: self._schedule_auto_lint(editor),
                            on_cursor=self._cursor_changed,
                            on_font_size=self._font_size_changed,
                            font_size=self._preferences["font_size"],
                            theme=self._preferences["theme"])
        editor.file_path = file_path
        editor.apply_text_info(info)
        self.notebook.AddPage(editor, file_path.name, select=True)
        self.center_book.SetSelection(1)
        if self._root is None:
            self._root = file_path.parent
            self.case_tree.scan(self._root)
            self.workflow_pane.set_case(self._root)
        self._remember(file_path)
        self._update_context(editor)
        if info.read_only:
            self._set_status(i18n.text("status.readonly"))
            wx.MessageBox(info.reason, i18n.text("dialog.open"), wx.OK | wx.ICON_WARNING, self)

    def _page_changed(self, event):
        event.Skip()
        wx.CallAfter(self._update_context, self._active_editor())

    def _sync_center(self):
        self.center_book.SetSelection(0 if self.notebook.GetPageCount() == 0 else 1)
        if self.notebook.GetPageCount() == 0:
            self._show_summary()

    def _editors(self):
        return [self.notebook.GetPage(index) for index in range(self.notebook.GetPageCount())]

    def _active_editor(self):
        page = self.notebook.GetCurrentPage()
        return page if isinstance(page, CaseEditor) else None

    def find_text(self):
        editor = self._active_editor()
        if editor:
            with wx.TextEntryDialog(self, i18n.text("dialog.find"), i18n.text("action.find")) as dialog:
                if dialog.ShowModal() == wx.ID_OK:
                    value = dialog.GetValue()
                    position = editor.FindText(editor.GetCurrentPos(), editor.GetTextLength(), value)
                    if position >= 0:
                        editor.SetSelection(position, position + len(value))

    def replace_text(self):
        editor = self._active_editor()
        if not editor:
            return
        with wx.TextEntryDialog(self, i18n.text("dialog.find"), i18n.text("action.replace")) as find:
            if find.ShowModal() != wx.ID_OK:
                return
            old = find.GetValue()
        with wx.TextEntryDialog(self, i18n.text("dialog.replace"), i18n.text("action.replace")) as replace:
            if replace.ShowModal() == wx.ID_OK and old:
                editor.SetText(editor.GetText().replace(old, replace.GetValue()))

    def goto_line(self):
        editor = self._active_editor()
        if editor:
            with wx.TextEntryDialog(self, i18n.text("dialog.goto"), i18n.text("action.goto")) as dialog:
                if dialog.ShowModal() == wx.ID_OK:
                    try:
                        editor.goto_line(int(dialog.GetValue()))
                    except ValueError:
                        return

    def lint_current(self):
        editor = self._active_editor()
        if not editor:
            wx.MessageBox(i18n.text("message.no_case"), i18n.text("app.title"),
                          wx.OK | wx.ICON_INFORMATION, self)
            return
        relative = (editor.file_path.relative_to(self._root).as_posix()
                    if self._root and editor.file_path.is_relative_to(self._root) else editor.file_path.name)
        value = editor.GetText()
        self._start_work(lambda _cancel, _progress: lint_text(value, relative).diagnostics)

    def lint_project(self):
        if self._root is None:
            self._open_case_dialog()
            return
        root = self._root
        release = self.active_release()
        self._start_work(lambda cancel, progress: lint_case(
            root, release=release, cancel_event=cancel,
            progress_callback=progress).diagnostics)

    def _start_work(self, operation):
        if getattr(self, "_work_thread", None) and self._work_thread.is_alive():
            return
        self._cancel = threading.Event()
        cancel = self._cancel
        self.SetStatusText(i18n.text("status.scanning"), 0)

        def progress(current, total, name):
            wx.CallAfter(self._update_progress, current, total, name)

        def worker():
            try:
                results = operation(cancel, progress)
            except Exception as exc:
                wx.CallAfter(self._work_failed, exc)
            else:
                wx.CallAfter(self._show_results, results, cancel.is_set())

        self._work_thread = threading.Thread(target=worker, daemon=True, name="openfoam-lint")
        self._work_thread.start()

    def _update_progress(self, current, total, name):
        self.SetStatusText(f"{i18n.text('status.scanning')} · {current}/{total} · {name}", 0)

    def cancel_work(self):
        self._cancel.set()
        self.case_tree.cancel()

    def _work_failed(self, error):
        self.SetStatusText(i18n.text("message.lint_error"), 0)
        wx.MessageBox(str(error), i18n.text("message.lint_error"), wx.OK | wx.ICON_ERROR, self)

    def _show_results(self, diagnostics, cancelled=False):
        self._diagnostics = list(diagnostics)
        for editor in self._editors():
            editor.clear_diagnostics()
            current = Path(getattr(editor, "file_path", "")).resolve()
            for item in diagnostics:
                candidate = Path(item.file)
                candidate = (self._root / candidate).resolve() if self._root and not candidate.is_absolute() else candidate.resolve()
                if candidate == current:
                    editor.mark_diagnostic(item.line, item.column, severity=item.severity,
                                           message=item.message)
        self.diagnostics.set_diagnostics(diagnostics)
        self.case_tree.set_diagnostics(diagnostics)
        self.workflow_pane.set_diagnostics(diagnostics)
        self._set_status_counts(self.diagnostics.counts())
        self.SetStatusText(i18n.text("status.cancelled") if cancelled else i18n.text("status.ready"), 0)
        if not self.diagnostics.selected():
            self._show_summary()

    def run_lint_sync(self):
        editor = self._active_editor()
        if not editor:
            return []
        relative = (editor.file_path.relative_to(self._root).as_posix()
                    if self._root and editor.file_path.is_relative_to(self._root) else editor.file_path.name)
        results = lint_text(editor.GetText(), relative).diagnostics
        self._show_results(results)
        return results

    def _on_diagnostic(self, item, activate=False):
        if not item:
            self._show_summary()
            return
        self.details.show_diagnostic(item)
        if activate:
            path = Path(item.file)
            if self._root and not path.is_absolute():
                path = self._root / path
            if path.is_file():
                self.open_file(path)
                editor = self._active_editor()
                if editor:
                    editor.goto_line(item.line)

    def _open_doc_item(self, item):
        url = getattr(item, "source_url", "")
        if allowed_documentation_url(url):
            webbrowser.open(url)

    def _apply_fix(self, item, safe_fix):
        editor = self._active_editor()
        if not editor or not isinstance(safe_fix, dict):
            return
        if Path(getattr(item, "file", "")).resolve() != Path(editor.file_path):
            return
        replacement = safe_fix.get("replacement")
        if replacement is None:
            return
        start = max(0, int(safe_fix.get("start", 0)))
        end = max(start, int(safe_fix.get("end", start)))
        editor.SetTargetStart(start)
        editor.SetTargetEnd(end)
        editor.ReplaceTarget(str(replacement))

    def _remember(self, path):
        self._recent = [str(path)] + [item for item in self._recent if item != str(path)]
        self._recent = self._recent[:10]
        self.welcome.set_recent(self._recent)
        self._refresh_recent_menu()

    def _remove_recent(self, raw):
        self._recent = [item for item in self._recent if item != str(raw)]
        self.welcome.set_recent(self._recent)
        self._refresh_recent_menu()

    def _refresh_recent_menu(self):
        if not hasattr(self, "recent_menu"):
            return
        for item in self.recent_menu.GetMenuItems():
            self.recent_menu.Delete(item.GetId())
        for raw in self._recent:
            ident = wx.NewIdRef()
            self.recent_menu.Append(ident, Path(raw).name)
            self.Bind(wx.EVT_MENU, lambda _event, value=raw: self.open_recent(value), id=ident)

    def _schedule_auto_lint(self, _editor):
        if self._auto_lint:
            if hasattr(self, "_auto_timer"):
                self._auto_timer.Stop()
            self._auto_timer = wx.CallLater(self._preferences["debounce_ms"], self.lint_current)

    def toggle_auto_lint(self):
        self._auto_lint = not self._auto_lint
        self._preferences["auto_lint"] = self._auto_lint

    def show_workflow(self):
        if self._root is None:
            self._open_case_dialog()
            return
        self.workflow_pane.set_case(self._root)
        self.toggle_pane("details", False)
        self.toggle_pane("workflow", True)

    def _save_catalog_state(self, state):
        write_catalog_preferences(self._config, state)
        self._config.Flush()

    def command_catalog(self):
        data_path = Path(__file__).resolve().parents[1] / "data" / "command_catalog.json"

        def load():
            try:
                raw = json.loads(data_path.read_text(encoding="utf-8"))
                legacy = raw if isinstance(raw, list) else raw.get("commands", [])
            except (OSError, ValueError) as exc:
                wx.CallAfter(self._work_failed, exc)
            else:
                records = build_records(self._registry, legacy)
                wx.CallAfter(self._show_browser_records, records)

        threading.Thread(target=load, daemon=True, name="openfoam-command-catalog").start()

    def _show_browser_records(self, records):
        self._catalog_commands = list(records)
        self.catalog_pane.set_records(self._catalog_commands)
        self.toggle_pane("catalog", True)

    def _show_catalog(self, commands):
        self._catalog_commands = list(commands)
        self.catalog_pane.set_commands(self._catalog_commands)
        self.toggle_pane("catalog", True)
