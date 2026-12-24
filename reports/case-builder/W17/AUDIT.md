# W17 audit

The generator sorts packs, entry IDs and kind/status keys before serialization. It does not infer an official denominator or upgrade unverified records. JSONL uses explicit UTF-8 bytes and LF newlines. The package loader verifies pack manifests and entry schemas before the report is formed.

Audit result: PARTIAL. The new regression test did not run in the required Windows11 VM. No local pytest was run. GPLv3 is treated as a boundary: no source or manual text was added to the catalogue or report.

