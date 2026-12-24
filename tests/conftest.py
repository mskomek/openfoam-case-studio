"""Shared GUI test application lifetime."""

from __future__ import annotations

import pytest


@pytest.fixture(scope="session")
def wx_app():
    """Keep one wx application alive across GUI test modules."""
    wx = pytest.importorskip("wx")
    app = wx.App(False)
    wx.App.SetInstance(app)
    return app
