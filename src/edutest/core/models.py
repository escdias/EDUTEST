from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TestStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"
    NOT_RUN = "NOT_RUN"


@dataclass
class TestResult:
    test_id: str
    name: str
    status: TestStatus
    expected: Any = None
    actual: Any = None
    details: str = ""
    evidence: list[str] = field(default_factory=list)
