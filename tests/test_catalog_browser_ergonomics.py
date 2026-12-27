"""Non-wx unit tests for Catalog Browser ergonomic helpers and EN/TR i18n parity."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from openfoam_case_studio.gui.catalog_helpers import (
    format_catalog_count,
    is_record_verified,
)

LOCALES_DIR = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "openfoam_case_studio"
    / "locales"
)


@pytest.mark.parametrize(
    ("record", "expected"),
    [
        ({"name": "simpleFoam", "verification_status": "documented"}, True),
        ({"name": "blockMesh", "verification_status": "runtime_verified"}, True),
        ({"name": "draftCmd", "verification_status": "draft-only"}, False),
        (
            {
                "name": "draftWithUrl",
                "verification_status": "draft-only",
                "source_url": "https://doc.openfoam.com/2312/",
            },
            False,
        ),
        ({"name": "unverifiedCmd", "verification_status": "unverified"}, False),
        ({"name": "unknownCmd", "verification_status": "unknown"}, False),
        (
            {"name": "legacyWithUrl", "source_url": "https://doc.openfoam.com/2312/"},
            True,
        ),
        (
            {
                "name": "legacyEmptyStatus",
                "verification_status": "",
                "source_url": "https://doc.openfoam.com/2312/",
            },
            True,
        ),
        ({"name": "legacyNoUrl", "source_url": ""}, False),
        ({"name": "legacyWhitespaceUrl", "source_url": "   "}, False),
        ({}, False),
    ],
)
def test_is_record_verified(record: dict, expected: bool):
    assert is_record_verified(record) is expected


def test_format_catalog_count_en_and_tr():
    en = json.loads((LOCALES_DIR / "en.json").read_text(encoding="utf-8"))
    tr = json.loads((LOCALES_DIR / "tr.json").read_text(encoding="utf-8"))

    assert format_catalog_count(12, 40, en["catalog.match_count"]) == "Showing 12 of 40"
    assert format_catalog_count(0, 0, en["catalog.match_count"]) == "Showing 0 of 0"
    assert (
        format_catalog_count(12, 40, tr["catalog.match_count"])
        == "40 kayıttan 12 gösteriliyor"
    )
    assert (
        format_catalog_count(0, 0, tr["catalog.match_count"])
        == "0 kayıttan 0 gösteriliyor"
    )


def test_catalog_ergonomics_i18n_key_parity():
    en = json.loads((LOCALES_DIR / "en.json").read_text(encoding="utf-8"))
    tr = json.loads((LOCALES_DIR / "tr.json").read_text(encoding="utf-8"))

    assert set(en.keys()) == set(tr.keys())
    required_keys = (
        "catalog.verified_only",
        "catalog.match_count",
        "access.catalog_verified_only",
    )
    for key in required_keys:
        assert key in en and en[key].strip()
        assert key in tr and tr[key].strip()
