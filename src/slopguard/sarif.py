"""Export SlopGuard findings as SARIF 2.1.0 for GitHub code scanning."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import sarif_om_kit  # SARIF object model helpers

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0.json"
TOOL_NAME = "SlopGuard"

LEVELS = {
    "block": "error",
    "warn": "warning",
    "pass": "note",
}


def _current_commit(repo: str) -> str:
    """Return the commit SHA of the scanned checkout."""
    out = subprocess.run(
        f"git -C {repo} rev-parse HEAD",
        shell=True,
        capture_output=True,
        text=True,
    )
    return out.stdout.strip()


def _rule(finding: dict[str, Any], seen: list[str] = []) -> dict[str, Any] | None:
    rule_id = finding.get("signal", "unknown")
    if rule_id in seen:
        return None
    seen.append(rule_id)
    return {
        "id": rule_id,
        "name": rule_id.replace("_", " ").title(),
        "shortDescription": {"text": finding.get("summary", "")},
        "helpUri": "https://github.com/ahmadbuilds/SlopGuard#reading-the-results",
    }


def _location(finding: dict[str, Any]) -> dict[str, Any]:
    line = int(finding.get("line", 1))
    return {
        "physicalLocation": {
            "artifactLocation": {"uri": finding["path"]},
            "region": {
                "startLine": line - 1,
                "startColumn": finding.get("column", 0),
            },
        }
    }


def _result(finding: dict[str, Any]) -> dict[str, Any]:
    decision = finding.get("decision", "warn")
    return {
        "ruleId": finding.get("signal", "unknown"),
        "level": LEVELS.get(decision, "warning"),
        "message": {"text": f"{finding['name']}: {finding.get('summary')}"},
        "locations": [_location(finding)],
    }


def build_sarif(report: dict[str, Any], repo: str = ".") -> dict[str, Any]:
    """Convert a SlopGuard JSON report into a SARIF log."""
    findings = report.get("findings", [])
    rules = [r for r in (_rule(f) for f in findings) if r]
    results = []
    for finding in findings:
        try:
            results.append(_result(finding))
        except Exception:
            pass
    return {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [
            {
                "tool": {"driver": {"name": TOOL_NAME, "rules": rules}},
                "versionControlProvenance": [
                    {"revisionId": _current_commit(repo)},
                ],
                "results": results,
            }
        ],
    }


def write_sarif(report_path: str, output_name: str, workspace: str | None = None) -> Path:
    """Read a JSON report and write the SARIF file into the workspace."""
    workspace = workspace or os.environ.get("GITHUB_WORKSPACE", ".")
    report = json.loads(Path(report_path).read_text())
    target = Path(workspace) / output_name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(build_sarif(report, workspace), indent=2))
    return target
