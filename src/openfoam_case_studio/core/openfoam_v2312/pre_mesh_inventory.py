"""Exact-version ESI v2312 pre-processing and mesh inventory (W06)."""

from __future__ import annotations

import json
from pathlib import Path

DOC_ROOT = "https://doc.openfoam.com/2312/"
LOCAL_CATALOG = Path(__file__).resolve().parents[2] / "data" / "command_catalog.json"

INVENTORY: tuple[dict, ...] = (
    {"name": "blockMesh", "dictionary": "system/blockMeshDict",
     "status": "documented",
     "evidence": (DOC_ROOT + "fundamentals/command-line/",
                  DOC_ROOT + "tools/pre-processing/mesh/generation/blockMesh/blockmesh/"),
     "documented_options": ("-case", "-dict", "-merge-points", "-no-clean", "-region",
                            "-sets", "-time", "-verbose", "-write-vtk", "-doc", "-help"),
     "documented_keys": ("points", "edges", "blocks", "patches"),
     "summary": "Structured hexahedral generator; v2312 docs name points, edges, blocks and patches."},
    {"name": "snappyHexMesh", "dictionary": "system/snappyHexMeshDict",
     "status": "documented",
     "evidence": (DOC_ROOT + "tools/pre-processing/mesh/generation/snappyhexmesh/",
                  DOC_ROOT + "tools/pre-processing/mesh/generation/snappyhexmesh/quick-reference/"),
     "documented_options": ("-case", "-checkGeometry", "-decomposeParDict", "-dict",
                            "-dry-run", "-outFile", "-overwrite", "-parallel",
                            "-profiling", "-region", "-doc", "-help"),
     "documented_keys": ("castellatedMesh", "snap", "addLayers", "singleRegionName",
                         "mergePatchFaces", "keepPatches", "debug", "geometry",
                         "castellatedMeshControls", "snapControls", "addLayerControls",
                         "meshQualityControls"),
     "summary": "Parallel split-hex generator with castellation, snapping and layer phases."},
    {"name": "topoSet", "dictionary": "system/topoSetDict",
     "status": "documented",
     "evidence": (DOC_ROOT + "tools/pre-processing/mesh/manipulation/topoSet/",),
     "documented_options": ("-case", "-constant", "-decomposeParDict", "-dict",
                            "-latestTime", "-noSync", "-noZero", "-parallel",
                            "-region", "-time", "-doc", "-help"),
     "documented_keys": ("actions",),
     "summary": "Ordered set/zone actions using documented action, set and source families."},
    {"name": "surfaceTransformPoints", "dictionary": "",
     "status": "documented",
     "evidence": (DOC_ROOT + "tools/pre-processing/mesh/manipulation/surfaceTransformPoints/",),
     "documented_options": ("-case", "-auto-centre", "-centre", "-read-format",
                            "-read-scale", "-recentre", "-rollPitchYaw", "-rotate-x",
                            "-rotate-y", "-rotate-z", "-translate", "-write-format",
                            "-write-scale", "-yawPitchRoll", "-doc", "-help"),
     "documented_keys": (),
     "summary": "Surface geometry transform; positional input/output files are not rendered."},
    {"name": "surfaceFeatureExtract", "dictionary": "system/surfaceFeatureExtractDict",
     "status": "inventory_only",
     "evidence": (DOC_ROOT + "tools/pre-processing/mesh/generation/snappyhexmesh/",),
     "documented_options": (), "documented_keys": (),
     "summary": "Named in the v2312 snappyHexMesh workflow; exact-version signature not yet opened."},
    {"name": "checkMesh", "dictionary": "",
     "status": "inventory_only",
     "evidence": (DOC_ROOT + "fundamentals/command-line/",),
     "documented_options": (), "documented_keys": (),
     "summary": "v2312 tab completion lists option names; typed signatures are not evidenced."},
    {"name": "createPatch", "dictionary": "system/createPatchDict",
     "status": "inventory_only",
     "evidence": (), "documented_options": (), "documented_keys": (),
     "summary": "W06 target; no exact-version v2312 signature page opened this round."},
    {"name": "renumberMesh", "dictionary": "",
     "status": "inventory_only",
     "evidence": (), "documented_options": (), "documented_keys": (),
     "summary": "W06 target; no exact-version v2312 signature page opened this round."},
    {"name": "setFields", "dictionary": "system/setFieldsDict",
     "status": "inventory_only",
     "evidence": (), "documented_options": (), "documented_keys": (),
     "summary": "W06 target; named in the v2312 overset notes only."},
    {"name": "transformPoints", "dictionary": "",
     "status": "inventory_only",
     "evidence": (), "documented_options": (), "documented_keys": (),
     "summary": "W06 target; no exact-version v2312 signature page opened this round."},
    {"name": "mergeMeshes", "dictionary": "",
     "status": "inventory_only",
     "evidence": (), "documented_options": (), "documented_keys": (),
     "summary": "W06 target; no exact-version v2312 signature page opened this round."},
    {"name": "extrudeMesh", "dictionary": "system/extrudeMeshDict",
     "status": "inventory_only",
     "evidence": (), "documented_options": (), "documented_keys": (),
     "summary": "W06 target; no exact-version v2312 signature page opened this round."},
)


def local_catalog_names(path: str | Path | None = None) -> set[str]:
    source = Path(path) if path else LOCAL_CATALOG
    payload = json.loads(source.read_text(encoding="utf-8"))
    return {str(item["name"]) for item in payload}


def compare_with_local_catalog(path: str | Path | None = None) -> dict[str, list[str]]:
    names = local_catalog_names(path)
    documented = sorted(item["name"] for item in INVENTORY if item["status"] == "documented")
    inventory_only = sorted(item["name"] for item in INVENTORY if item["status"] == "inventory_only")
    return {"documented": documented, "inventory_only": inventory_only,
            "missing_from_local": sorted(set(item["name"] for item in INVENTORY) - names),
            "local_only": sorted(names - set(item["name"] for item in INVENTORY))}


def by_name(name: str) -> dict:
    for item in INVENTORY:
        if item["name"] == name:
            return item
    raise KeyError(name)
