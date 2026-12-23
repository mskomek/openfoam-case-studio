"""W08: ESI v2312-v2506 release facts, version boundaries and linter integration."""

from __future__ import annotations

import json
from pathlib import Path

from openfoam_case_studio.core.lint import lint_case, lint_text
from openfoam_case_studio.core.registry import load_registry
from openfoam_case_studio.core.version_facts import (
    ESI_ORDER, load_version_facts, version_boundary_findings,
)

ROOT = Path(__file__).resolve().parents[1]
PACKS = ROOT / "src/openfoam_case_studio/data/packs"
DIFF = ROOT / "reports/case-builder/W08/official-source-diff.json"


def test_w08_four_esi_release_announcements_are_recorded_and_isolated():
    facts = load_version_facts()
    assert ESI_ORDER == ("v2312", "v2406", "v2412", "v2506")
    for release in ESI_ORDER:
        info = facts["esi_releases"][release]
        source = facts["sources"][info["announcement"]]
        assert source["edition"] == "esi" and source["release"] == release
        assert "openfoam.com/news/main-news/openfoam-" + release in source["url"]
    registry = load_registry(PACKS)
    assert registry.require("esi.v2406.utility.createViewFactors",
                            edition="esi", release="v2406")["sources"][0]["url"].endswith("openfoam-v2406")
    assert registry.require("esi.v2412.fvScheme.zoneBlended",
                            edition="esi", release="v2412")["sources"][0]["url"].endswith("openfoam-v2412")
    assert registry.require("esi.v2506.functionObject.fieldStatistics",
                            edition="esi", release="v2506")["sources"][0]["url"].endswith("openfoam-v2506")
    assert registry.get("esi.v2406.utility.createViewFactors",
                        edition="esi", release="v2312") is None


def test_w08_version_boundaries_emit_diagnostics_with_official_source():
    findings = version_boundary_findings("esi", "v2312", "createViewFactors\n")
    assert findings and findings[0]["url"].endswith("openfoam-v2406")
    assert "introduced in esi v2406" in findings[0]["message"]
    findings13 = version_boundary_findings("esi", "v2312", "zoneBlended\n")
    assert findings13 and findings13[0]["url"].endswith("openfoam-v2412")
    before = lint_text("createViewFactors\n", "system/controlDict", release="v2312").diagnostics
    after = lint_text("createViewFactors\n", "system/controlDict", release="v2406").diagnostics
    assert any("created" not in item.message and "introduced in esi v2406" in item.message
               for item in before)
    assert not any("introduced in esi v2406" in item.message for item in after)
    assert all("openfoam.com/news" in item.source_url for item in before
               if "introduced in esi v2406" in item.message)


def test_w08_official_source_diff_report_exists_and_cites_opened_urls():
    data = json.loads(DIFF.read_text(encoding="utf-8"))
    facts = load_version_facts()
    assert data["schema_version"] == 1
    assert set(data["releases"]) == set(ESI_ORDER)
    urls = {source["url"] for source in facts["sources"].values()}
    for release in ESI_ORDER:
        assert data["releases"][release]["source_url"] in urls
    for item in data["changes"]:
        assert item["source_url"] in urls
        assert item["edition"] == "esi"


def test_w08_lint_case_accepts_all_esi_releases(tmp_path):
    from openfoam_case_studio.core.studio.starter_cases import build_starter_case
    files = build_starter_case("simpleFoam", edition="esi", release="v2312")
    for release in ESI_ORDER:
        case = tmp_path / release
        for rel, text in files.items():
            target = case / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        run = lint_case(case, release=release)
        assert run.scanned_files >= 5
