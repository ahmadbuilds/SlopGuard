from slopguard.sarif import build_sarif


def _report(*findings):
    return {"findings": list(findings)}


def test_build_sarif_has_schema_and_version():
    log = build_sarif(_report())
    assert log["version"] == "2.1.0"
    assert "runs" in log


def test_block_finding_is_an_error():
    finding = {
        "name": "reqeusts",
        "signal": "lookalike",
        "decision": "block",
        "path": "requirements.txt",
        "line": 3,
        "summary": "Looks like requests",
    }
    log = build_sarif(_report(finding))
    result = log["runs"][0]["results"][0]
    assert result["level"] == "error"
    assert result["ruleId"] == "lookalike"


def test_rules_are_deduplicated():
    a = {"name": "a", "signal": "missing", "path": "x.txt", "summary": ""}
    b = {"name": "b", "signal": "missing", "path": "y.txt", "summary": ""}
    log = build_sarif(_report(a, b))
    assert len(log["runs"][0]["tool"]["driver"]["rules"]) == 1
