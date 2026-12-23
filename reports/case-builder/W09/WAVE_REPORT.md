# W09 — OpenFOAM Foundation 11, 12, 13 and edition differences (HY4 Flash, round 4)

Status: PASS (documented structural contracts; no runtime execution)

## Done
- Separate SHA-256 verified Foundation packs `foundation.11`, `foundation.12` (expanded to 20 entries), `foundation.13`, each with exact-version user-guide/tutorial provenance.
- Documented `foamRun` CLI options (`-case`, `-solver`, `-parallel`, `-noFunctionObjects`), `controlDict.solver`, `constant/physicalProperties` (`nu`, `viscosityModel` default Newtonian) and `constant/momentumTransport` (`simulationType` laminar/RAS/LES, RAS `model`/`turbulence`).
- `core/version_facts.py`: `distribution_conflicts` detects ESI-only syntax in Foundation cases and vice versa (`application` vs `solver`, `transportModel`/`turbulenceProperties`/`fvOptions` vs `physicalProperties`/`momentumTransport`/`fvModels`); `core/lint.py` emits these as `OF-CROSS-001` with an edition-specific documentation URL.
- `core/studio/starter_cases.py` and `core/studio/readiness.py` support Foundation 11/12/13 `incompressibleFluid` starter cases with Foundation headers (no `version` field in FoamFile) and `foamRun -solver incompressibleFluid` Allrun.
- Foundation 13 boundary: `topoSet` replaced by rewritten mesh zones (release notes), modelled in `version_boundaries`.

## Not done / limits
- Only `incompressibleFluid` has a Foundation starter contract this round; `fluid`, `incompressibleVoF` and other modules remain unresolved for exact-version file contracts (no invented mandatory field lists).
- No local Foundation binary; static checks only.

## Proof
- `tests/test_w09_foundation_editions.py`: 8 passed (pack isolation, three Foundation starter cases ready and lint-clean, mismatch rules, version boundaries, readiness).
- `registry_cli validate`: PASS (`foundation.11` 6/6, `foundation.12` 20/10, `foundation.13` 6/6).

## Sources (opened directly, 2026-12-23; facts only, no copied manual/GPLv3 source)
- https://openfoam.org/release/{11,12,13}/
- https://doc.cfd.direct/openfoam/user-guide-v{11,12,13}/{case-file-structure,running-applications,controldict,turbulence,transport-rheology,basic-file-format}
- https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-{11,12,13}/master/tutorials/incompressibleFluid/pitzDaily/system/controlDict
