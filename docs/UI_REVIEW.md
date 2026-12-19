# UI review

The inherited host page was organized around a host-specific workflow and exposed too little context for local case editing. Diagnostics and command access were split across the host. Case-oriented navigation, a persistent rule detail pane, searchable local catalog, and a clear preview step were missing.

The standalone workbench uses a docked case tree, tabbed Scintilla dictionary
editor, diagnostics table with filtering and report export, and a selected-rule
detail card. Menus and toolbar actions cover local file editing, linting, guided
dictionary setup, catalog search, language switching, and job script drafts.
Case Setup is a docked seven-step workflow with status, step-specific fields,
editable dictionary content, a diff preview, and guarded local writes. The
catalog is dockable. Long case scans and lint operations run in cancellable workers.

The reviewer follow-up added distinct severity markers and hover messages, sorted
diagnostics with persisted widths, a welcome page, file filtering and badges,
four status fields, and pane toggles with a reset command. Preferences persist
language, theme, font size, lint-as-you-type, and debounce. The editor supports
brace matching and a current-line highlight. Colours adapt to light, dark, or
system appearance; strings remain paired in English and Turkish.
