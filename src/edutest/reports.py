"""Exportação de relatórios EDUTEST."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .core.models import TestResult
from .core.runner import summarize


def build_report(results: Iterable[TestResult]) -> dict:
    """Monta um relatório estruturado com data, resumo e resultados."""
    items = list(results)
    return {
        "tool": "EDUTEST",
        "report_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summarize(items),
        "results": [item.to_dict() for item in items],
    }


def write_json_report(results: Iterable[TestResult], destination: str | Path) -> Path:
    """Grava o relatório em JSON UTF-8."""
    path = Path(destination)
    path.parent.mkdir(parents=True, exist_ok=True)
    report = build_report(results)
    path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, default=str) + "\n",
        encoding="utf-8",
    )
    return path
