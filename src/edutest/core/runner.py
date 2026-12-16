from typing import Any, Callable

from .models import TestResult, TestStatus


def run_check(
    test_id: str,
    name: str,
    action: Callable[[], Any],
    expected: Any = True,
) -> TestResult:

    try:
        actual = action()

        status = (
            TestStatus.PASS
            if actual == expected
            else TestStatus.FAIL
        )

        return TestResult(
            test_id=test_id,
            name=name,
            status=status,
            expected=expected,
            actual=actual,
            details="Teste executado com sucesso."
        )

    except Exception as error:

        return TestResult(
            test_id=test_id,
            name=name,
            status=TestStatus.BLOCKED,
            expected=expected,
            actual=None,
            details=f"Teste bloqueado: {error}"
        )


def summarize(results: list[TestResult]) -> dict:

    summary = {
        "PASS": 0,
        "FAIL": 0,
        "BLOCKED": 0,
        "NOT_RUN": 0,
        "TOTAL": len(results),
    }

    for result in results:
        summary[result.status.value] += 1

    return summary


class TestRunner:

    def run_test(
        self,
        test_id: str,
        name: str,
        action: Callable[[], Any],
        expected: Any,
    ) -> TestResult:

        return run_check(
            test_id,
            name,
            action,
            expected
        )
