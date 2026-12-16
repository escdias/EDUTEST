from typing import Any, Callable

from .models import TestResult, TestStatus


class TestRunner:

    def run_test(
        self,
        test_id: str,
        name: str,
        action: Callable[[], Any],
        expected: Any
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
                status=TestStatus.FAIL,
                expected=expected,
                actual=None,
                details=f"Erro na execução: {error}"
            )
