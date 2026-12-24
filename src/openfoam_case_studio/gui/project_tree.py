"""Case tree with a file filter, severity badges, and background scans."""

from __future__ import annotations

import threading
from pathlib import Path

import wx

from openfoam_case_studio.core.case_io import discover_case_files
from . import i18n
from .tree_support import TreeContextMenu, TreeExpansionMemory


class CaseTree(wx.Panel):
    def __init__(self, parent, on_open, on_status):
        super().__init__(parent)
        self._on_open = on_open
        self._on_status = on_status
        self._announce = True
        self._scanning = False
        self.root_path: Path | None = None
        self._cancel = threading.Event()
        self._paths = {}
        self._items = {}
        self.show_all_files = False
        self.filter_toggle = wx.CheckBox(self, label=i18n.text("tree.show_all"))
        self.filter_toggle.Bind(wx.EVT_CHECKBOX, self._toggle_filter)
        self.tree = wx.TreeCtrl(self, style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT)
        self.tree.SetName(i18n.text("access.case_tree"))
        self.tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._activate)
        self.context_menu = TreeContextMenu(self.tree)
        self.expansion = TreeExpansionMemory(self.tree)
        self.tree.SetDropTarget(_FileDrop(self))
        self._images = wx.ImageList(self.FromDIP(16), self.FromDIP(16))
        self._icon = {}
        for key, art in (("folder", wx.ART_FOLDER), ("file", wx.ART_NORMAL_FILE),
                         ("error", wx.ART_ERROR), ("warning", wx.ART_WARNING),
                         ("info", wx.ART_INFORMATION)):
            bitmap = wx.ArtProvider.GetBitmap(art, wx.ART_OTHER,
                                              wx.Size(self.FromDIP(16), self.FromDIP(16)))
            self._icon[key] = self._images.Add(bitmap)
        self.tree.AssignImageList(self._images)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.filter_toggle, 0, wx.EXPAND | wx.ALL, self.FromDIP(5))
        layout.Add(self.tree, 1, wx.EXPAND)
        self.SetSizer(layout)

    def scan(self, folder: str | Path, announce: bool = True):
        """List the case files; announce=False keeps the current status message."""
        # A quiet scan that replaces an announced one must still report its result.
        self._announce = announce or (self._scanning and self._announce)
        self._scanning = True
        self.root_path = Path(folder).resolve()
        self._cancel.set()
        self._cancel = threading.Event()
        cancel, base = self._cancel, self.root_path
        if announce:
            wx.CallAfter(self._report, i18n.text("status.scanning"))
        threading.Thread(target=self._scan_worker, args=(base, cancel), daemon=True,
                         name="openfoam-case-scan").start()

    def _report(self, message):
        if self and not self._cancel.is_set():
            self._on_status(message)

    def cancel(self):
        self._cancel.set()

    def _scan_worker(self, base: Path, cancel: threading.Event):
        if self.show_all_files:
            paths = discover_case_files(base)
        else:
            paths = [path for path in discover_case_files(base)
                     if path.relative_to(base).parts[0] in {"0", "constant", "system"}
                     or path.name in {"Allrun", "Allclean"}
                     or path.suffix.lower() in {".sh", ".foam"}]
        if not cancel.is_set():
            wx.CallAfter(self._populate, base, paths)

    def _populate(self, base: Path, paths):
        if not self or base != self.root_path:
            return
        expanded = self.expansion.capture()
        was_empty = not self.tree.GetRootItem().IsOk()
        self.tree.DeleteAllItems()
        root = self.tree.AddRoot(base.name or str(base), self._icon["folder"])
        nodes = {(): root}
        self._paths = {}
        self._items = {}
        for path in paths:
            parts = Path(path).relative_to(base).parts
            parent, walked = root, ()
            for index, part in enumerate(parts):
                walked += (part,)
                if walked not in nodes:
                    image = self._icon["file"] if index == len(parts) - 1 else self._icon["folder"]
                    nodes[walked] = self.tree.AppendItem(parent, part, image)
                parent = nodes[walked]
            self._paths[parent] = Path(path)
            self._items[Path(path).resolve()] = parent
        self.expansion.apply(expanded)
        if was_empty:
            self.tree.Expand(root)
            self.expansion.keys.add(())
        self._scanning = False
        if self._announce:
            self._on_status(i18n.text("tree.files_found").format(count=len(paths)))

    def set_diagnostics(self, diagnostics):
        if not self.root_path:
            return
        for item in self._items.values():
            self.tree.SetItemImage(item, self._icon["file"])
        priorities = {"info": 1, "warning": 2, "error": 3}
        by_path = {}
        for diagnostic in diagnostics:
            raw = Path(diagnostic.file) if diagnostic.file else Path()
            candidate = raw if raw.is_absolute() else self.root_path / raw
            candidate = candidate.resolve()
            if priorities.get(diagnostic.severity, 0) > priorities.get(by_path.get(candidate, ""), 0):
                by_path[candidate] = diagnostic.severity
        for path, severity in by_path.items():
            item = self._items.get(path)
            if item:
                self.tree.SetItemImage(item, self._icon.get(severity, self._icon["file"]))

    def set_language(self):
        self.filter_toggle.SetLabel(i18n.text("tree.show_all"))
        self.tree.SetName(i18n.text("access.case_tree"))

    def _toggle_filter(self, _event):
        self.show_all_files = self.filter_toggle.GetValue()
        if self.root_path:
            self.scan(self.root_path)

    def _activate(self, event):
        path = self._paths.get(event.GetItem())
        if path:
            self._on_open(path)


class _FileDrop(wx.FileDropTarget):
    def __init__(self, panel):
        super().__init__()
        self.panel = panel

    def OnDropFiles(self, _x, _y, filenames):
        for filename in filenames:
            path = Path(filename)
            self.panel.scan(path) if path.is_dir() else self.panel._on_open(path)
        return True
