"""Exact-version and edition facts backed by official sources opened during research (W07-W09)."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

EVIDENCE_FILE = Path(__file__).resolve().parents[1] / "data" / "version_evidence.json"
ESI_ORDER = ("v2312", "v2406", "v2412", "v2506")
FOUNDATION_ORDER = ("11", "12", "13")
SUPPORTED = {("esi", release) for release in ESI_ORDER} | {
    ("foundation", release) for release in FOUNDATION_ORDER
}
DOC_BASE = {
    "esi": "https://doc.openfoam.com/2312/",
    "foundation": "https://doc.cfd.direct/openfoam/user-guide-v12/",
}


@lru_cache(maxsize=4)
def load_version_facts(path: str | Path | None = None) -> dict[str, Any]:
    """Load the canonical version-evidence JSON; no network or runtime dependency."""
    target = Path(path) if path is not None else EVIDENCE_FILE
    return json.loads(target.read_text(encoding="utf-8"))


def source_record(source_id: str, facts: dict[str, Any] | None = None) -> dict[str, Any]:
    data = facts or load_version_facts()
    return dict(data["sources"][source_id])


def provenance_for(source_ids: list[str] | tuple[str, ...],
                   facts: dict[str, Any] | None = None) -> list[dict[str, str]]:
    data = facts or load_version_facts()
    return [{"url": src["url"], "locator": src["locator"],
             "accessed_utc": src.get("accessed_utc", data["accessed_utc"]),
             "source_id": sid}
            for sid in source_ids if (src := data["sources"].get(sid))]


def release_docs_url(edition: str, release: str) -> str:
    """Primary official documentation URL for the exact edition/release."""
    facts = load_version_facts()
    if edition == "esi":
        info = facts["esi_releases"].get(release, {})
        return info.get("doc_tree") or facts["sources"][info["announcement"]]["url"]
    if edition == "foundation":
        key = f"f{release}-controldict"
        if key in facts["sources"]:
            return facts["sources"][key]["url"]
    return DOC_BASE.get(edition, "https://www.openfoam.com/")


def solver_spec(name: str, *, edition: str = "esi",
                release: str = "v2312") -> dict[str, Any] | None:
    """Return the documented solver contract for ESI (v2312-v2506) or a Foundation solver module."""
    facts = load_version_facts()
    if edition == "esi" and release in ESI_ORDER:
        return facts["esi_v2312_solvers"].get(name)
    if edition == "foundation" and release in FOUNDATION_ORDER:
        modules = {
            "incompressibleFluid": (["U", "p"], "kinematic"),
            "fluid": (["U", "p", "T"], "absolute"),
            "incompressibleVoF": (["U", "p", "p_rgh", "alpha.water"], "absolute"),
            "incompressibleFluidNetwork": (["U", "p"], "kinematic"),
        }
        if name in modules:
            fields, pressure = modules[name]
            return {"category": "foundation-module", "regime": "transient",
                    "pressure": pressure, "fields": fields, "turbulence": "RAS",
                    "ddt": "Euler", "algorithm": "PIMPLE",
                    "sources": [f"f{release}-running", f"f{release}-controldict"]}
    return None


def _version_index(edition: str) -> tuple[str, ...]:
    return ESI_ORDER if edition == "esi" else FOUNDATION_ORDER


def version_boundary_findings(edition: str, release: str, text: str,
                              file: str = "") -> list[dict[str, str]]:
    """Detect references to items added after or removed before the active release."""
    facts = load_version_facts()
    order = _version_index(edition)
    if release not in order:
        return []
    current = order.index(release)
    findings: list[dict[str, str]] = []
    for boundary in facts["version_boundaries"]:
        if boundary["edition"] != edition:
            continue
        item = boundary["item"]
        introduced = boundary.get("introduced_in")
        removed = boundary.get("removed_in")
        too_early = (introduced is not None and introduced in order
                     and current < order.index(introduced))
        too_late = (removed is not None and removed in order
                    and current >= order.index(removed))
        if not (too_early or too_late):
            continue
        name = Path(item).name if "/" in item else item
        if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", text):
            continue
        sources = provenance_for(boundary["sources"], facts)
        why = (f"introduced in {edition} {introduced}" if too_early
               else f"replaced in {edition} {removed}")
        findings.append({
            "item": item,
            "message": f"'{name}' {why}; not applicable to {edition} {release}.",
            "url": sources[0]["url"] if sources else "",
            "source_id": boundary["sources"][0],
        })
    return findings


def distribution_conflicts(edition: str, text: str, file: str = "") -> list[str]:
    """Return human-readable cross-distribution contract mismatches for one dictionary."""
    facts = load_version_facts()
    other = "foundation" if edition == "esi" else "esi"
    contract = facts["distribution_contracts"][edition]
    foreign = facts["distribution_contracts"][other]
    name = Path(file).name
    messages: list[str] = []
    if name == "controlDict":
        if re.search(r"(?m)^\s*application\s+\S+\s*;", text) and edition == "foundation":
            messages.append("controlDict uses 'application', which is ESI syntax; Foundation uses 'solver'.")
        if re.search(r"(?m)^\s*solver\s+\S+\s*;", text) and edition == "esi":
            messages.append("controlDict uses 'solver', which is Foundation syntax; ESI uses 'application'.")
        if edition == "esi" and re.search(r"(?m)^\s*foamRun\b", text):
            messages.append("ESI controlDict does not use the Foundation foamRun module selector.")
    if edition == "esi" and re.search(r"(?m)^\s*(physicalProperties|momentumTransport)\s*;", text):
        messages.append("Foundation-only property file keyword found in an ESI case.")
    if edition == "foundation" and re.search(r"(?m)^\s*transportModel\s+\S+\s*;", text):
        messages.append("ESI transportModel keyword found in a Foundation case; use momentumTransport/physicalProperties.")
    if edition == "foundation" and re.search(r"(?m)^\s*simulationType\s+\S+\s*;", text) \
            and name == "turbulenceProperties":
        messages.append("ESI constant/turbulenceProperties found in a Foundation case; use constant/momentumTransport.")
    if edition == "esi" and name == "momentumTransport":
        messages.append("Foundation constant/momentumTransport found in an ESI case; use constant/turbulenceProperties.")
    if edition == "esi" and name == "physicalProperties":
        messages.append("Foundation constant/physicalProperties found in an ESI case; use constant/transportProperties.")
    if edition == "esi" and re.search(r"(?m)^\s*fvModels\s*\{", text):
        messages.append("Foundation fvModels block found in an ESI case; ESI uses constant/fvOptions.")
    if edition == "foundation" and re.search(r"(?m)^\s*fvOptions\s*\{", text):
        messages.append("ESI fvOptions block found in a Foundation case; Foundation uses fvModels/fvConstraints.")
    # Reported contract filenames are kept in the API for provenance/tests.
    _ = (contract["transport_file"], foreign["transport_file"])
    return messages
