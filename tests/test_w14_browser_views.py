from __future__ import annotations

import pytest

from openfoam_case_studio.core.ontology import (
    build_records, build_search_index, filter_index, filter_records, group_records,
)
from openfoam_case_studio.core.registry import load_registry

pytest.importorskip("wx")

from openfoam_case_studio.gui import i18n  # noqa: E402
from openfoam_case_studio.gui.catalog_pane import CatalogPane  # noqa: E402
from openfoam_case_studio.gui.preferences import (  # noqa: E402
    read_catalog_preferences, write_catalog_preferences,
)


def _records():
    registry = load_registry()
    legacy = [{"name": "legacyOnlyUtility", "category": "Legacy",
               "source": "https://doc.openfoam.com/2312/"}]
    return build_records(registry, legacy)


def test_w14_full_catalog_covers_all_registry_packs_and_unclassified_legacy():
    registry = load_registry()
    records = _records()
    total = sum(len(pack.entries) for pack in registry.packs)
    assert len([item for item in records if item["edition"]]) == total
    assert any(item["name"] == "legacyOnlyUtility" and item["unclassified"] for item in records)
    for item in records:
        if item["edition"]:
            assert item["branch"] and item["category"]
            if item["source_url"]:
                assert item["source_url"].startswith("https://")
    assert any(item["stage_id"] == "Unclassified" for item in records)
    assert sum(len(items) for key, items in group_records(records, "workflow")
               if key == "Unclassified") > 0


def test_w14_filters_and_views_never_hide_unclassified_records():
    records = _records()
    esi = filter_records(records, view="workflow", edition="esi")
    assert all(item["edition"] in {"esi", ""} for item in esi)
    assert any(item["unclassified"] for item in esi)
    v2312 = filter_records(records, view="dictionary", release="esi:v2312")
    assert all(item["release"] in {"v2312", ""} for item in v2312)
    assert any(item["name"] == "legacyOnlyUtility" for item in v2312)
    categories = filter_records(records, view="az", category="utility")
    assert all(item["category"] in {"utility", "Unclassified"} for item in categories)
    groups = group_records(esi, "workflow")
    assert groups[-1][0] == "Unclassified"
    assert sum(len(items) for _key, items in groups) == len(esi)
    tree_groups = group_records(records, "dictionary")
    assert {key for key, _items in tree_groups} == {"0/", "constant/", "system/", "CLI", "Unclassified"}


def test_w16_indexed_search_matches_full_filter_and_handles_large_catalog():
    records = _records()
    expanded = records * 8
    index = build_search_index(expanded)
    for query in ("simplefoam", "v2312", "boundary", "missing-term"):
        expected = filter_records(expanded, view="az", query=query)
        observed = filter_index(index, view="az", query=query)
        assert observed == expected
    assert len(index) == len(expanded)


def test_w16_catalog_controls_have_accessible_names(wx_app):
    frame = __import__("wx").Frame(None)
    pane = CatalogPane(frame, lambda _name: None)
    pane.set_records(_records())
    assert pane.search.GetName()
    assert pane.tree.GetName()
    assert pane.list.GetName()
    assert all(choice.GetName() for choice in pane.filters.choices.values())
    assert pane.insert_button.GetName()
    assert pane.insert_edit_button.GetName()
    pane.Destroy()
    frame.Destroy()


def test_w14_native_browser_views_filters_and_preference_persistence(wx_app, tmp_path):
    import wx

    frame = wx.Frame(None)
    pane = CatalogPane(frame, lambda _name: None)
    pane.set_records(_records())
    assert pane.list.GetItemCount() > 0
    initial = pane.filters.state()
    assert initial["view"] == "workflow"

    pane.filters.set_state({"view": "dictionary", "edition": "esi",
                            "release": "esi:v2312", "category": ""})
    pane._on_filters_changed(pane.filters.state())
    assert pane.filters.state()["view"] == "dictionary"
    assert all("ESI v2312" in pane.list.GetItem(row, 2).GetText()
               or "Unknown" in pane.list.GetItem(row, 2).GetText()
               for row in range(pane.list.GetItemCount()))

    pane.filters.set_state({"view": "az", "edition": "", "release": "", "category": ""})
    pane._on_filters_changed(pane.filters.state())
    names = [pane.list.GetItem(row, 0).GetText() for row in range(pane.list.GetItemCount())]
    assert names == sorted(names, key=str.casefold)
    assert "legacyOnlyUtility" in names

    pane.set_language()
    i18n.set_language("tr")
    pane.set_language()
    assert pane.filters.state()["view"] == "az"
    assert pane.filters.labels["view"].GetLabel() == "Görünüm"
    i18n.set_language("en")
    pane.set_language()

    config_path = str(tmp_path / "browser.ini")
    config = wx.FileConfig("BrowserTests", "Codex", config_path, "", wx.CONFIG_USE_LOCAL_FILE)
    write_catalog_preferences(config, pane.filters.state())
    config.Flush()
    restored = wx.FileConfig("BrowserTests", "Codex", config_path, "", wx.CONFIG_USE_LOCAL_FILE)
    assert read_catalog_preferences(restored) == pane.filters.state()
    pane.Destroy()
    frame.Destroy()


def test_catalog_release_filter_matches_edition_qualified_release():
    records = build_records(load_registry())
    esi_v2312 = filter_records(records, release="esi:v2312")
    assert len(esi_v2312) > 0
    assert all(item["edition"] == "esi" and item["release"] == "v2312" for item in esi_v2312)
    f12 = filter_records(records, release="foundation:12")
    assert len(f12) > 0
    assert all(item["edition"] == "foundation" and item["release"] == "12" for item in f12)


def test_catalog_filter_bar_fits_within_350px_pane(wx_app):
    import wx

    frame = wx.Frame(None, size=wx.Size(350, 480))
    pane = CatalogPane(frame, lambda _name: None)
    pane.set_records(build_records(load_registry()))
    frame.SetClientSize(wx.Size(350, 480))
    pane.SetSize(frame.GetClientSize())
    pane.Layout()
    pane.filters.Layout()
    bar_width = pane.filters.GetClientSize().width
    assert bar_width > 0
    for key in ("view", "edition", "release", "category"):
        label = pane.filters.labels[key]
        choice = pane.filters.choices[key]
        assert label.GetSize().width >= label.GetBestSize().width
        assert label.GetPosition().x + label.GetSize().width <= bar_width
        assert choice.GetPosition().x + choice.GetSize().width <= bar_width
    pane.Destroy()
    frame.Destroy()


def test_catalog_auto_syncs_to_toolbar_release_unless_user_overrides(wx_app, tmp_path, monkeypatch):
    import wx
    import openfoam_case_studio.gui.frame as frame_module

    cfg_path = str(tmp_path / "autosync.ini")
    monkeypatch.setattr(
        frame_module.wx,
        "Config",
        lambda *_a, **_k: wx.FileConfig("AutoSyncTest", "Test", cfg_path, "",
                                        wx.CONFIG_USE_LOCAL_FILE),
    )
    frame = frame_module.OpenFoamFrame()
    try:
        assert frame.catalog_pane.filters.state()["edition"] == "esi"
        assert frame.catalog_pane.filters.state()["release"] == "esi:v2312"

        frame.release_choice.SetStringSelection("Foundation 12")
        frame.on_release_changed()
        assert frame.catalog_pane.filters.state()["edition"] == "foundation"
        assert frame.catalog_pane.filters.state()["release"] == "foundation:12"

        # Explicit user filter choice is preserved on subsequent toolbar changes.
        explicit = frame.catalog_pane.filters.state()
        explicit["edition"] = "esi"
        explicit["release"] = "esi:v2406"
        frame.catalog_pane.filters.set_state(explicit)
        frame.catalog_pane._on_filters_changed(frame.catalog_pane.filters.state())

        frame.release_choice.SetStringSelection("ESI v2312")
        frame.on_release_changed()
        assert frame.catalog_pane.filters.state()["edition"] == "esi"
        assert frame.catalog_pane.filters.state()["release"] == "esi:v2406"
    finally:
        frame.Destroy()
        wx_app.ProcessPendingEvents()
