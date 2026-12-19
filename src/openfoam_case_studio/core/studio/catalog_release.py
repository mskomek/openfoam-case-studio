"""Release-specific inventory facade for the Case Studio catalog."""

from __future__ import annotations

from openfoam_case_studio.core.openfoam_core.release_support import release_profile

from .catalog_inventory import inventory as inventory_v2312


def inventory_for_release(release: str) -> tuple[dict, ...]:
    """Return source-backed inventory rows for the requested supported release.

    Future releases must add their own source-backed profile. They do not
    inherit the v2312 inventory implicitly.
    """
    release_profile(release)
    if release != "v2312":
        raise ValueError(f"OpenFOAM release {release!r} is not supported")
    return tuple(inventory_v2312())


def coverage_for_release(release: str) -> dict:
    """Summarize only the declared profile, without implying full release coverage."""
    profile = release_profile(release)
    rows = inventory_for_release(release)
    return {
        "release": release,
        "profile": profile["feature_level"],
        "declared_commands": len(profile["commands"]),
        "inventory_rows": len(rows),
        "solvers": profile["solvers"],
    }

