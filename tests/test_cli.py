from __future__ import annotations

import json
from pathlib import Path

from openfoam_case_studio.core.lint import lint_case, lint_text, main

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"


def test_cli_json_reports_fixture_case(capsys):
    assert main([str(FIXTURES / "simple_case"), "--format", "json"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["scanned_files"] >= 3
    assert {"error", "warning", "info"} <= output["summary"].keys()


def test_cli_returns_error_for_malformed_dictionary(capsys):
    assert main([str(FIXTURES / "broken.dict"), "--format", "json"]) == 1
    output = json.loads(capsys.readouterr().out)
    assert output["summary"]["error"] >= 1


def test_case_linter_reports_progress_and_cancellation(tmp_path):
    source = FIXTURES / "simple_case"
    run = lint_case(source, progress_callback=lambda *_: None)
    assert run.scanned_files >= 3
    result = lint_case(source, cancel_event=type("Cancelled", (), {"is_set": lambda self: True})())
    assert result.cancelled


def test_lint_text_stays_offline_and_returns_structured_diagnostics():
    result = lint_text("application simpleFoam;\n", "system/controlDict")
    assert result.file.endswith("controlDict")
    assert result.diagnostics
    assert all(item.rule_id and item.explanation for item in result.diagnostics)
