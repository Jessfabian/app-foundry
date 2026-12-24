import json

from foundry.findings import Finding, write_report


def test_report_orders_errors_first(tmp_path):
    md, js = write_report(
        [Finding("code", "warning", "w", "w msg", "fix"), Finding("code", "error", "e", "e msg", "fix")],
        tmp_path,
        skipped=["review: no GEMINI_API_KEY"],
    )
    text = md.read_text()
    assert text.index("e msg") < text.index("w msg") and "1 error" in text and "review: no GEMINI_API_KEY" in text
    assert json.loads(js.read_text())["counts"] == {"error": 1, "warning": 1, "idea": 0}


def test_report_groups_by_stage_and_serializes_fields(tmp_path):
    findings = [
        Finding("layout", "idea", "i", "i msg", "fix i", page="/items", viewport="1024x700"),
        Finding("code", "warning", "w", "w msg", "fix w", file="static/css/app.css"),
    ]
    md, js = write_report(findings, tmp_path / "out", skipped=[])
    text = md.read_text()
    assert "## code" in text and "## layout" in text
    assert "static/css/app.css" in text and "Skipped:" not in text
    data = json.loads(js.read_text())
    assert data["skipped"] == []
    assert data["findings"][0]["file"] == "static/css/app.css" or data["findings"][1]["file"] == "static/css/app.css"
    assert {f["rule"] for f in data["findings"]} == {"i", "w"}


def test_stages_with_equal_severity_sorted_by_name(tmp_path):
    md, _ = write_report(
        [Finding("zeta", "error", "z", "z msg", "f"), Finding("alpha", "error", "a", "a msg", "f")], tmp_path, skipped=[]
    )
    text = md.read_text()
    assert text.index("## alpha") < text.index("## zeta")
