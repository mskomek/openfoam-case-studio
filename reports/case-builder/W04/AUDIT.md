# W04 — Independent second-pass audit (AUDIT)

- Reviewer: HY4 Flash (same-agent second pass; independent from implementation pass)
- Reviewed working tree: `D:/Projeler/studio-loop-worktrees/openfoam` (uncommitted R2 changes)
- Scope: evidence gating, fail-closed behaviour, injection/traversal safety, deterministic golden renders, provenance completeness, wx-free core, packaging and API v1 contract.

| Bulgu | Önem | Kanıt ve etki | Çözüm | Retest |
|---|---|---|---|---|
| W04-A1 | High | `core/registry_cli.py` used `dest="command"` for `add_subparsers` while `render-cli` and `render-allrun` also declared `--command`; argparse overwrote the action name, causing `render-cli` to fall through to the Allrun branch and iterate over characters of the command name. | Subparser destination renamed to `action`; all branches dispatch on `args.action`. | `render-cli` and `render-allrun` JSON outputs verified through the CLI entry point. |
| W04-A2 | Medium | `validate_scalar` accepts `0` and negative finite scalars (valid for `startTime` or `relTol`), but a test initially assumed `deltaT=0` would be rejected globally. | Test scoped to genuinely invalid/injection strings; added explicit `positive=True` validator test to expose the primitive for the numeric-field UI wave (W05/O5). | Direct test execution passes. |
| W04-A3 | Medium | `render-dictionary` raised on `deltaT` before `writeInterval` when both were missing (alphabetical key order), so the test regex matched the wrong required key. | Test now omits only `writeInterval` and supplies all other required keys. | Direct test execution passes. |
| W04-A4 | Low | `render_allrun_fragment` had a redundant `step.get("case_path", case_path) if "case_path" in step else case_path` expression while step keys were restricted to `{"command", "options"}`. | Simplified to `case_path=case_path`. | Golden Allrun render verified. |

Verification notes:
- Every render result (`RenderResult`) carries non-empty `provenance` (entry_id, source_id, url, locator, accessed_utc, edition, release) and `entry_ids`; only evidenced entries (`verification_status` documented/runtime_verified, `parameter_status` partial/complete, non-empty sources) can render.
- Unverified ESI v2312 stubs, unknown keywords, unknown CLI options, missing required keys without documented defaults, unsupported value types, control characters, shell metacharacters, `..` path traversal and cross-edition lookups all fail closed with `MissingEvidenceError`, `ValidationError` or `EditionMismatchError`.
- Rendered tokens pass through `shlex.quote` in CLI/Allrun output; no shell control flow, redirection or shebang is invented.
- Core/render and core/registry_cli are wx-free; all new Python files are under 450 lines (max 246 lines).
- `pyproject.toml` package-data now includes `data/packs/*/*/*.json` so packs ship offline; no version bump, no new dependency; Plugin API v1 payloads unchanged.

**Karar:** PASS (full VM gate 189 passed, Ruff clean — see `WAVE_REPORT.md`)
