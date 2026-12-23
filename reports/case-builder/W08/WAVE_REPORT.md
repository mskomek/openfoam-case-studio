# W08 — ESI version differences v2312–v2506 (HY4 Flash, round 4)

Status: PASS (release-note scope; exact-version keyword/default tables unresolved where no doc tree exists)

## Done
- Exact-version release announcement facts for `v2312`, `v2406`, `v2412`, `v2506` in `data/version_evidence.json` and `reports/case-builder/W08/official-source-diff.json`.
- Three separate SHA-256 verified packs without copying v2312: `esi.v2406` (3 documented entries), `esi.v2412` (2), `esi.v2506` (1), each with its own exact-version release-note provenance.
- `src/openfoam_case_studio/core/version_facts.py`: `version_boundary_findings` warns when an item introduced later or removed earlier is referenced under the active release; `core/lint.py` emits `OF-CROSS-001` with the official source URL.
- Wired release-aware lint into `lint_case`/`lint_text` and CLI `--release`.

## Not done / unresolved
- `https://doc.openfoam.com/` (opened 2026-12-23) publishes doc trees for 2212, 2306, 2312 and 2606 only. No exact-version `v2406`/`v2412`/`v2506` keyword/default tables are claimed; core solver signatures for those releases stay explicitly unasserted rather than copied from v2312.
- `develop.openfoam.com` upgrade-guide wiki URLs redirect to a sign-in page; not used as evidence.

## Proof
- `tests/test_w08_esi_versions.py`: 4 passed (four release announcements, pack isolation, boundary diagnostics with source URLs, JSON diff report, lint for all four releases).
- `registry_cli validate`: PASS for all seven packs.

## Sources (opened directly, 2026-12-23; facts only)
- https://www.openfoam.com/news/main-news/openfoam-v2312
- https://www.openfoam.com/news/main-news/openfoam-v2406
- https://www.openfoam.com/news/main-news/openfoam-v2412
- https://www.openfoam.com/news/main-news/openfoam-v2506
- https://doc.openfoam.com/
