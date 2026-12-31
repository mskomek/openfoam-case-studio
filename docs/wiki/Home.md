# OpenFOAM Case Studio Wiki

**OpenFOAM Case Studio** is an unofficial, offline wxPython workbench, dictionary editor, guided case builder, and static cross-file linter for OpenFOAM cases.

> **Affiliation notice:** OpenFOAM Case Studio is an independent MIT-licensed project and is unaffiliated with OpenCFD Ltd., ESI Group, or The OpenFOAM Foundation. OpenFOAM® and related marks belong to their respective owners.

---

## Dual Distribution Model

OpenFOAM Case Studio is distributed in two complementary ways so you can use the right tool for your workflow:

| Distribution | Target Environment | Capabilities |
| --- | --- | --- |
| **Standalone Desktop App & CLI** (`openfoam-case-studio`, `openfoam-case-studio-lint`) | Local workstation (Windows standalone bundle or Python 3.12+ / wxPython 4.3.1+) | Full wxPython workbench, docked **Case Setup** (7-step guided builder with diff preview), **Command Catalog** browser with **Insert with Edit**, cross-file static linter, syntax-highlighted editor, bilingual EN/TR UI, and offline CLI |
| **HPC Client GUI Declarative Plugins** (`org.hpcclient.openfoamcasestudio` & `org.hpcclient.openfoamlint`) | Installed via **HPC Client GUI** Plugin Manager (Plugin API v1, `requires_app >= 1.5.8`) | Strictly declarative JSON + template payloads (zero executable Python code): v2312 dictionary completeness lint rules (`openfoam-linter`) and Slurm job template integration (`openfoam-case-studio`) |

---

## Verified 129/129 Catalog Coverage

Every built-in catalog entry is backed by official OpenFOAM documentation and classified into workflow stages, dictionary branches, and categories (**0 Unclassified**):

- **Total verified entries:** **129 / 129** (`documented` against official OpenFOAM.com and OpenFOAM.org sources)
- **OpenFOAM.com / ESI releases (78 entries):** `v2312` (72), `v2406` (3), `v2412` (2), `v2506` (1)
- **OpenFOAM.org / Foundation releases (51 entries):** `11` (6), `12` (39), `13` (6)
- **Safety first:** Purely offline static editing and linting. Executable directives (`#codeStream`, `#calc`, etc.) are never evaluated, include paths escaping the case directory are flagged, and job scripts (`Allrun`, Slurm) remain local drafts that are never submitted or executed automatically.

---

## Wiki Navigation

- [[Installation and Quick Start|Installation-and-Quick-Start]] — Windows release bundle, `pip` / wheel install, HPC Client GUI plugins, and creating your first case.
- [[Guided Case Setup and Catalog Guide|Guided-Case-Setup-and-Catalog-Guide]] — 7-step `Case Setup`, `Command Catalog` views and filters, Smart Search, and `Insert with Edit`.
- [[ESI vs Foundation Editions|ESI-vs-Foundation-Editions]] — How ESI (`v2312`–`v2506`) and Foundation (`11`–`13`) conventions are kept separate, plus the included annotated example cases.
- [[HPC Client GUI Integration|HPC-Client-GUI-Integration]] — Declarative Plugin API v1 architecture, comparison with the standalone app, and `plugin_export`.
