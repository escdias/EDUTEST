import json

from edutest.core.runner import run_check
from edutest.reports import build_report, write_json_report


def test_report_contains_summary_and_results(tmp_path):
    results = [run_check("R1", "Relatório", lambda: True)]
    report = build_report(results)
    assert report["tool"] == "EDUTEST"
    assert report["summary"]["PASS"] == 1
    assert report["results"][0]["status"] == "PASS"

    destination = write_json_report(results, tmp_path / "reports" / "report.json")
    loaded = json.loads(destination.read_text(encoding="utf-8"))
    assert loaded["summary"]["TOTAL"] == 1
