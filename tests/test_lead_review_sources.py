"""Catalogue facts and controls corrected after comparing every entry with its official source."""

import hashlib
import json
from pathlib import Path

import pytest

import openfoam_case_studio
from openfoam_case_studio.core.registry import load_registry

REGISTRY = load_registry()
PACKS = Path(openfoam_case_studio.__file__).parent / "data/packs"


def _param(entry_id, name):
    edition, release = entry_id.split(".")[:2]
    entry = REGISTRY.require(entry_id, edition=edition, release=release)
    return next(item for item in entry["parameters"] if item["name"] == name)


def test_pack_checksums_match_the_bytes_git_stores():
    # A checksum taken over CRLF bytes passes on one PC and fails on every clean checkout.
    manifests = sorted(PACKS.glob("*/*/manifest.json"))
    assert len(manifests) == 7
    for manifest in manifests:
        for name, expected in json.loads(manifest.read_text(encoding="utf-8"))["files"].items():
            data = (manifest.parent / name).read_bytes()
            assert b"\r" not in data, name
            assert hashlib.sha256(data).hexdigest() == expected


def test_example_values_are_not_reported_as_defaults():
    assert _param("esi.v2312.functionObject.forces", "writeFields")["default_value"] == "no"
    for name in ("liftDir", "dragDir"):
        axis = _param("esi.v2312.functionObject.forceCoeffs", name)
        assert axis["required"] is True and axis["default_value"] is None


@pytest.mark.parametrize("release", ["11", "12", "13"])
def test_physical_properties_viscosity_model_has_no_default(release):
    entry_id = f"foundation.{release}.keyword.physicalProperties.viscosityModel"
    entry = REGISTRY.require(entry_id, edition="foundation", release=release)
    assert entry["default_value"] is None
    assert _param(entry_id, "viscosityModel")["default_value"] is None


def test_insert_dialog_can_switch_a_setting_off():
    wx = pytest.importorskip("wx")
    from openfoam_case_studio.gui.insert_dialog import InsertEntryDialog

    app = wx.GetApp() or wx.App(False)
    frame = wx.Frame(None)
    entry = REGISTRY.require("esi.v2312.keyword.snappyHexMeshDict.mergePatchFaces",
                             edition="esi", release="v2312")
    try:
        with InsertEntryDialog(frame, entry, REGISTRY, edition="esi", release="v2312",
                               target_file=entry["target_file"]) as dialog:
            control = dialog._controls["mergePatchFaces"][0]
            assert dialog._values() == {}
            for index, value in ((1, "yes"), (2, "no")):
                control.SetSelection(index)
                dialog._revalidate()
                assert dialog._values() == {"mergePatchFaces": value}
                assert f"{value};" in dialog.preview.GetValue()
    finally:
        frame.Destroy()
        app.ProcessPendingEvents()
