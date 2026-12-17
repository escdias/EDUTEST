"""Adaptador inicial para verificações HTTP de APIs e serviços externos."""
from __future__ import annotations
from collections.abc import Iterable
from typing import Any
from urllib.parse import urlsplit
import httpx
from edutest.core.models import TestResult, TestStatus
from edutest.core.runner import summarize

ALLOWED_METHODS = {"GET", "HEAD"}

def _json_value(payload: Any, dotted_path: str) -> Any:
    value = payload
    for part in dotted_path.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            raise KeyError(f"Caminho JSON não encontrado: {dotted_path}")
    return value

def check_endpoint(test: dict[str, Any], *, timeout: float = 8.0,
                   transport: httpx.BaseTransport | None = None) -> TestResult:
    """Executa somente GET/HEAD. Não envia credenciais nem segue redirecionamentos."""
    test_id = str(test.get("test_id", "")).strip()
    name = str(test.get("name", "")).strip()
    url = str(test.get("url", "")).strip()
    method = str(test.get("method", "GET")).upper().strip()
    expected_status = test.get("expected_status", 200)
    json_path = test.get("json_path")
    expected_value = test.get("expected_value")
    if not test_id or not name:
        raise ValueError("Cada teste precisa de test_id e name.")
    if method not in ALLOWED_METHODS:
        raise ValueError("Método não permitido. Nesta versão, use somente GET ou HEAD.")
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("URL inválida: informe um endereço HTTP ou HTTPS completo.")
    if parsed.username or parsed.password:
        raise ValueError("Não inclua usuário ou senha na URL.")
    if not isinstance(expected_status, int) or not 100 <= expected_status <= 599:
        raise ValueError("expected_status deve ser um código HTTP entre 100 e 599.")
    try:
        with httpx.Client(timeout=timeout, follow_redirects=False, transport=transport) as client:
            response = client.request(method, url)
        actual: Any = response.status_code
        if response.status_code != expected_status:
            return TestResult(test_id, name, TestStatus.FAIL, expected_status, actual,
                              f"Status HTTP diferente do esperado: recebido {actual}.", [url])
        if json_path:
            try:
                actual = _json_value(response.json(), str(json_path))
            except Exception as error:
                return TestResult(test_id, name, TestStatus.FAIL, expected_value, None,
                                  f"Não foi possível validar o campo JSON: {error}", [url])
            passed = actual == expected_value
            return TestResult(test_id, name, TestStatus.PASS if passed else TestStatus.FAIL,
                              expected_value, actual,
                              "Campo JSON corresponde ao esperado." if passed else "Campo JSON diferente do esperado.", [url])
        return TestResult(test_id, name, TestStatus.PASS, expected_status, actual,
                          "Endpoint respondeu com o status HTTP esperado.", [url])
    except Exception as error:
        return TestResult(test_id, name, TestStatus.BLOCKED, expected_status, None,
                          f"{type(error).__name__}: {error}", [url])

def run_api_suite(config: dict[str, Any], *, transport: httpx.BaseTransport | None = None) -> dict[str, Any]:
    """Executa uma suíte declarativa de endpoints, sem executar comandos arbitrários."""
    tests = config.get("tests")
    if not isinstance(tests, list) or not tests:
        raise ValueError("A configuração precisa conter uma lista não vazia em 'tests'.")
    if len(tests) > 25:
        raise ValueError("O limite desta versão é de 25 verificações por execução.")
    results = [check_endpoint(item, transport=transport) for item in tests]
    summary = summarize(results)
    status = "FAIL" if summary["FAIL"] else "BLOCKED" if summary["BLOCKED"] else "PASS"
    return {
        "tool": "EDUTEST", "version": "0.4.0",
        "suite_name": str(config.get("suite_name", "Suíte de API externa")),
        "status": status, "summary": summary,
        "results": [item.to_dict() for item in results],
    }
