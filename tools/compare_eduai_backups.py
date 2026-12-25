#!/usr/bin/env python3
"""Compare two EDUAI backups using counts only; never compares record values."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from edutest.integrations.eduai_backup import compare_eduai_backups  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Compara inventários de dois backups EDUAI sem expor registros.")
    parser.add_argument("previous", type=Path, help="Backup anterior")
    parser.add_argument("current", type=Path, help="Backup atual")
    parser.add_argument("--report", type=Path, required=True, help="Relatório JSON local de comparação")
    parser.add_argument("--force", action="store_true", help="Permite substituir o relatório existente")
    args = parser.parse_args()

    if args.report.resolve() in {args.previous.resolve(), args.current.resolve()}:
        parser.error("O relatório não pode substituir nenhum dos backups de origem.")
    if args.report.exists() and not args.force:
        parser.error("O relatório já existe; use --force para substituí-lo.")

    report = compare_eduai_backups(args.previous, args.current)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.report.with_name(args.report.name + ".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(args.report)

    print(f"Comparação EDUTEST {report['comparison_version']}: {report['status']}")
    delta = report["inventory_delta"]
    print(f"Registros principais: {delta['previous_total']} → {delta['current_total']} (variação {delta['total_delta']})")
    for key, item in delta["groups"].items():
        print(f"{item['label']}: {item['previous_count']} → {item['current_count']} (Δ {item['delta']})")
    print(f"Relatório local salvo em: {args.report}")
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
