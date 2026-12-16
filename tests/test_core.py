from edutest.core.models import TestStatus
from edutest.core.runner import run_check, summarize


def test_check_passes_only_for_true():
    result = run_check(
        "T1", "Teste verdadeiro", lambda: True
    )
    assert result.status is TestStatus.PASS


def test_false_check_fails():
    result = run_check(
        "T2", "Teste falso", lambda: False
    )
    assert result.status is TestStatus.FAIL


def test_exception_is_blocked():

    def explode():
        raise RuntimeError("Indisponível")

    result = run_check(
        "T3", "Teste com exceção", explode
    )
    assert result.status is TestStatus.BLOCKED


def test_summary_counts_statuses():
    results = [
        run_check("T1", "Teste 1", lambda: True),
        run_check("T2", "Teste 2", lambda: False),
    ]

    summary = summarize(results)

    assert summary["PASS"] == 1
    assert summary["FAIL"] == 1
    assert summary["TOTAL"] == 2
