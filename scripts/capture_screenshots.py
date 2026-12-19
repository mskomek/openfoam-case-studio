"""Capture main, welcome, Case Setup, catalog, and Turkish UI states."""

from __future__ import annotations

import sys
from pathlib import Path

import wx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))



def _window_bitmap(frame):
    """Render the frame itself, never the screen behind or on top of it.

    Copying from the screen would record whatever other window happens to cover
    the frame (browser tabs, chats), which must never end up in published docs.
    On Windows PrintWindow asks the window to paint itself into our bitmap.
    """
    if sys.platform != "win32":
        raise SystemExit("Screenshot capture is supported on Windows only.")
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    hwnd = frame.GetHandle()
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    bitmap = wx.Bitmap(width, height)
    memory = wx.MemoryDC(bitmap)
    pw_renderfullcontent = 0x00000002
    if not user32.PrintWindow(hwnd, memory.GetHandle(), pw_renderfullcontent):
        memory.SelectObject(wx.NullBitmap)
        raise SystemExit("PrintWindow failed; screenshot not written.")
    memory.SelectObject(wx.NullBitmap)
    # Windows 10/11 frames carry invisible resize borders on the left, right and bottom.
    border = max(0, (frame.GetSize().width - frame.GetClientSize().width) // 2)
    return bitmap.GetSubBitmap(wx.Rect(border, 0, width - 2 * border, height - border))

def capture(app, frame, name, diagnostic=None):
    _settle(app, frame)
    if diagnostic is not None:
        frame.details.show_diagnostic(diagnostic)
        frame.details.Layout()
        frame.details.Refresh()
        frame.details.Update()
        wx.YieldIfNeeded()
        for control in frame.details.card.GetChildren():
            control.Refresh()
            control.Update()
    _window_bitmap(frame).SaveFile(
        str(ROOT / "docs" / "screenshots" / name), wx.BITMAP_TYPE_PNG)


def _settle(app, frame):
    frame.Layout()
    frame._aui.Update()
    frame.Raise()
    for _ in range(15):
        app.ProcessPendingEvents()
        wx.YieldIfNeeded()
        wx.MilliSleep(60)
    for window in (frame, frame.center, frame.tree, frame.notebook,
                   frame.diagnostics, frame.details, frame.workflow_pane,
                   frame.catalog_pane, frame.GetToolBar()):
        if window:
            window.Refresh()
            window.Update()


def main() -> int:
    from openfoam_case_studio.gui.frame import OpenFoamFrame

    app = wx.App(False)
    case = ROOT / "tests" / "fixtures" / "simple_case"
    fixture = case / "system" / "controlDict"
    frame = OpenFoamFrame(initial_path=case)
    frame.Show()
    frame.reset_layout()
    frame.set_language("en")
    frame.toggle_pane("workflow", False)
    frame.toggle_pane("catalog", False)
    frame.toggle_pane("details", True)
    frame.toggle_pane("diagnostics", True)
    frame.toggle_pane("case", True)
    _settle(app, frame)
    frame.open_file(fixture)
    frame._sync_center()
    diagnostics = frame.run_lint_sync()
    if diagnostics:
        frame.diagnostics.list.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
        frame._on_diagnostic(diagnostics[0])
    capture(app, frame, "main-window.png", diagnostics[0] if diagnostics else None)

    frame.show_workflow()
    frame.toggle_pane("case", False)
    frame.toggle_pane("diagnostics", False)
    frame._aui.GetPane("workflow").BestSize(frame.FromDIP(wx.Size(620, 600)))
    frame._aui.Update()
    frame.workflow_pane._apply_form()
    frame.workflow_pane.build_preview()
    capture(app, frame, "case-setup.png")
    frame.toggle_pane("workflow", False)
    frame.toggle_pane("details", True)
    frame.toggle_pane("case", False)
    frame.toggle_pane("diagnostics", False)
    frame.command_catalog()
    for _ in range(80):
        app.ProcessPendingEvents()
        wx.YieldIfNeeded()
        if frame.catalog_pane.list.GetItemCount():
            break
        wx.MilliSleep(50)
    if frame.catalog_pane.list.GetItemCount():
        frame.catalog_pane.list.SetItemState(0, wx.LIST_STATE_SELECTED,
                                             wx.LIST_STATE_SELECTED)
        frame.catalog_pane._select(None)
    capture(app, frame, "command-catalog.png")

    while frame.notebook.GetPageCount():
        frame.notebook.DeletePage(0)
    frame._sync_center()
    frame.toggle_pane("workflow", False)
    frame.toggle_pane("catalog", False)
    frame.toggle_pane("case", True)
    frame.toggle_pane("details", False)
    frame.toggle_pane("diagnostics", False)
    capture(app, frame, "welcome.png")

    frame.Close()
    app.Yield()
    frame = OpenFoamFrame(initial_path=case)
    frame.Show()
    frame.reset_layout()
    frame.set_language("tr")
    frame.open_file(fixture)
    frame.toggle_pane("details", True)
    frame.toggle_pane("diagnostics", True)
    frame.toggle_pane("case", True)
    frame.toggle_pane("workflow", False)
    frame.toggle_pane("catalog", False)
    diagnostics = frame.run_lint_sync()
    if diagnostics:
        frame.diagnostics.list.SetItemState(0, wx.LIST_STATE_SELECTED, wx.LIST_STATE_SELECTED)
        frame._on_diagnostic(diagnostics[0])
    capture(app, frame, "turkish-ui.png", diagnostics[0] if diagnostics else None)
    frame.Close()
    app.Yield()
    for path in sorted((ROOT / "docs" / "screenshots").glob("*.png")):
        print(path.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
