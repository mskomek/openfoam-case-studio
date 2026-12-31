# HPC Client GUI Integration

OpenFOAM Case Studio powers **two official declarative plugins** in the [HPC Client GUI plugin registry](https://github.com/mskomek/hpc-client-gui-plugins) while keeping the full interactive workbench in the standalone desktop application.

---

## Standalone App vs. HPC Client GUI Plugins

| Feature | Standalone OpenFOAM Case Studio | HPC Client GUI Plugins (Plugin API v1) |
| --- | --- | --- |
| **Executable Python code** | Full wxPython desktop app + CLI | **None (0 `.py` files)** — strictly declarative JSON + templates |
| **Dictionary & case editing** | Full syntax-highlighted editor, 7-step **Case Setup**, diff preview, guarded writes | Uses HPC Client GUI's built-in editor |
| **Linting** | Structural parser, cross-file patch/field/solver/decomposition checks, ESI & Foundation rules | 9 declarative `required-keyword` completeness rules for ESI v2312 (`controlDict` & `blockMeshDict`) |
| **Command Catalog** | 129/129 verified entries, Smart Search, **Insert with Edit** | Not included (available in standalone app) |
| **Job templates** | Local `Allrun` / Slurm draft generator | `New OpenFOAM v2312 Job...` menu action (`openfoam_v2312_slurm.tpl`) |
| **HPC submission** | Never connects to clusters or submits jobs | Handled by HPC Client GUI's own SSH/Slurm workflow |

---

## Exported Declarative Plugins

Both payloads target **Plugin API v1** (`requires_app: ">=1.5.8"`, MIT license) with full SHA-256 file manifests:

1. **OpenFOAM Linter (`org.hpcclient.openfoamlint`, payload `0.4.0`)**
   - **Capabilities:** `["lint-rules"]`
   - **Entrypoint:** `data/lint-index.json` → `data/lint-rules.json`
   - **Scope:** 9 declarative completeness rules (`of-missing-application`, `of-missing-startfrom`, `of-missing-endtime`, `of-missing-deltat`, `of-missing-writecontrol`, `of-missing-writeinterval`, `of-blockmesh-vertices`, `of-blockmesh-blocks`, `of-blockmesh-boundary`) matching `*dict`, `*.dict`, and `*properties`.

2. **OpenFOAM Case Studio (`org.hpcclient.openfoamcasestudio`, payload `0.5.0`)**
   - **Capabilities:** `["application-tools", "job-template"]`
   - **Entrypoint:** `templates/index.json` → `templates/openfoam_v2312_slurm.tpl`
   - **UI Contribution:** Adds **Plugins → OpenFOAM Case Studio → New OpenFOAM v2312 Job...** (localized in English and Turkish), invoking `editor.new_from_plugin_templates`.

---

## Exporting Payloads with `plugin_export`

The plugin payloads in `hpc-client-gui-plugins` are build artifacts generated directly from this repository—never hand-edited:

```powershell
python -m openfoam_case_studio.plugin_export --out .\payload-out
```

The command requires an empty target directory and writes:

```text
payload-out/
├── openfoam-linter/
│   ├── manifest.json
│   ├── README.md
│   └── data/
│       ├── lint-index.json
│       └── lint-rules.json
└── openfoam-case-studio/
    ├── manifest.json
    ├── README.md
    └── templates/
        ├── index.json
        └── openfoam_v2312_slurm.tpl
```

Every file listed in `manifest.json` includes its exact byte size, role (`documentation`, `lint-index`, `lint-rules`, `template-index`, `template-content`), and SHA-256 digest. Contract compliance is verified in CI by `tests/test_plugin_export_contract.py`.
