from __future__ import annotations

import pytest

from openfoam_case_studio.core.ontology import build_records, filter_records, group_records
from openfoam_case_studio.core.registry import load_registry

pytest.importorskip("wx")

from openfoam_case_studio.gui import i18n  # noqa: E402
from openfoam_case_studio.gui.catalog_pane import CatalogPane  # noqa: E402
from openfoam_case_studio.gui.preferences import (  # noqa: E402
    read_catalog_preferences, write_catalog_preferences,
)


@pytest.fixture(scope="module")
def wx_app():
    import wx

    app = wx.App(False)
    yield app
    app.ExitMainLoop()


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
