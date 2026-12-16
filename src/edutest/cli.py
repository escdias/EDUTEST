"""Interface de linha de comando do EDUTEST."""

import argparse
import json
import sys

from edutest import __version__
from edutest.core.models import TestResult, TestStatus
from edutest.core.runner import run_check, summarize
from edutest.reports import build_report, write_json_report


def _demo_results():
    """Demonstra classificação local; não acessa aplicações externas."""
    return [
        run_check("CORE-001", "Núcleo executa uma verificação", lambda: True),
        run_check("CORE-002", "Comparação identifica divergência", lambda: 5, expected=10),
    ]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="edutest",
        description="EDUTEST - Plataforma modular de automação e validação de software.",
    )
    parser.add_argument("--version", action="version", version=f"EDUTEST {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    run_parser = subparsers.add_parser("run", help="Executa o cenário demonstrativo de classificação.")
    run_parser.add_argument("--format", choices=("text", "json"), default="text")
    run_parser.add_argument("--output", help="Caminho para salvar relatório JSON.")

    dashboard_parser = subparsers.add_parser("dashboard", help="Inicia o painel web EDUTEST.")
    dashboard_parser.add_argument("--host", default="127.0.0.1", help="Endereço de escuta (padrão: 127.0.0.1).")
    dashboard_parser.add_argument("--port", type=int, default=8765, help="Porta HTTP (padrão: 8765).")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "dashboard":
        try:
            import uvicorn
        except ImportError:
            print("Dependência ausente. Instale com: pip install -e '.[dev]'", file=sys.stderr)
            return 2
        uvicorn.run("edutest.dashboard:app", host=args.host, port=args.port, reload=False)
        return 0

    if args.command != "run":
        parser.print_help()
        return 0

    results = _demo_results()
    summary = summarize(results)
    if args.format == "json":
        print(json.dumps(build_report(results), ensure_ascii=False, indent=2, default=str))
    else:
        print("EDUTEST — execução demonstrativa")
        print("-" * 48)
        for result in results:
            print(f"{result.status.value:8} {result.test_id} — {result.name}")
            print(f"         {result.details}")
        print("-" * 48)
        print(
            f"Resumo: {summary['PASS']} PASS | {summary['FAIL']} FAIL | "
            f"{summary['BLOCKED']} BLOCKED | Total: {summary['TOTAL']}"
        )
    if args.output:
        path = write_json_report(results, args.output)
        print(f"Relatório salvo em: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
