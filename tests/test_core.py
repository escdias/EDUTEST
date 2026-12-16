from edutest.core.models import TestStatus
from edutest.core.runner import run_check, summarize


def test_check_passes_for_expected_value():
    result = run_check("T1", "Teste verdadeiro", lambda: True)
    assert result.status is TestStatus.PASS


def test_false_check_fails():
    result = run_check("T2", "Teste falso", lambda: False)
    assert result.status is TestStatus.FAIL


def test_exception_is_blocked():
    def explode():
        raise RuntimeError("Indisponível")

    result = run_check("T3", "Teste com exceção", explode)
    assert result.status is TestStatus.BLOCKED
    assert "Indisponível" in result.details


def test_summary_counts_all_statuses():
    results = [
        run_check("T1", "Teste 1", lambda: True),
        run_check("T2", "Teste 2", lambda: False),
        run_check("T3", "Teste 3", lambda: 1 / 0),
    ]
    summary = summarize(results)
    assert summary == {
        "PASS": 1, "FAIL": 1, "BLOCKED": 1, "NOT_RUN": 0, "TOTAL": 3
    }


def test_invalid_test_id_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        run_check(" ", "Teste", lambda: True)


def test_non_callable_action_is_rejected():
    import pytest
    with pytest.raises(TypeError):
        run_check("T1", "Teste", "not callable")
