# W11 — FunctionObjects and post-processing (`postProcess`) inventory (HY4 Flash, round 5)

Status: PASS (documented contracts; no runtime execution)

## Done
- ESI v2312 `functionObject` entries added: `forces`, `forceCoeffs`, `fieldAverage`, `wallShearStress`, `yPlus` (joining evidenced `probes`), plus `utility` `postProcess` with documented `-func` and `-funcs` options.
- Foundation 12 entries added: `foamPostProcess` (`-list`), `controlDict.functionsInclude` (`#includeFunc`), `probes`, `internalProbes`, `forceCoeffsIncompressible`, `forcesIncompressible`. Edition separation preserved: ESI `postProcess` vs Foundation `foamPostProcess`; ESI `system/functions` included via `#include "functions"` from `controlDict`, Foundation 12 uses `#includeFunc` / `system/functions`.
- `core/render/catalog.py`: `render_function_object` and `render_function_include` produce evidence-gated declarative blocks with official provenance and safe token/list validation.
- `core/studio/readiness.py`: `_post_step` checks edition-appropriate function inclusion and probes `fields`/`probeLocations` only for probe-style objects.

## Not done / limits
- Not all catalog function objects (e.g. `surfaces`, `sets`, `streamlines`, `Q`, `vorticity`, `CourantNo`, `surfaceFieldValue`, `volFieldValue`) have exact-version signature entries yet; left unresolved rather than inventing parameters.
- No local OpenFOAM runtime.

## Proof
- `tests/test_w10_w12_catalog.py::test_w11_function_objects_postprocess_and_edition_separation`.
- `registry_cli validate`: PASS.

## Sources (opened directly, 2026-12-23/24; facts only, no copied manual/GPLv3 source)
- https://doc.openfoam.com/2312/tools/post-processing/function-objects/
- https://doc.openfoam.com/2312/tools/post-processing/utilities/postProcess/
- https://doc.openfoam.com/2312/tools/post-processing/function-objects/forces/{forces,forceCoeffs}/
- https://doc.openfoam.com/2312/tools/post-processing/function-objects/field/{fieldAverage,wallShearStress,yPlus}/
- https://doc.cfd.direct/openfoam/user-guide-v12/post-processing-cli
- https://doc.cfd.direct/openfoam/user-guide-v12/post-processing-functionality
