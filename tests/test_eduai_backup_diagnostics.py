from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from edutest.integrations.eduai_backup import (  # noqa: E402
    compare_eduai_backups,
    validate_eduai_backup,
    validate_eduai_payload,
)

FIXTURE = ROOT / "tests" / "fixtures" / "eduai_backup_valid_v2.json"


def load_payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_report_has_counts_and_diagnostic_summary_only() -> None:
    report = validate_eduai_backup(FIXTURE)
    assert report["validator_version"] == "0.6.0"
    assert report["status"] == "PASS"
    assert report["data_inventory"]["core_record_total"] == 7
    assert report["data_inventory"]["groups_with_counts"] == 7
    assert report["diagnostic_summary"]["ERROR"] == 0
    assert report["privacy"]["network_access_used"] is False


def test_empty_groups_are_informational_not_validation_failures() -> None:
    payload = load_payload()
    for key in ("finances", "tasks", "notes", "areaRecords", "habits", "habitCheckins", "commitments", "goals"):
        payload["data"][key] = []
    report = validate_eduai_payload(payload)
    assert report["status"] == "PASS"
    assert report["data_inventory"]["core_record_total"] == 0
    assert any(item["code"] == "BACKUP-EMPTY" for item in report["diagnostics"])


def test_schema_v1_has_partial_coverage_diagnostic() -> None:
    payload = load_payload()
    payload["schemaVersion"] = 1
    for key in ("habits", "habitCheckins", "commitments", "goals"):
        payload["data"].pop(key)
    report = validate_eduai_payload(payload)
    assert report["status"] == "BLOCKED"
    assert any(item["code"] == "SCHEMA-PARTIAL-COVERAGE" for item in report["diagnostics"])
    assert report["data_inventory"]["collections"]["habits"] is None


def test_future_schema_is_blocked_with_unsupported_diagnostic() -> None:
    payload = load_payload()
    payload["schemaVersion"] = 3
    report = validate_eduai_payload(payload)
    assert report["status"] == "BLOCKED"
    assert any(item["code"] == "SCHEMA-UNSUPPORTED" for item in report["diagnostics"])


def test_invalid_backup_gets_error_diagnostic_without_record_values() -> None:
    payload = load_payload()
    secret = "CONTEUDO-PRIVADO-NAO-PODE-APARECER"
    payload["data"]["notes"][0]["text"] = secret
    payload["data"]["finances"][0]["amount"] = "valor privado"
    report_text = json.dumps(validate_eduai_payload(payload), ensure_ascii=False)
    assert "BACKUP-VALIDATION-FAILED" in report_text
    assert secret not in report_text
    assert "valor privado" not in report_text


def test_source_name_can_be_redacted(tmp_path: Path) -> None:
    source = tmp_path / "arquivo-com-nome-privado.json"
    source.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    report = validate_eduai_backup(source, include_source_name=False)
    assert report["source_file"] is None


def test_validation_does_not_modify_the_original_backup(tmp_path: Path) -> None:
    source = tmp_path / "backup.json"
    original = FIXTURE.read_bytes()
    source.write_bytes(original)
    validate_eduai_backup(source)
    assert source.read_bytes() == original


def test_comparison_reports_only_collection_count_deltas(tmp_path: Path) -> None:
    old_file = tmp_path / "old.json"
    new_file = tmp_path / "new.json"
    old = load_payload()
    new = copy.deepcopy(old)
    new["data"]["tasks"].append({
        "id": 91001, "title": "TITULO-PRIVADO-DE-TESTE", "priority": "Normal",
        "done": False, "createdAt": 1798050001000,
    })
    old_file.write_text(json.dumps(old), encoding="utf-8")
    new_file.write_text(json.dumps(new), encoding="utf-8")
    report = compare_eduai_backups(old_file, new_file)
    rendered = json.dumps(report, ensure_ascii=False)
    assert report["status"] == "PASS"
    assert report["inventory_delta"]["groups"]["tasks"]["delta"] == 1
    assert report["inventory_delta"]["total_delta"] == 1
    assert "TITULO-PRIVADO-DE-TESTE" not in rendered
    assert report["privacy"]["record_values_compared"] is False


def test_comparison_blocks_different_schema_versions(tmp_path: Path) -> None:
    old_file = tmp_path / "old.json"
    new_file = tmp_path / "new.json"
    old = load_payload()
    new = copy.deepcopy(old)
    new["schemaVersion"] = 1
    for key in ("habits", "habitCheckins", "commitments", "goals"):
        new["data"].pop(key)
    old_file.write_text(json.dumps(old), encoding="utf-8")
    new_file.write_text(json.dumps(new), encoding="utf-8")
    report = compare_eduai_backups(old_file, new_file)
    assert report["status"] == "BLOCKED"
    assert report["inventory_delta"]["total_delta"] is None


def test_future_export_date_is_a_warning_not_a_failure() -> None:
    from datetime import datetime, timedelta, timezone
    payload = load_payload()
    payload["exportedAt"] = (datetime.now(timezone.utc) + timedelta(days=4)).isoformat()
    report = validate_eduai_payload(payload)
    assert report["status"] == "PASS"
    assert any(item["code"] == "EXPORT-DATE-FUTURE" for item in report["diagnostics"])


def test_near_size_limit_is_reported_as_warning(tmp_path: Path) -> None:
    source = tmp_path / "backup.json"
    source.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    size = source.stat().st_size
    report = validate_eduai_backup(source, max_bytes=size + 1)
    assert report["status"] == "PASS"
    assert any(item["code"] == "FILE-NEAR-SIZE-LIMIT" for item in report["diagnostics"])


def test_duplicate_json_key_error_does_not_echo_the_key_value(tmp_path: Path) -> None:
    source = tmp_path / "duplicate.json"
    source.write_text('{"format":"eduai-local-backup","PRIVATE-KEY-NAME":"a","PRIVATE-KEY-NAME":"b"}', encoding="utf-8")
    report = validate_eduai_backup(source)
    rendered = json.dumps(report, ensure_ascii=False)
    assert report["status"] == "FAIL"
    assert "PRIVATE-KEY-NAME" not in rendered


def test_cli_refuses_to_overwrite_backup_source(tmp_path: Path) -> None:
    import subprocess
    source = tmp_path / "backup.json"
    original = FIXTURE.read_bytes()
    source.write_bytes(original)
    tool = ROOT / "tools" / "diagnose_eduai_backup.py"
    result = subprocess.run(
        [sys.executable, str(tool), str(source), "--report", str(source)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 3
    assert source.read_bytes() == original


def test_cli_does_not_overwrite_existing_report_without_force(tmp_path: Path) -> None:
    import subprocess
    source = tmp_path / "backup.json"
    output = tmp_path / "report.json"
    source.write_bytes(FIXTURE.read_bytes())
    output.write_text("KEEP-THIS-REPORT", encoding="utf-8")
    tool = ROOT / "tools" / "diagnose_eduai_backup.py"
    result = subprocess.run(
        [sys.executable, str(tool), str(source), "--report", str(output)],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 3
    assert output.read_text(encoding="utf-8") == "KEEP-THIS-REPORT"
