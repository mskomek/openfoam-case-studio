"""Sourced OpenFOAM workflow ontology and usage-order engine (W13).

The ontology is declarative data backed by exact-version official sources
opened during research. It never invokes OpenFOAM or invents parameters.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

ONTOLOGY_FILE = Path(__file__).resolve().parents[2] / "data" / "workflow_ontology.json"
FIELD_NAMES = frozenset({
    "U", "p", "p_rgh", "k", "epsilon", "omega", "nut", "T", "alpha.water",
})


@lru_cache(maxsize=2)
def load_ontology(path: str | Path | None = None) -> dict[str, Any]:
    target = Path(path) if path is not None else ONTOLOGY_FILE
    return json.loads(target.read_text(encoding="utf-8"))


def stages() -> list[dict[str, Any]]:
    return sorted(load_ontology()["stages"], key=lambda item: item["order"])


def stage_ids() -> list[str]:
    return [item["stage_id"] for item in stages()]


def stage_by_id(stage_id: str) -> dict[str, Any] | None:
    return next((item for item in stages() if item["stage_id"] == stage_id), None)


def stage_label(stage_id: str, language: str = "en") -> str:
    stage = stage_by_id(stage_id)
    if stage is None:
        return stage_id
    return stage.get(language, stage["en"])


def source_url(source_id: str) -> str:
    return str(load_ontology()["sources"].get(source_id, {}).get("url", ""))


def provenance_for(source_ids: list[str] | tuple[str, ...]) -> list[dict[str, str]]:
    """Return project provenance records for the given ontology source ids."""
    sources = load_ontology()["sources"]
    accessed = load_ontology()["accessed_utc"]
    return [{"source_id": sid, "url": src["url"], "locator": src["locator"],
             "accessed_utc": src.get("accessed_utc", accessed),
             "edition": src["edition"], "release": src["release"]}
            for sid in source_ids if (src := sources.get(sid))]


def stage_provenance(stage_id: str) -> list[dict[str, str]]:
    stage = stage_by_id(stage_id)
    return provenance_for(stage["sources"]) if stage else []


def edition_contract(edition: str) -> dict[str, Any]:
    data = load_ontology()["edition_contracts"]
    if edition not in data:
        raise ValueError(f"unknown edition {edition!r}; expected one of {sorted(data)}")
    return dict(data[edition])


def stages_for_command(command: str) -> list[str]:
    name = str(command).strip()
    return [item["stage_id"] for item in stages() if name in item["commands"]]


def order_commands(commands: list[str] | tuple[str, ...]) -> list[str]:
    """Sort commands into documented workflow order; unknown commands keep relative order last."""
    ranked = {stage_id: index for index, stage_id in enumerate(stage_ids())}

    def key(item: tuple[int, str]) -> tuple[int, int]:
        original, name = item
        hits = [ranked[s] for s in stages_for_command(name)]
        return (min(hits), original) if hits else (len(ranked) + 1, original)

    return [name for _original, name in sorted(enumerate(commands), key=key)]


def validate_sequence(commands: list[str] | tuple[str, ...]) -> list[str]:
    """Return human-readable ordering violations against the documented stage order."""
    ranked = {stage_id: index for index, stage_id in enumerate(stage_ids())}
    violations: list[str] = []
    best: dict[str, tuple[int, str]] = {}
    for position, command in enumerate(commands):
        hits = [ranked[s] for s in stages_for_command(command)]
        if not hits:
            continue
        order = min(hits)
        for earlier_command, (earlier_order, earlier_position) in best.items():
            if earlier_order > order:
                violations.append(
                    f"'{command}' (stage {order + 1}) follows '{earlier_command}' "
                    f"(stage {earlier_order + 1}) at position {earlier_position + 1}")
        previous = best.get(command)
        if previous is None or order < previous[0]:
            best[command] = (order, position)
    return violations


def tree_branch(entry: dict[str, Any]) -> str:
    """Classify a registry/catalog record into a Dictionary Tree branch."""
    target = str(entry.get("target_file", "") or "").strip()
    kind = str(entry.get("kind", "") or "").strip()
    key_path = str(entry.get("key_path", "") or "").strip()
    if target.startswith(("0/", "0.orig/")) or target in FIELD_NAMES or kind == "boundaryCondition":
        return "0/"
    if target.startswith("constant/"):
        return "constant/"
    if target.startswith("system/"):
        return "system/"
    if kind in {"utility", "solver"} or not target or target == "*":
        return "CLI"
    if key_path:
        return "Unclassified"
    return "Unclassified"


def classify_entry(entry: dict[str, Any]) -> dict[str, str]:
    """Return workflow stage, dictionary-tree branch and category for one record."""
    target = str(entry.get("target_file", "") or "").strip()
    kind = str(entry.get("kind", "") or "").strip()
    name = str(entry.get("key_path") or entry.get("name") or "").strip()
    category = str(entry.get("category") or kind or "").strip()
    stages = stages_for_command(name) if kind in {"utility", "solver"} or not target else []
    if not stages and target.startswith("0/"):
        stages = ["fields"]
    elif not stages and target.startswith(("constant/")):
        stages = ["physics"] if kind != "boundaryCondition" else ["fields"]
    elif not stages and target.startswith("system/"):
        if "decomposeParDict" in target:
            stages = ["parallel"]
        elif "blockMeshDict" in target or "snappyHexMeshDict" in target or "topoSetDict" in target:
            stages = ["mesh"]
        elif "functions" in target:
            stages = ["post"]
        else:
            stages = ["physics"]
    elif not stages and kind == "boundaryCondition":
        stages = ["fields"]
    elif not stages and kind == "solver":
        stages = ["solve"]
    elif not stages and kind == "dictionary" and (name == "FoamFile" or target == "*"):
        stages = ["physics"]
    return {
        "stage_id": stages[0] if stages else "Unclassified",
        "branch": tree_branch(entry),
        "category": category or "Unclassified",
    }
