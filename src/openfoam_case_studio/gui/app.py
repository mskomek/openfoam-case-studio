"""wx application entry point."""

from __future__ import annotations

import sys

import wx

from .frame import OpenFoamFrame


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    app = wx.App(False)
    frame = OpenFoamFrame(initial_path=args[0] if args else None)
    frame.Show()
    app.MainLoop()
    return 0
