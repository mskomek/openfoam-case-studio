# Changelog

## 0.5.0

- Added Case Builder W00–W18 features: New Case/Dictionary lifecycle, tree context menus, verified ESI/Foundation v2 registry packs, evidence-gated render engine, Insert with Edit GUI, workflow ontology, cross-file linter checks, and indexed search.
- Added Turkish localization for generated diagnostic messages and suggested fixes (G8).
- Added a deterministic offline registry scope report and LF-only unresolved-record export.
- Strengthened declarative API v1 checks for both OpenFOAM plugin payloads (`org.hpcclient.openfoamlint` 0.4.0 and `org.hpcclient.openfoamcasestudio` 0.5.0) and their file manifests.
- Real OpenFOAM execution was not performed: runtime status is `NOT_RUN`.

## 0.4.1

- Replaced the modal workflow and catalog entry points with dockable Case Setup and command catalog panes.
- Added step-specific fields, editable generated content, and a diff preview before guarded local writes.
- Added severity-specific editor marks and hover messages, sortable diagnostics, a welcome page, and file badges.
- Added persisted editor preferences, pane controls, cursor/context/count status fields, and expanded bilingual screenshots.

## 0.4.0

- Added the standalone wxPython case workbench, offline linter, workflow preview, local command browser, and draft-only job script generation.
- Preserved the OpenFOAM v2312 test and inventory behavior under the new package namespace.
- Added Plugin API v1 payload export with the existing plugin identifiers.
