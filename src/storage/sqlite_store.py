from __future__ import annotations

import sqlite3
from pathlib import Path


class SQLiteStateStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS line_state (
                    line TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    fingerprint TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def get_fingerprints(self, lines: tuple[str, ...]) -> dict[str, str]:
        if not lines:
            return {}
        placeholders = ",".join("?" for _ in lines)
        with self._connect() as conn:
            rows = conn.execute(
                f"SELECT line, fingerprint FROM line_state WHERE line IN ({placeholders})",
                lines,
            ).fetchall()
        return {line: fp for line, fp in rows}

    def upsert_state(self, line: str, status: str, fingerprint: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO line_state (line, status, fingerprint, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(line) DO UPDATE SET
                    status = excluded.status,
                    fingerprint = excluded.fingerprint,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (line, status, fingerprint),
            )
