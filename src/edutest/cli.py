"""Interface de linha de comando do EDUTEST."""
import argparse, json, sys
from pathlib import Path
from edutest import __version__
from edutest.core.models import TestStatus
from edutest.core.runner import run_check, summarize
from edutest.reports import build_report, write_json_report
from edutest.external import run_api_suite

def _demo_results():
    return [run_check("CORE-001", "Núcleo executa uma verificação", lambda: True),
            run_check("CORE-002", "Comparação identifica divergência", lambda: 5, expected=10)]

def build_parser():
    parser = argparse.ArgumentParser(prog="edutest", description="EDUTEST - Plataforma modular de automação e validação de software.")
    parser.add_argument("--version", action="version", version=f"EDUTEST {__version__}")
    sub = parser.add_subparsers(dest="command")
    run = sub.add_parser("run", help="Executa o cenário demonstrativo.")
    run.add_argument("--format", choices=("text", "json"), default="text")
    run.add_argument("--output")
    dash = sub.add_parser("dashboard", help="Inicia o painel web.")
    dash.add_argument("--host", default="127.0.0.1")
    dash.add_argument("--port", type=int, default=8765)
    api = sub.add_parser("test-api", help="Executa verificações GET/HEAD definidas em JSON.")
    api.add_argument("--config", required=True, help="Arquivo JSON com a suíte de endpoints.")
    api.add_argument("--output", help="Caminho opcional para salvar o relatório JSON.")
    return parser

def main(argv=None):
    parser = build_parser(); args = parser.parse_args(argv)
    if args.command == "dashboard":
        try: import uvicorn
        except ImportError:
            print("Dependência ausente. Instale com: pip install -e '.[dev]'", file=sys.stderr); return 2
        uvicorn.run("edutest.dashboard:app", host=args.host, port=args.port, reload=False); return 0
    if args.command == "test-api":
        try:
            config = json.loads(Path(args.config).read_text(encoding="utf-8"))
            report = run_api_suite(config)
        except Exception as error:
            print(f"Não foi possível executar a suíte: {error}", file=sys.stderr); return 2
        print(json.dumps(report, ensure_ascii=False, indent=2))
        if args.output:
            destination = Path(args.output); destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Relatório salvo em: {destination}")
        return 1 if report["status"] != "PASS" else 0
    if args.command != "run": parser.print_help(); return 0
    results = _demo_results(); summary = summarize(results)
    if args.format == "json": print(json.dumps(build_report(results), ensure_ascii=False, indent=2, default=str))
    else:
        print("EDUTEST — execução demonstrativa"); print("-" * 48)
        for result in results: print(f"{result.status.value:8} {result.test_id} — {result.name}\n         {result.details}")
        print("-" * 48); print(f"Resumo: {summary['PASS']} PASS | {summary['FAIL']} FAIL | {summary['BLOCKED']} BLOCKED | Total: {summary['TOTAL']}")
    if args.output: print(f"Relatório salvo em: {write_json_report(results, args.output)}")
    return 0

if __name__ == "__main__": sys.exit(main())
