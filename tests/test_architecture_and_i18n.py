from __future__ import annotations

import json
import re
from pathlib import Path

from openfoam_case_studio.gui import i18n

ROOT = Path(__file__).resolve().parents[1]


def test_locale_catalog_keys_match_and_cover_all_ui_strings():
    english = json.loads((ROOT / "src/openfoam_case_studio/locales/en.json").read_text(encoding="utf-8"))
    turkish = json.loads((ROOT / "src/openfoam_case_studio/locales/tr.json").read_text(encoding="utf-8"))
    assert english.keys() == turkish.keys()
    assert len(english) >= 70
    i18n.set_language("tr")
    assert i18n.text("app.title") == turkish["app.title"]
    i18n.set_language("en")


def test_core_source_has_no_gui_or_network_imports():
    import ast

    source = ROOT / "src/openfoam_case_studio"
    core = source / "core"
    forbidden = re.compile(
        r"(?m)^\s*(?:from\s+|import\s+)(?:hpc_gui(?:\.[\w.]+)?|socket|requests|httpx|"
        r"paramiko|ftplib|urllib\.request(?:\.[\w.]+)?|urllib\.error(?:\.[\w.]+)?)(?:\s|,|\b)"
    )
    for path in source.rglob("*.py"):
        source_text = path.read_text(encoding="utf-8")
        assert not forbidden.search(source_text), path
        if path.is_relative_to(core):
            assert not re.search(r"(?m)^\s*(?:from\s+|import\s+)wx(?:\.[\w.]+)?(?:\s|,|\b)", source_text), path
        tree = ast.parse(source_text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            else:
                continue
            assert not any(name == "hpc_gui" or name.startswith("hpc_gui.") for name in modules), path
            if path.is_relative_to(core):
                assert not any(name == "wx" or name.startswith("wx.") for name in modules), path
            blocked = ("socket", "requests", "httpx", "paramiko", "ftplib",
                       "urllib.request", "urllib.error")
            assert not any(name == item or name.startswith(item + ".") for name in modules for item in blocked), path


def test_python_sources_stay_under_architecture_limit():
    roots = (ROOT / "src", ROOT / "tests")
    long_files = [str(path.relative_to(ROOT)) for base in roots for path in base.rglob("*.py")
                  if len(path.read_text(encoding="utf-8").splitlines()) > 450]
    assert not long_files, long_files
