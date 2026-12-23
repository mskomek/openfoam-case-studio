# W03 — OpenFOAM Registry v2 schema (ESI/Foundation) and migration

Status: PASS (native VM core + GUI verification from this round)
Start SHA: `5672684` (R1 head; base `1d0bea8`)

## Implemented
- `src/openfoam_case_studio/core/registry/schema.py`: Registry v2 manifest and entry validation with strict required-field sets, allowed enums (`edition`, `kind`, `verification_status`, `parameter_status`, `default_status`, `value_type`), source cross-references, evidence gating, relative `target_file` traversal guard and SHA-256 hex validation.
- `src/openfoam_case_studio/core/registry/pack.py`: `verify_pack` with SHA-256 comparison (`hmac.compare_digest`), declared/present file-set equality, duplicate `entry_id` rejection, `checksums` manifest, `Registry` with strict edition/release isolation (`EditionMismatchError`), `load_registry` discovering `data/packs/<edition>/<release>/`.
- `src/openfoam_case_studio/core/registry/migration.py`: backward-compatible `migrate_legacy_catalog` and `migrate_legacy_file` mapping `command_catalog.json` to unverified v2 entries with `sources: []`, `parameter_status: "unknown"` and no defaults or parameters.
- Seed packs verified by SHA-256 manifests:
  - `data/packs/foundation/12/`: 16 evidenced entries (FoamFile header, 14 controlDict keywords, `foamRun` CLI), 5 exact-version Foundation v12 provenance sources.
  - `data/packs/esi/v2312/`: 8 migrated unverified legacy command stubs, 1 official v2312 release-directory provenance source; zero claimed keyword/default facts.
- `src/openfoam_case_studio/core/registry_cli.py`: `openfoam-case-studio-registry validate` reports pack checksums/counts and optional legacy migration.
- `pyproject.toml`: package-data includes `data/packs/*/*/*.json` for offline installs; new console script declared; version unchanged (0.4.0), no new dependency.

## Sources opened this round (direct official URLs)
- ESI exact release: `https://dl.openfoam.com/source/v2312/` (release directory identity only).
- ESI documentation context (not used as v2312 keyword evidence): `https://www.openfoam.com/documentation/overview`, `https://www.openfoam.com/documentation/user-guide`, `https://www.openfoam.com/documentation/user-guide/2-openfoam-cases/2.1-file-structure-of-openfoam-cases`, `https://www.openfoam.com/documentation/user-guide/2-openfoam-cases/2-2-basic-inputoutput-file-format`, `https://www.openfoam.com/documentation/user-guide/3-running-applications`, `https://www.openfoam.com/documentation/user-guide/3-running-applications/3-1-running-applications`, `https://www.openfoam.com/documentation/user-guide/4-mesh-generation-and-conversion/4.3-mesh-generation-with-the-blockmesh-utility`, `https://www.openfoam.com/documentation/user-guide/6-solving/6.1-time-and-data-inputoutput-control`.
- Foundation v12 exact-version sources recorded in `data/packs/foundation/12/manifest.json`: `https://doc.cfd.direct/openfoam/user-guide-v12/basic-file-format`, `.../controldict`, `.../running-applications`, `.../case-file-structure`, and `https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/tutorials/incompressibleFluid/pitzDaily/system/controlDict` (header states `Version: 12`). Accessed `2026-12-23`.

## Tests and evidence
- New test file `tests/test_registry_v2.py`: pack verification, edition isolation, corrupted/extra files, bad manifest algorithm/version/pack_id/edition, unregistered provenance, mandatory entry fields, unverified evidence gating, path traversal rejection, legacy migration 8/8, registry CLI validate.
- Local deterministic direct execution of all W03 test functions (pytest's VM gate bypassed only for fast local feedback): PASS.
- `.venv/Scripts/python.exe -m ruff check .`: All checks passed!
- Targeted VM gate (`bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh tests/test_registry_v2.py tests/test_render_engine.py`): 21 passed in 0.26 s.
- Full VM gate (`bash D:/Projeler/studio-loop-worktrees/_loop/vmtest.sh`): GUI 30 passed in 19.81 s, core 159 passed in 2.65 s (189 passed total = 168 R1 baseline + 21 new); `core rc=0 gui rc=0`.
- Plugin API v1 export: `.venv/Scripts/python.exe -m openfoam_case_studio.plugin_export --out <temp>` succeeded; both declarative payloads unchanged.

## Not done / open problems
- `OPENFOAM_RUNTIME_NO-GO`: no OpenFOAM binary on this host; all validation is offline.
- ESI v2312 keyword/parameter/default inventory remains unverified by design; W06–W08 must populate it from exact-version official sources.
- No GUI strings added; EN/TR parity and Plugin API v1 payloads unchanged.
- GUI review items G1–G12 / O1–O10 are GUI-layer issues outside W03's core/data scope; deferred to GUI rounds 5, 7 and 8.

## Audit
`reports/case-builder/W03/AUDIT.md` — 4 findings (Medium/Low), all fixed and retested.
