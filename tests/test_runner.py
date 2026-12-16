from edutest.core.runner import TestRunner
from edutest.core.models import TestStatus


def test_runner_pass():
    runner = TestRunner()

    result = runner.run_test(
        test_id="001",
        name="Teste aprovado",
        action=lambda: 10,
        expected=10,
    )

    assert result.status == TestStatus.PASS


def test_runner_fail():
    runner = TestRunner()

    result = runner.run_test(
        test_id="002",
        name="Teste reprovado",
        action=lambda: 5,
        expected=10,
    )

    assert result.status == TestStatus.FAIL


def test_runner_exception():
    runner = TestRunner()

    def action():
        raise ValueError("Erro simulado")

    result = runner.run_test(
        test_id="003",
        name="Teste de exceção",
        action=action,
        expected=10,
    )

    # Uma exceção impede a conclusão normal do teste.
    assert result.status == TestStatus.BLOCKED
    assert "Erro simulado" in result.details
