"""Dashboard web do EDUTEST e API de histórico/autotestes."""

from __future__ import annotations

import os
import secrets
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from edutest import __version__
from edutest.core.models import TestResult, TestStatus
from edutest.core.runner import run_check, summarize
from edutest.reports import build_report
from edutest.storage import RunStore

security = HTTPBasic(auto_error=False)


def require_dashboard_access(
    credentials: Annotated[HTTPBasicCredentials | None, Depends(security)],
) -> str:
    """Aplica HTTP Basic quando as credenciais estão configuradas.

    Em produção, credenciais são obrigatórias. Em ambiente local de desenvolvimento,
    o dashboard permanece sem login por padrão e deve ficar restrito ao próprio aparelho.
    """
    username = os.getenv("EDUTEST_USERNAME")
    password = os.getenv("EDUTEST_PASSWORD")
    production = os.getenv("EDUTEST_ENV", "development").lower() == "production"

    if bool(username) != bool(password):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Configure EDUTEST_USERNAME e EDUTEST_PASSWORD juntos.",
        )
    if production and not username:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Acesso bloqueado: configure credenciais antes de publicar o dashboard.",
        )
    if not username:
        return "local-development"

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação necessária.",
            headers={"WWW-Authenticate": "Basic"},
        )

    valid_user = secrets.compare_digest(credentials.username, username)
    valid_password = secrets.compare_digest(credentials.password, password or "")
    if not (valid_user and valid_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


def get_store() -> RunStore:
    return RunStore()


app = FastAPI(
    title="EDUTEST Dashboard",
    description="Painel de acompanhamento e autotestes do EDUTEST.",
    version=__version__,
    dependencies=[Depends(require_dashboard_access)],
)

TEMPLATE_PATH = Path(__file__).parent / "templates" / "dashboard.html"


@app.get("/", include_in_schema=False)
def dashboard() -> FileResponse:
    return FileResponse(TEMPLATE_PATH, media_type="text/html; charset=utf-8")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "service": "EDUTEST", "version": __version__}


@app.get("/api/overview")
def overview(store: Annotated[RunStore, Depends(get_store)]) -> dict:
    result = store.overview()
    result["environments"] = [
        {
            "id": "edutest-core",
            "name": "Núcleo EDUTEST",
            "state": "ACTIVE",
            "description": "Autotestes internos do motor e da camada de relatórios.",
        },
        {
            "id": "eduai",
            "name": "EDUAI",
            "state": "PLANNED",
            "description": "Aguardando adaptador e ambiente de homologação; ainda não conectado.",
        },
    ]
    return result


def run_self_test() -> tuple[dict, list[TestResult]]:
    """Executa verificações seguras do próprio núcleo; não acessa apps externos."""
    started_clock = time.perf_counter()
    started_at = datetime.now(timezone.utc).isoformat()
    runner_results: list[TestResult] = []

    runner_results.append(
        run_check(
            "SELF-001",
            "O runner reconhece uma condição aprovada",
            lambda: run_check("INNER-1", "interno", lambda: 7, expected=7).status is TestStatus.PASS,
            expected=True,
        )
    )
    runner_results.append(
        run_check(
            "SELF-002",
            "O runner identifica uma divergência",
            lambda: run_check("INNER-2", "interno", lambda: 3, expected=9).status is TestStatus.FAIL,
            expected=True,
        )
    )
    runner_results.append(
        run_check(
            "SELF-003",
            "Exceções são classificadas como bloqueio",
            lambda: run_check(
                "INNER-3", "interno", lambda: 1 / 0, expected=1
            ).status is TestStatus.BLOCKED,
            expected=True,
        )
    )
    runner_results.append(
        run_check(
            "SELF-004",
            "O resumo contabiliza os estados corretamente",
            lambda: summarize([
                TestResult("A", "A", TestStatus.PASS),
                TestResult("B", "B", TestStatus.FAIL),
                TestResult("C", "C", TestStatus.BLOCKED),
            ]) == {"PASS": 1, "FAIL": 1, "BLOCKED": 1, "NOT_RUN": 0, "TOTAL": 3},
            expected=True,
        )
    )
    runner_results.append(
        run_check(
            "SELF-005",
            "Os resultados podem ser convertidos para JSON",
            lambda: build_report([
                TestResult("JSON-1", "Serialização", TestStatus.PASS)
            ])["results"][0]["status"] == "PASS",
            expected=True,
        )
    )

    summary = summarize(runner_results)
    overall_status = (
        TestStatus.FAIL.value if summary["FAIL"]
        else TestStatus.BLOCKED.value if summary["BLOCKED"]
        else TestStatus.PASS.value
    )
    finished_at = datetime.now(timezone.utc).isoformat()
    duration_ms = max(0, int((time.perf_counter() - started_clock) * 1000))
    run_id = uuid.uuid4().hex[:12]

    run = {
        "run_id": run_id,
        "suite_name": "Autoteste do núcleo EDUTEST",
        "status": overall_status,
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_ms": duration_ms,
        "trigger_source": "dashboard",
        "summary": summary,
    }
    return run, runner_results


@app.post("/api/runs/self-test", status_code=status.HTTP_201_CREATED)
def execute_self_test(store: Annotated[RunStore, Depends(get_store)]) -> dict:
    run, results = run_self_test()
    store.save_run(run, [item.to_dict() for item in results])
    saved = store.get_run(run["run_id"])
    if saved is None:  # proteção contra falha inesperada de persistência
        raise HTTPException(status_code=500, detail="Não foi possível recuperar a execução salva.")
    return saved


@app.get("/api/runs")
def list_runs(
    store: Annotated[RunStore, Depends(get_store)],
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[dict]:
    return store.list_runs(limit)


@app.get("/api/runs/{run_id}")
def get_run(run_id: str, store: Annotated[RunStore, Depends(get_store)]) -> dict:
    record = store.get_run(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Execução não encontrada.")
    return record


@app.get("/api/runs/{run_id}/report.json")
def download_report(run_id: str, store: Annotated[RunStore, Depends(get_store)]) -> JSONResponse:
    record = store.get_run(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Execução não encontrada.")
    report_results = [
        TestResult(
            test_id=item["test_id"],
            name=item["name"],
            status=TestStatus(item["status"]),
            expected=item["expected"],
            actual=item["actual"],
            details=item["details"],
            evidence=item["evidence"],
        )
        for item in record["results"]
    ]
    report = build_report(report_results)
    report["run"] = {key: value for key, value in record.items() if key != "results"}
    return JSONResponse(
        content=report,
        headers={"Content-Disposition": f'attachment; filename="edutest-{run_id}.json"'},
    )
