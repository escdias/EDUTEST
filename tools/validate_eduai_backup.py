#!/usr/bin/env python3
"""Validate an EDUAI backup with EDUTEST's read-only validator."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from edutest.integrations.eduai_backup import validate_eduai_backup  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Valida a estrutura e a integridade de um backup local JSON do EDUAI."
    )
    parser.add_argument("backup", help="Caminho do arquivo JSON exportado pelo EDUAI")
    parser.add_argument("--report", help="Caminho opcional para salvar o relatório JSON")
    args = parser.parse_args()

    report = validate_eduai_backup(args.backup)
    print(f"EDUTEST EDUAI Backup Validator {report['validator_version']}")
    print(f"Arquivo: {report['source_file']}")
    print(f"Status: {report['status']}")
    summary = report["summary"]
    print("Checks: {PASS} PASS | {FAIL} FAIL | {BLOCKED} BLOCKED | {TOTAL} total".format(**summary))
    for check in report["checks"]:
        print(f"[{check['status']}] {check['check_id']} — {check['name']}: {check['details']}")
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = report_path.with_suffix(report_path.suffix + ".tmp")
        temp_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp_path.replace(report_path)
        print(f"Relatório JSON salvo em: {report_path}")
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
