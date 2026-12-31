"""Build declarative Plugin API v1 OpenFOAM lint and job-template payloads."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
LINT_RULES = (
    ("of-missing-application", "warning", "controlDict should declare an application solver.", "application"),
    ("of-missing-startfrom", "warning", "controlDict should declare a startFrom mode.", "startFrom"),
    ("of-missing-endtime", "warning", "controlDict should declare endTime.", "endTime"),
    ("of-missing-deltat", "warning", "controlDict should declare deltaT.", "deltaT"),
    ("of-missing-writecontrol", "warning", "controlDict should declare writeControl.", "writeControl"),
    ("of-missing-writeinterval", "warning", "controlDict should declare writeInterval.", "writeInterval"),
    ("of-blockmesh-vertices", "warning", "blockMeshDict should declare vertices.", "vertices"),
    ("of-blockmesh-blocks", "warning", "blockMeshDict should declare blocks.", "blocks"),
    ("of-blockmesh-boundary", "warning", "blockMeshDict should declare boundary.", "boundary"),
)


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def write_json(path: Path, value) -> bytes:
    data = (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


def _rule_payload() -> dict:
    rules = []
    for rule_id, severity, message, keyword in LINT_RULES:
        rules.append({
            "id": rule_id,
            "severity": severity,
            "message": message,
            "category": "dictionary completeness",
            "explanation": "Declarative host rule. The standalone linter performs additional structural and cross-file checks.",
            "suggested_fix": f"Add or review the {keyword} entry in the relevant OpenFOAM dictionary.",
            "documentation_url": "https://doc.openfoam.com/2312/",
            "match": {"kind": "required-keyword", "value": keyword},
        })
    return {"schema_version": 1, "tool": "openfoam-v2312-dictionary", "rules": rules}


def _write_linter(target: Path) -> Path:
    target.mkdir(parents=True)
    rules_path = target / "data" / "lint-rules.json"
    rules_bytes = write_json(rules_path, _rule_payload())
    rules_summary = [
        {"id": rule_id, "severity": severity, "summary": message}
        for rule_id, severity, message, _keyword in LINT_RULES
    ]
    index = {
        "schema_version": 1,
        "tool": "openfoam-v2312-dictionary",
        "name": "OpenFOAM v2312 dictionary checks",
        "description": "Declarative dictionary completeness checks. The standalone app also provides structural and case-wide analysis.",
        "file_patterns": ["*dict", "*.dict", "*properties"],
        "rule_files": [{"path": "data/lint-rules.json", "sha256": sha256_bytes(rules_bytes)}],
        "rules": rules_summary,
    }
    write_json(target / "data" / "lint-index.json", index)
    (target / "README.md").write_text(
        "# OpenFOAM Linter payload\n\nPlugin API v1 declarative rules for common v2312 dictionary entries. The full offline structural and cross-file linter is available in the standalone OpenFOAM Case Studio package.\n",
        encoding="utf-8",
    )
    manifest = _manifest(
        target,
        plugin_id="org.hpcclient.openfoamlint",
        name="OpenFOAM Linter",
        version="0.5.0",
        description="Declarative OpenFOAM.com / ESI v2312 dictionary completeness checks.",
        capabilities=["lint-rules"],
        entrypoints={"lint_index": "data/lint-index.json"},
        menu=None,
    )
    write_json(target / "manifest.json", manifest)
    return target


def _write_studio(target: Path) -> Path:
    target.mkdir(parents=True)
    templates = target / "templates"
    templates.mkdir()
    source_templates = PACKAGE_ROOT / "templates"
    shutil.copyfile(source_templates / "openfoam_v2312_slurm.tpl",
                    templates / "openfoam_v2312_slurm.tpl")
    index = json.loads((source_templates / "index.json").read_text(encoding="utf-8"))
    for item in index["templates"]:
        content = (target / item["content_path"]).read_bytes()
        item["sha256"] = sha256_bytes(content)
    write_json(templates / "index.json", index)
    (target / "README.md").write_text(
        "# OpenFOAM Case Studio payload\n\nDeclarative Plugin API v1 job-template integration for OpenFOAM.com / ESI v2312. The full standalone editor, local workflow and case linter are provided by the OpenFOAM Case Studio application. The host payload does not include executable Python code.\n",
        encoding="utf-8",
    )
    menu = {
        "plugins_menu": {
            "label": "OpenFOAM Case Studio",
            "labels": {"tr": "OpenFOAM Case Studio"},
            "items": [{
                "kind": "action",
                "id": "new-openfoam-job",
                "label": "New OpenFOAM v2312 Job...",
                "labels": {"tr": "Yeni OpenFOAM v2312 İşi..."},
                "action": "editor.new_from_plugin_templates",
                "when": {"capability_available": "job-template"},
                "unavailable": "disable",
            }],
        }
    }
    manifest = _manifest(
        target,
        plugin_id="org.hpcclient.openfoamcasestudio",
        name="OpenFOAM Case Studio",
        version="0.6.0",
        description="OpenFOAM v2312 job-template integration from the standalone Case Studio project.",
        capabilities=["application-tools", "job-template"],
        entrypoints={"job_templates": ["templates/index.json"]},
        menu=menu,
    )
    write_json(target / "manifest.json", manifest)
    return target


def _manifest(target: Path, *, plugin_id: str, name: str, version: str,
              description: str, capabilities: list[str], entrypoints: dict, menu: dict | None) -> dict:
    entries = []
    for path in sorted(item for item in target.rglob("*") if item.is_file()):
        relative = path.relative_to(target).as_posix()
        if relative == "manifest.json":
            continue
        if relative.endswith(".md"):
            role = "documentation"
        elif relative.endswith("lint-index.json"):
            role = "lint-index"
        elif relative.endswith("lint-rules.json"):
            role = "lint-rules"
        elif relative.endswith("index.json"):
            role = "template-index"
        elif relative.endswith(".tpl"):
            role = "template-content"
        else:
            raise ValueError(f"unclassified plugin payload file {relative}")
        content = path.read_bytes()
        entries.append({"path": relative, "sha256": sha256_bytes(content),
                        "size": len(content), "role": role})
    manifest = {
        "schema_version": 1,
        "plugin_api": 1,
        "id": plugin_id,
        "name": name,
        "version": version,
        "publisher": "HPC Client GUI community",
        "license": "MIT",
        "description": description,
        "requires_app": ">=1.5.8",
        "capabilities": capabilities,
        "entrypoints": entrypoints,
        "files": entries,
    }
    if menu:
        manifest["ui_contributions"] = menu
    return manifest


def export_payload(output: str | Path) -> tuple[Path, Path]:
    target = Path(output).resolve()
    if target.exists() and any(target.iterdir()):
        raise FileExistsError(f"output directory must be empty: {target}")
    target.mkdir(parents=True, exist_ok=True)
    return (_write_linter(target / "openfoam-linter"),
            _write_studio(target / "openfoam-case-studio"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export OpenFOAM Case Studio Plugin API v1 payloads")
    parser.add_argument("--out", required=True, help="empty output directory for both plugin payloads")
    args = parser.parse_args(argv)
    for path in export_payload(args.out):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
