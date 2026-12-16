"""Execução e consolidação de casos de teste."""

from collections.abc import Callable, Iterable
from typing import Any

from .models import TestResult, TestStatus


def run_check(
    test_id: str,
    name: str,
    action: Callable[[], Any],
    expected: Any = True,
) -> TestResult:
    """Executa uma ação e compara o retorno com o valor esperado.

    Uma exceção durante a execução resulta em BLOCKED, não em FAIL:
    nesse caso, a condição não pôde ser avaliada de forma confiável.
    """
    if not test_id or not test_id.strip():
        raise ValueError("test_id não pode ser vazio.")
    if not name or not name.strip():
        raise ValueError("name não pode ser vazio.")
    if not callable(action):
        raise TypeError("action precisa ser uma função ou objeto chamável.")

    try:
        actual = action()
    except Exception as error:
        return TestResult(
            test_id=test_id,
            name=name,
            status=TestStatus.BLOCKED,
            expected=expected,
            actual=None,
            details=f"{type(error).__name__}: {error}",
        )

    passed = actual == expected
    return TestResult(
        test_id=test_id,
        name=name,
        status=TestStatus.PASS if passed else TestStatus.FAIL,
        expected=expected,
        actual=actual,
        details=(
            "Condição esperada satisfeita."
            if passed
            else "Resultado obtido diferente do resultado esperado."
        ),
    )


def summarize(results: Iterable[TestResult]) -> dict[str, int]:
    """Conta resultados por estado e calcula o total."""
    summary = {
        TestStatus.PASS.value: 0,
        TestStatus.FAIL.value: 0,
        TestStatus.BLOCKED.value: 0,
        TestStatus.NOT_RUN.value: 0,
        "TOTAL": 0,
    }

    for result in results:
        summary[result.status.value] += 1
        summary["TOTAL"] += 1

    return summary


class TestRunner:
    """Fachada simples para executar casos de teste."""

    __test__ = False

    def run_test(
        self,
        test_id: str,
        name: str,
        action: Callable[[], Any],
        expected: Any = True,
    ) -> TestResult:
        return run_check(test_id, name, action, expected)
