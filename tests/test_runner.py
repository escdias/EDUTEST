from edutest.core.runner import TestRunner
from edutest.core.models import TestStatus


def test_runner_pass():
    result = TestRunner().run_test("001", "Teste aprovado", lambda: 10, expected=10)
    assert result.status is TestStatus.PASS


def test_runner_fail():
    result = TestRunner().run_test("002", "Teste reprovado", lambda: 5, expected=10)
    assert result.status is TestStatus.FAIL


def test_runner_exception_is_blocked():
    def action():
        raise ValueError("Erro simulado")

    result = TestRunner().run_test("003", "Teste de exceção", action, expected=10)
    assert result.status is TestStatus.BLOCKED
    assert "Erro simulado" in result.details
