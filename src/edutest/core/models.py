"""Modelos de dados e estados padronizados do EDUTEST."""

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class TestStatus(str, Enum):
    """Estados possíveis de um caso de teste.

    __test__ = False impede que o Pytest tente coletar esta classe como teste.
    """

    __test__ = False

    PASS = "PASS"
    FAIL = "FAIL"
    BLOCKED = "BLOCKED"
    NOT_RUN = "NOT_RUN"


@dataclass
class TestResult:
    """Resultado individual de uma verificação."""

    test_id: str
    name: str
    status: TestStatus
    expected: Any = None
    actual: Any = None
    details: str = ""
    evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Converte o resultado para uma estrutura serializável em JSON."""
        data = asdict(self)
        data["status"] = self.status.value
        return data
