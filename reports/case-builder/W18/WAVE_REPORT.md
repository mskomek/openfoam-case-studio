# W18 — Offline packaging, CLI and Plugin API v1 exports

Status: PARTIAL.

## Done

- Strengthened the existing export contract regression to check API v1 for both payloads and that listed payload files are not Python code. Existing tests also verify each manifest file size and SHA-256, both stable plugin identifiers, and the existing payload versions.
- Added an Unreleased changelog entry for the registry report and plugin contract coverage.

## Not verified

- Offline wheel build, isolated `--no-index --no-deps` installation, installed CLI smoke, two-payload export, plugin-host validator, and export hash checks: NOT_RUN this round. The only authorized test runner failed before pytest (`CreateFileMapping ... Win32 error 5`).
- Plugin payload versions were not bumped; project instructions prohibit version bumps in this round.

