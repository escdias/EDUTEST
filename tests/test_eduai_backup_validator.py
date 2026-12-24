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
    validate_eduai_backup,
    validate_eduai_payload,
)

FIXTURE = ROOT / "tests" / "fixtures" / "eduai_backup_valid_v2.json"


def payload() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_valid_schema_v2_passes_all_seven_groups() -> None:
    report = validate_eduai_backup(FIXTURE)
    assert report["status"] == "PASS"
    assert report["summary"]["FAIL"] == 0
    assert report["summary"]["BLOCKED"] == 0
    assert {"DATA-FINANCES", "DATA-TASKS", "DATA-NOTES", "DATA-AREARECORDS",
            "DATA-HABITS", "DATA-COMMITMENTS", "DATA-GOALS", "RECORDS-HABITCHECKINS"}.issubset(
                {item["check_id"] for item in report["checks"]}
            )


def test_empty_collections_are_valid() -> None:
    item = payload()
    for key in ("finances", "tasks", "notes", "areaRecords", "habits", "habitCheckins", "commitments", "goals"):
        item["data"][key] = []
    assert validate_eduai_payload(item)["status"] == "PASS"


def test_missing_required_collection_fails() -> None:
    item = payload()
    del item["data"]["goals"]
    report = validate_eduai_payload(item)
    assert report["status"] == "FAIL"
    assert "DATA-GOALS" in {check["check_id"] for check in report["checks"]}


def test_wrong_finance_amount_type_fails() -> None:
    item = payload()
    item["data"]["finances"][0]["amount"] = "100,00"
    report = validate_eduai_payload(item)
    assert report["status"] == "FAIL"
    assert any("amount" in evidence for check in report["checks"] for evidence in check["evidence"])


def test_duplicate_record_id_fails() -> None:
    item = payload()
    item["data"]["tasks"].append(copy.deepcopy(item["data"]["tasks"][0]))
    report = validate_eduai_payload(item)
    assert report["status"] == "FAIL"
    assert any("duplicado" in evidence for check in report["checks"] for evidence in check["evidence"])


def test_orphan_habit_checkin_fails() -> None:
    item = payload()
    item["data"]["habitCheckins"][0]["habitId"] = 999999
    report = validate_eduai_payload(item)
    assert report["status"] == "FAIL"
    assert any("não referencia" in evidence for check in report["checks"] for evidence in check["evidence"])


def test_invalid_goal_progress_fails() -> None:
    item = payload()
    item["data"]["goals"][0]["progress"] = 101
    assert validate_eduai_payload(item)["status"] == "FAIL"


def test_duplicate_checkin_for_same_habit_and_period_fails() -> None:
    item = payload()
    duplicate = copy.deepcopy(item["data"]["habitCheckins"][0])
    duplicate["id"] = 6002
    item["data"]["habitCheckins"].append(duplicate)
    report = validate_eduai_payload(item)
    assert report["status"] == "FAIL"
    assert any("mesmo período" in evidence for check in report["checks"] for evidence in check["evidence"])


def test_schema_v1_is_blocked_for_full_seven_group_coverage() -> None:
    item = payload()
    item["schemaVersion"] = 1
    for key in ("habits", "habitCheckins", "commitments", "goals"):
        item["data"].pop(key)
    report = validate_eduai_payload(item)
    assert report["status"] == "BLOCKED"
    assert report["summary"]["BLOCKED"] >= 1


def test_future_schema_is_blocked_not_guessed() -> None:
    item = payload()
    item["schemaVersion"] = 99
    report = validate_eduai_payload(item)
    assert report["status"] == "BLOCKED"


def test_report_does_not_copy_personal_record_content() -> None:
    item = payload()
    item["data"]["notes"][0]["text"] = "TEXTO-SUPER-SECRETO-DE-TESTE"
    report_text = json.dumps(validate_eduai_payload(item), ensure_ascii=False)
    assert "TEXTO-SUPER-SECRETO-DE-TESTE" not in report_text


def test_malformed_json_fails(tmp_path: Path) -> None:
    source = tmp_path / "broken.json"
    source.write_text('{"format": ', encoding="utf-8")
    assert validate_eduai_backup(source)["status"] == "FAIL"


def test_repeated_json_key_fails(tmp_path: Path) -> None:
    source = tmp_path / "duplicate-key.json"
    source.write_text('{"format":"eduai-local-backup","format":"other"}', encoding="utf-8")
    report = validate_eduai_backup(source)
    assert report["status"] == "FAIL"
    assert report["checks"][0]["check_id"] == "INPUT-JSON"


def test_nonexistent_file_fails(tmp_path: Path) -> None:
    report = validate_eduai_backup(tmp_path / "missing.json")
    assert report["status"] == "FAIL"


def test_report_contains_counts_not_record_values() -> None:
    report = validate_eduai_backup(FIXTURE)
    assert report["backup"]["schema_version"] == 2
    assert report["privacy"]["read_only"] is True
    assert report["privacy"]["personal_record_content_included"] is False
    assert report["summary"]["PASS"] > 0


def test_extremely_large_numeric_amount_fails_without_crashing() -> None:
    item = payload()
    item["data"]["finances"][0]["amount"] = 10 ** 10000
    assert validate_eduai_payload(item)["status"] == "FAIL"


def test_non_finite_json_number_fails(tmp_path: Path) -> None:
    source = tmp_path / "non-finite.json"
    source.write_text('{"value": NaN}', encoding="utf-8")
    assert validate_eduai_backup(source)["status"] == "FAIL"
