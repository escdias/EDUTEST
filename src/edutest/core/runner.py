from collections.abc import Callable, Iterable

from edutest.core.models import TestResult, TestStatus


def run_check(
    test_id: str,
    name: str,
    check: Callable[[], bool],
    expected: str = "condição verdadeira"
) -> TestResult:

    try:
        actual = check()

    except Exception as exc:
        return TestResult(
            test_id=test_id,
            name=name,
            status=TestStatus.BLOCKED,
            expected=expected,
            details=f"{type(exc).__name__}: {exc}"
        )

    status = (
        TestStatus.PASS
        if actual is True
        else TestStatus.FAIL
    )

    return TestResult(
        test_id=test_id,
        name=name,
        status=status,
        expected=expected,
        actual=actual,
        details="Verificação concluída."
    )


def summarize(results: Iterable[TestResult]) -> dict[str, int]:

    counts = {
        status.value: 0
        for status in TestStatus
    }

    for result in results:
        counts[result.status.value] += 1

    counts["TOTAL"] = sum(counts.values())

    return counts
