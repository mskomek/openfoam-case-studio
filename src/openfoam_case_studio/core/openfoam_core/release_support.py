"""Release profile boundary; v2312 is the initial supported target."""

from __future__ import annotations

CASE_STUDIO_EDITION = "OpenFOAM.com / ESI (OpenCFD)"

_V2312 = {
    "release": "v2312",
    "status": "supported-static",
    "source_tag": "OpenFOAM-v2312",
    "source_revision": "1d8f0d55f79e6488dae75e4b839e358a88af77b5",
    "feature_level": "static-editor-and-linter",
    "commands": ("simpleFoam", "icoFoam", "pimpleFoam", "blockMesh", "snappyHexMesh"),
    "solvers": ("icoFoam", "simpleFoam", "pimpleFoam", "chtMultiRegionSimpleFoam"),
    "typed_commands": frozenset({"blockMesh", "checkMesh", "snappyHexMesh", "decomposePar",
                                  "reconstructPar", "simpleFoam", "pimpleFoam", "icoFoam",
                                  "chtMultiRegionSimpleFoam", "postProcess", "foamToVTK",
                                  "surfaceFeatureExtract", "setFields", "probes", "forces",
                                  "forceCoeffs", "yPlus", "wallShearStress", "fieldAverage"}),
    "source_paths": {},
}


def supported_releases() -> tuple[str, ...]:
    return ("v2312",)


def linter_supports_release(release: str) -> bool:
    return release in supported_releases()


def release_profile(release: str) -> dict:
    if not linter_supports_release(release):
        raise ValueError(f"OpenFOAM release {release!r} is not supported; use v2312")
    return dict(_V2312)

