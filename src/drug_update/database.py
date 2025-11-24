from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable

from .models import RegulatoryRecord


class Database:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_schema()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.commit()
            conn.close()

    def _ensure_schema(self) -> None:
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    event_date TEXT NOT NULL,
                    region TEXT NOT NULL,
                    status TEXT NOT NULL,
                    summary TEXT,
                    product_name TEXT,
                    raw TEXT,
                    UNIQUE(source, source_id)
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_records_date ON records(event_date);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_records_region ON records(region);")
            conn.commit()

    def upsert_records(self, records: Iterable[RegulatoryRecord]) -> int:
        inserted = 0
        with self.connect() as conn:
            for record in records:
                payload = record.as_row()
                try:
                    conn.execute(
                        """
                        INSERT INTO records (
                            source, source_id, title, url, event_date, region, status, summary, product_name, raw
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(source, source_id) DO UPDATE SET
                            title=excluded.title,
                            url=excluded.url,
                            event_date=excluded.event_date,
                            region=excluded.region,
                            status=excluded.status,
                            summary=excluded.summary,
                            product_name=excluded.product_name,
                            raw=excluded.raw;
                        """,
                        (
                            payload["source"],
                            payload["source_id"],
                            payload["title"],
                            payload["url"],
                            payload["event_date"],
                            payload["region"],
                            payload["status"],
                            payload["summary"],
                            payload["product_name"],
                            json.dumps(payload["raw"], ensure_ascii=False),
                        ),
                    )
                    inserted += 1
                except sqlite3.Error:
                    # Conflict update is already handled by ON CONFLICT, so errors here are genuine.
                    raise
        return inserted

    def list_by_date(self, target_date: str):
        with self.connect() as conn:
            cursor = conn.execute(
                "SELECT * FROM records WHERE event_date = ? ORDER BY region, source, title",
                (target_date,),
            )
            return cursor.fetchall()

    def all_recent(self, since_date: str):
        with self.connect() as conn:
            cursor = conn.execute(
                "SELECT * FROM records WHERE event_date >= ? ORDER BY event_date DESC",
                (since_date,),
            )
            return cursor.fetchall()

    def records_between(self, since_date: str, to_date: str):
        """Fetch records between two dates inclusive, ordered by region then date desc."""

        with self.connect() as conn:
            cursor = conn.execute(
                """
                SELECT *
                FROM records
                WHERE event_date >= ? AND event_date <= ?
                ORDER BY region ASC, event_date DESC
                """,
                (since_date, to_date),
            )
            return cursor.fetchall()
