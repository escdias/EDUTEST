"""Persistência SQLite do histórico de execuções do EDUTEST."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any


def database_path() -> Path:
    """Retorna o caminho do banco, configurável por variável de ambiente."""
    return Path(os.getenv("EDUTEST_DB_PATH", "data/edutest.sqlite3"))


class RunStore:
    """Armazena execuções e resultados em SQLite."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else database_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=15)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @staticmethod
    def _json(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, default=str)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    suite_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    finished_at TEXT NOT NULL,
                    duration_ms INTEGER NOT NULL,
                    trigger_source TEXT NOT NULL,
                    summary_json TEXT NOT NULL
                )"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS run_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL REFERENCES runs(run_id) ON DELETE CASCADE,
                    test_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    expected_json TEXT,
                    actual_json TEXT,
                    details TEXT NOT NULL,
                    evidence_json TEXT NOT NULL
                )"""
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_runs_started_at ON runs(started_at DESC)"
            )

    def save_run(self, run: dict[str, Any], results: list[dict[str, Any]]) -> None:
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO runs
                (run_id, suite_name, status, started_at, finished_at, duration_ms,
                 trigger_source, summary_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    run["run_id"], run["suite_name"], run["status"],
                    run["started_at"], run["finished_at"], run["duration_ms"],
                    run["trigger_source"], self._json(run["summary"]),
                ),
            )
            connection.executemany(
                """INSERT INTO run_results
                (run_id, test_id, name, status, expected_json, actual_json, details, evidence_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                [
                    (
                        run["run_id"], item["test_id"], item["name"], item["status"],
                        self._json(item.get("expected")), self._json(item.get("actual")),
                        item.get("details", ""), self._json(item.get("evidence", [])),
                    )
                    for item in results
                ],
            )

    def list_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 100))
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM runs ORDER BY started_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._run_row(row) for row in rows]

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM runs WHERE run_id = ?", (run_id,)
            ).fetchone()
            if row is None:
                return None
            result_rows = connection.execute(
                "SELECT * FROM run_results WHERE run_id = ? ORDER BY id", (run_id,)
            ).fetchall()
        record = self._run_row(row)
        record["results"] = [self._result_row(item) for item in result_rows]
        return record

    def overview(self) -> dict[str, Any]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT summary_json FROM runs"
            ).fetchall()
            total_runs = connection.execute("SELECT COUNT(*) FROM runs").fetchone()[0]
        totals = {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "NOT_RUN": 0, "TOTAL": 0}
        for row in rows:
            summary = json.loads(row["summary_json"])
            for key in totals:
                totals[key] += int(summary.get(key, 0))
        pass_rate = round((totals["PASS"] / totals["TOTAL"]) * 100, 1) if totals["TOTAL"] else 0.0
        return {
            "runs_total": total_runs,
            "checks": totals,
            "pass_rate": pass_rate,
            "problems": totals["FAIL"] + totals["BLOCKED"],
        }

    @staticmethod
    def _run_row(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "run_id": row["run_id"],
            "suite_name": row["suite_name"],
            "status": row["status"],
            "started_at": row["started_at"],
            "finished_at": row["finished_at"],
            "duration_ms": row["duration_ms"],
            "trigger_source": row["trigger_source"],
            "summary": json.loads(row["summary_json"]),
        }

    @staticmethod
    def _result_row(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "test_id": row["test_id"],
            "name": row["name"],
            "status": row["status"],
            "expected": json.loads(row["expected_json"]) if row["expected_json"] is not None else None,
            "actual": json.loads(row["actual_json"]) if row["actual_json"] is not None else None,
            "details": row["details"],
            "evidence": json.loads(row["evidence_json"]),
        }
