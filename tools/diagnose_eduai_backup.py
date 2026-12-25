#!/usr/bin/env python3
"""Read-only local diagnostics for an EDUAI JSON backup."""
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


def save_report(report: dict, output: Path, source: Path, force: bool) -> None:
    output_resolved = output.resolve()
    source_resolved = source.resolve()
    if output_resolved == source_resolved:
        raise ValueError("O relatório não pode substituir o arquivo de backup.")
    if output.exists() and not force:
        raise FileExistsError(f"O relatório já existe: {output}. Use --force para substituir.")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_name(output.name + ".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Diagnóstico local, somente leitura, de um backup JSON do EDUAI."
    )
    parser.add_argument("backup", type=Path, help="Caminho do arquivo JSON exportado pelo EDUAI")
    parser.add_argument("--report", type=Path, help="Caminho local para salvar o relatório JSON")
    parser.add_argument("--force", action="store_true", help="Permite substituir somente o arquivo de relatório")
    parser.add_argument("--include-source-name", action="store_true", help="Inclui o nome do arquivo no relatório (omitido por padrão)")
    args = parser.parse_args()

    report = validate_eduai_backup(args.backup, include_source_name=args.include_source_name)
    print(f"EDUTEST EDUAI Backup Diagnostic {report['validator_version']}")
    print(f"Status: {report['status']}")
    counts = report["summary"]
    print(f"Verificações: {counts['PASS']} PASS | {counts['FAIL']} FAIL | {counts['BLOCKED']} BLOCKED | {counts['TOTAL']} total")
    inventory = report["data_inventory"]
    print(f"Registros principais: {inventory['core_record_total']} em {len(inventory['populated_groups'])}/{inventory['core_group_count']} grupos preenchidos")
    print("Diagnósticos:")
    for item in report["diagnostics"]:
        print(f"[{item['severity']}] {item['code']} — {item['title']}: {item['message']}")
        print(f"  Recomendação: {item['recommendation']}")
    if args.report:
        try:
            save_report(report, args.report, args.backup, args.force)
        except (OSError, ValueError) as exc:
            print(f"ERRO ao salvar relatório: {exc}", file=sys.stderr)
            return 3
        print(f"Relatório JSON salvo localmente em: {args.report}")
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[report["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
