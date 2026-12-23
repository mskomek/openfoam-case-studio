# W03 — Independent second-pass audit (AUDIT)

- Reviewer: HY4 Flash (same-agent second pass; independent from implementation pass)
- Reviewed working tree: `D:/Projeler/studio-loop-worktrees/openfoam` (uncommitted R2 changes)
- Scope: Registry v2 schema integrity, SHA-256 manifest verification, ESI/Foundation isolation, legacy migration, source provenance, security, line limits and wx-free core.

| Bulgu | Önem | Kanıt ve etki | Çözüm | Retest |
|---|---|---|---|---|
| W03-A1 | Medium | `src/openfoam_case_studio/core/registry/schema.py` initially compared an entry source with the full manifest provenance dict; more specific entry locators (e.g. `4.2.3 The data file header` vs `4.2 Basic input/output file format`) caused every evidenced entry to fail validation. | Compare `source_id`, `url` and `accessed_utc`; allow entry locators to be more specific within the declared manifest URL. | `load_registry()` loads `esi.v2312` (8) and `foundation.12` (16); deterministic direct checks pass. |
| W03-A2 | Medium | `target_file` accepted arbitrary single-line strings including `../outside/controlDict`, which could mislead downstream file resolution. | Enforce `*` (header wildcard), `""` (command entries only), or a relative case path without `..`, empty or dot segments. | Added `test_entry_validation_enforces_mandatory_fields_and_evidence_gating` traversal case; direct check passes. |
| W03-A3 | Low | Legacy migration raised `RegistryError` for unsafe names while `test_registry_v2.py` expected `SchemaError`. | Test assertion aligned with the actual public `RegistryError` contract; no production weakening. | Direct test execution passes. |
| W03-A4 | Low | `validate_manifest` alone cannot detect an entry source that is absent from manifest provenance; that check belongs to `verify_pack`. | Manifest validation test now covers bad algorithm/version/pack_id/edition; unregistered provenance is tested through `verify_pack`. | Direct test execution passes. |

Data and scope verification:
- Every `sources` URL and manifest provenance URL in `data/packs/foundation/12/` was opened in round 2 against the exact Foundation OpenFOAM v12 documentation (`doc.cfd.direct/openfoam/user-guide-v12/*`, plus the v12 tutorial controlDict whose header states `Version: 12`).
- `data/packs/esi/v2312/` asserts no keyword, parameter or default facts: its 8 entries are backward-compatible unverified stubs migrated from `command_catalog.json`, with release identity sourced to `https://dl.openfoam.com/source/v2312/`. ESI and Foundation packs are disjoint; `Registry.require` raises `EditionMismatchError` on cross-edition lookup.
- All `default_value` and `choices` values in `foundation/12/entries.json` are directly documented on the cited v12 pages; no GPL source or manual text was copied.
- Core package has no `wx` or network imports; all new Python files are below the 450-line limit (max 246 lines).
- Plugin API v1 exports and locale catalogs are untouched; no new GUI strings introduced.

**Karar:** PASS (full VM gate 189 passed, Ruff clean — see `WAVE_REPORT.md`)
