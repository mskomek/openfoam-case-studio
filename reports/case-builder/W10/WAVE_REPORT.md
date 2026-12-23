# W10 — Boundary conditions (`0/` fields and wall functions) inventory (HY4 Flash, round 5)

Status: PASS (documented field dimensions/BC contracts; no runtime execution)

## Done
- `src/openfoam_case_studio/data/packs/esi/v2312/entries.json`: 13 documented `boundaryCondition` entries (`fixedValue`, `zeroGradient`, `noSlip`, `slip`, `inletOutlet`, `pressureInletOutletVelocity`, `totalPressure`, `fixedFluxPressure`, `kqRWallFunction`, `epsilonWallFunction`, `nutkWallFunction`, `symmetryPlane`, `empty`) with required keys and documented defaults (`lowReCorrection false`, `phi phi`, `U U`, `psi none`).
- `src/openfoam_case_studio/data/packs/foundation/12/entries.json`: 7 documented Foundation 12 `boundaryCondition` entries (`inletOutlet`, `totalPressure`, `prghTotalPressure`, `pressureInletOutletVelocity`, `fixedFluxPressure`, `noSlip`, `zeroGradient`) from the exact-version user guide.
- `src/openfoam_case_studio/core/render/catalog.py`: evidence-gated `render_boundary_condition` validates patch names, list values, `uniform` prefixes, scalar/vector tokens and documented choices; returns official provenance.
- `core/lint.py` token-based `dimension_exponents` retained (HO4); tests cover correct and wrong values of every `FIELD_DIMS` entry.

## Not done / limits
- No local OpenFOAM runtime; entries are documented, not `runtime_verified`.
- Foundation 11/13 BC tables not extended this round; ESI `omegaWallFunction` exact-version page returned 404 and was left unresolved rather than guessed.

## Proof
- `tests/test_w10_w12_catalog.py::test_w10_boundary_condition_entries_and_render` and `test_ho4_dimension_checks_every_field_correct_and_wrong`.
- `registry_cli validate`: PASS (`esi.v2312` 72/58, `foundation.12` 39/16).

## Sources (opened directly, 2026-12-23/24; facts only, no copied manual/GPLv3 source)
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/derived/general/{fixedValue,zeroGradient}/
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/derived/wall/{noSlip,slip,kqRWallFunction,epsilonWallFunction,nutkWallFunction}/
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/derived/outlet/pressureInletOutletVelocity/
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/derived/inletOutlet/totalPressure/
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/derived/inlet/fixedFluxPressure/
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/rtm/constraint/{symmetryPlane,empty}/
- https://doc.openfoam.com/2312/tools/processing/boundary-conditions/common-combinations/
- https://doc.cfd.direct/openfoam/user-guide-v12/derived-boundary-conditions
