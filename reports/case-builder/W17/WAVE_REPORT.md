# W17 — Registry quality gate and GPLv3 boundary

Status: PARTIAL.

## Done

- Added `openfoam-case-studio-registry-quality` / `python -m openfoam_case_studio.core.registry_quality` to write deterministic `coverage.json` and UTF-8 LF-only `unresolved.jsonl` artifacts.
- Coverage reports only verified local pack counts by edition, release, kind and verification status. The official denominator is explicitly null because a complete exact-version official inventory was not established.
- Unverified Registry records and ontology unresolved items are emitted as separate JSONL records. Loading the report inputs goes through the existing SHA-256 and Registry schema validators.
- Added a regression test for determinism, LF-only JSONL and truthful scope; test result NOT_RUN because the Windows11 runner failed before pytest.

## GPLv3 boundary

Registry payloads retain short factual metadata and original summaries. This wave did not copy source code or manual passages. Release pages identify the separate ESI/OpenCFD and Foundation distributions; the report does not treat their inventories as interchangeable.

## Gate

- Target VM test `tests/test_registry_quality_report.py`: NOT_RUN, `vmtest.sh` exited before pytest with Git Bash `CreateFileMapping ... Win32 error 5`.
- Generated coverage/unresolved artifact comparison: NOT_RUN.
- Full Registry quality audit: PARTIAL; this report is not evidence of complete source-by-source validation.

