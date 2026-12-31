"""Targeted tests for smart, description-aware, separator- and camelCase-tolerant search."""

from __future__ import annotations

import pytest

from openfoam_case_studio.core.ontology import (
    build_records,
    build_search_index,
    filter_index,
)
from openfoam_case_studio.core.registry import load_registry


def _registry_records() -> list[dict]:
    return build_records(load_registry())


def _names(records: list[dict]) -> set[str]:
    return {str(item.get("name", "")) for item in records}


def test_filter_index_smart_queries_on_real_registry_records():
    records = _registry_records()
    index = build_search_index(records)

    assert len(filter_index(index, query="")) == len(records)
    assert len(filter_index(index, query="   ")) == len(records)
    assert filter_index(index, query="---") == []

    # Separator-tolerant + camelCase-aware matching
    check_mesh = _names(filter_index(index, query="check_mesh"))
    assert "checkMesh" in check_mesh

    surface_feature_snake = _names(filter_index(index, query="surface_feature"))
    surface_feature_space = _names(filter_index(index, query="surface feature"))
    assert "surfaceFeatureExtract" in surface_feature_snake
    assert "surfaceFeatureExtract" in surface_feature_space

    multi_region = _names(filter_index(index, query="multi_region"))
    assert "chtMultiRegionSimpleFoam" in multi_region
    assert "chtMultiRegionFoam" in multi_region

    write_control = _names(filter_index(index, query="write_control"))
    assert "writeControl" in write_control

    mesh_hits = _names(filter_index(index, query="mesh"))
    for expected in ("blockMesh", "checkMesh", "extrudeMesh"):
        assert expected in mesh_hits

    heat_transfer = _names(filter_index(index, query="heat transfer"))
    assert "chtMultiRegionFoam" in heat_transfer
    heat_transfer_camel = _names(filter_index(index, query="heatTransfer"))
    assert "chtMultiRegionFoam" in heat_transfer_camel

    turbulence = _names(filter_index(index, query="turbulence"))
    assert "momentumTransport" in turbulence
    assert "turbulenceProperties.RAS" in turbulence


def test_filter_index_matches_description_parameters_and_stage_metadata():
    custom_records = [
        {
            "name": "customSolver",
            "command": "customThermalSolver",
            "category": "solver",
            "stage_id": "solve",
            "stage_label": "Solve & Monitor",
            "stage_order": 5,
            "branch": "CLI",
            "target_file": "system/fvSolution",
            "edition": "esi",
            "release": "v2312",
            "description": "Conjugate heat transfer solver for buoyant multi-region cavities.",
            "parameters": [
                {"name": "maxCo", "description": "Maximum Courant number limit"},
                {"name": "nOuterCorrectors", "description": "PIMPLE outer loop iterations"},
            ],
        },
        {
            "name": "customMeshUtil",
            "category": "utility",
            "stage_id": "mesh",
            "stage_order": 2,
            "branch": "CLI",
            "target_file": "system/blockMeshDict",
            "edition": "esi",
            "release": "v2312",
            "description": "Generates structured hexahedral cells and writes mesh topology.",
            "parameters": {"writeFormat": "ASCII or binary mesh output format"},
        },
    ]
    index = build_search_index(custom_records)

    # Description-only keyword queries
    assert _names(filter_index(index, query="conjugate buoyant")) == {"customSolver"}
    assert _names(filter_index(index, query="hexahedral topology")) == {"customMeshUtil"}
    assert _names(filter_index(index, query="write_mesh")) == {"customMeshUtil"}

    # Parameter name & description queries (camelCase + snake_case)
    assert _names(filter_index(index, query="courant limit")) == {"customSolver"}
    assert _names(filter_index(index, query="outer_correctors")) == {"customSolver"}
    assert _names(filter_index(index, query="write_format")) == {"customMeshUtil"}
    assert _names(filter_index(index, query="binary output")) == {"customMeshUtil"}

    # Stage label & command field matching
    assert _names(filter_index(index, query="thermal_solver")) == {"customSolver"}
    assert _names(filter_index(index, query="solve monitor")) == {"customSolver"}


def test_catalog_pane_smart_search_ergonomics(wx_app):
    wx = pytest.importorskip("wx")
    from openfoam_case_studio.gui.catalog_pane import CatalogPane

    records = _registry_records()
    records.append(
        {
            "name": "alphaCustomEntry",
            "entry_id": "test.alphaCustomEntry",
            "category": "solver",
            "kind": "solver",
            "edition": "esi",
            "release": "v2312",
            "target_file": "system/controlDict",
            "branch": "system/",
            "stage_id": "solve",
            "stage_order": 5,
            "verification_status": "documented",
            "source_url": "",
            "description": "Unique acoustic cavitation compressibility diagnostic.",
            "parameters": ["cavitationThreshold"],
            "unclassified": False,
        }
    )

    frame = wx.Frame(None)
    pane = CatalogPane(
        frame,
        lambda _name: None,
        initial_state={"view": "workflow", "edition": "all", "release": "all", "category": "all"},
    )
    try:
        pane.set_records(records)

        def visible_names_for(query: str) -> set[str]:
            pane.search.SetValue(query)
            pane._filter()
            return {str(item.get("name", "")) for item in pane._visible} | {
                pane.list.GetItem(row, 0).GetText()
                for row in range(pane.list.GetItemCount())
            }

        assert "checkMesh" in visible_names_for("check_mesh")
        assert "surfaceFeatureExtract" in visible_names_for("surface_feature")
        multi = visible_names_for("multi_region")
        assert "chtMultiRegionSimpleFoam" in multi
        assert "chtMultiRegionFoam" in multi
        mesh = visible_names_for("mesh")
        assert {"blockMesh", "checkMesh", "extrudeMesh"}.issubset(mesh)
        assert "momentumTransport" in visible_names_for("turbulence")
        assert "chtMultiRegionFoam" in visible_names_for("heatTransfer")
        assert visible_names_for("acoustic cavitation") == {"alphaCustomEntry"}
        assert visible_names_for("cavitation_threshold") == {"alphaCustomEntry"}
    finally:
        pane.Destroy()
        frame.Destroy()
        wx_app.ProcessPendingEvents()
