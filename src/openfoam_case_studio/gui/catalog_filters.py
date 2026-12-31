"""Persistent view and edition/release/category filter bar for the browser (W14)."""

from __future__ import annotations

import wx

from openfoam_case_studio.core.version_facts import ESI_ORDER, FOUNDATION_ORDER
from . import i18n
from .catalog_helpers import format_catalog_count, is_record_verified

__all__ = [
    "CatalogFilterBar",
    "EDITIONS",
    "RELEASES",
    "VIEWS",
    "format_catalog_count",
    "is_record_verified",
]

VIEWS = ("workflow", "dictionary", "az")
EDITIONS = ("", "esi", "foundation")
RELEASES = (("", ""),) + tuple(("esi", rel) for rel in ESI_ORDER) + tuple(
    ("foundation", rel) for rel in FOUNDATION_ORDER)


class CatalogFilterBar(wx.Panel):
    def __init__(self, parent, on_change=None):
        super().__init__(parent)
        self._on_change = on_change
        self._categories: list[str] = []
        sizer = wx.FlexGridSizer(2, 4, self.FromDIP(4), self.FromDIP(6))
        sizer.AddGrowableCol(1, 1)
        sizer.AddGrowableCol(3, 1)
        self.labels: dict[str, wx.StaticText] = {}
        self.choices: dict[str, wx.Choice] = {}
        for key in ("view", "edition", "release", "category"):
            self.labels[key] = wx.StaticText(self)
            self.choices[key] = wx.Choice(self, style=wx.CB_SORT if key == "category" else 0)
            self.choices[key].SetMinSize(self.FromDIP(wx.Size(60, -1)))
            self.choices[key].SetName(i18n.text(f"access.catalog_filter_{key}"))
            sizer.Add(self.labels[key], 0, wx.ALIGN_CENTER_VERTICAL)
            sizer.Add(self.choices[key], 1, wx.EXPAND | wx.ALIGN_CENTER_VERTICAL)
            self.choices[key].Bind(wx.EVT_CHOICE, self._changed)
        self.SetSizer(sizer)
        self.set_language()

    def set_language(self):
        for key in ("view", "edition", "release", "category"):
            self.labels[key].SetLabel(i18n.text(f"catalog.filter_{key}"))
            self.choices[key].SetName(i18n.text(f"access.catalog_filter_{key}"))
        state = self.state()
        self._populate_view()
        self._populate_edition()
        self._populate_release()
        self._populate_category()
        self.set_state(state)
        self.Layout()

    def _populate_view(self):
        choice = self.choices["view"]
        choice.Clear()
        for view in VIEWS:
            choice.Append(i18n.text(f"catalog.view_{view}"))

    def _populate_edition(self):
        choice = self.choices["edition"]
        choice.Clear()
        for edition in EDITIONS:
            label = i18n.text("filter.all") if not edition else i18n.text(f"catalog.edition_{edition}")
            choice.Append(label)

    def _populate_release(self):
        choice = self.choices["release"]
        choice.Clear()
        choice.Append(i18n.text("filter.all"))
        for edition, release in RELEASES[1:]:
            choice.Append(f"{i18n.text(f'catalog.edition_{edition}')} {release}")

    def set_categories(self, categories: list[str]):
        self._categories = sorted(set(categories))
        self._populate_category()

    def _populate_category(self):
        choice = self.choices["category"]
        selected = choice.GetStringSelection() if choice.GetSelection() >= 0 else ""
        choice.Clear()
        choice.Append(i18n.text("filter.all"))
        for category in self._categories:
            choice.Append(category)
        index = choice.FindString(selected)
        choice.SetSelection(index if index >= 0 else 0)

    def state(self) -> dict[str, str]:
        view_idx = self.choices["view"].GetSelection()
        edition_idx = self.choices["edition"].GetSelection()
        release_idx = self.choices["release"].GetSelection()
        category_idx = self.choices["category"].GetSelection()
        return {
            "view": VIEWS[view_idx] if 0 <= view_idx < len(VIEWS) else "workflow",
            "edition": EDITIONS[edition_idx] if 0 <= edition_idx < len(EDITIONS) else "",
            "release": (f"{RELEASES[release_idx][0]}:{RELEASES[release_idx][1]}"
                        if 0 <= release_idx < len(RELEASES) and RELEASES[release_idx][1] else ""),
            "category": (self._categories[category_idx - 1]
                         if 0 < category_idx <= len(self._categories) else ""),
        }

    def set_state(self, state: dict[str, str]):
        view = state.get("view", "workflow")
        if view in VIEWS:
            self.choices["view"].SetSelection(VIEWS.index(view))
        edition = state.get("edition", "")
        if edition in EDITIONS:
            self.choices["edition"].SetSelection(EDITIONS.index(edition))
        release = state.get("release", "")
        wanted = tuple(release.split(":", 1)) if release else ("", "")
        if wanted in RELEASES:
            self.choices["release"].SetSelection(RELEASES.index(wanted))
        category = state.get("category", "")
        index = self.choices["category"].FindString(category) if category else -1
        self.choices["category"].SetSelection(index if index >= 0 else 0)

    def _changed(self, _event):
        if self._on_change:
            self._on_change(self.state())
