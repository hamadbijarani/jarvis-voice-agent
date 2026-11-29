"""Context / daily / core memory with full-text search.

Facts are also mirrored into plain Markdown so the user can read and edit them.
FTS5 is used when available; a LIKE fallback keeps the store usable elsewhere.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable


class MemoryStore:
    def __init__(
        self,
        db_path: str | Path,
        memory_dir: str | Path,
        recent_days: int = 2,
        summary_days: int = 13,
    ):
        self.db_path = Path(db_path).expanduser()
        self.memory_dir = Path(memory_dir).expanduser()
        self.recent_days = recent_days
        self.summary_days = summary_days
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._fts = True
        self._setup()

    def _setup(self) -> None:
        with self.conn:
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS facts ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, tier TEXT NOT NULL, "
                "text TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
            )
            self.conn.execute(
                "CREATE TABLE IF NOT EXISTS daily ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, "
                "text TEXT NOT NULL)"
            )
            try:
                self.conn.execute(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS facts_fts USING fts5("
                    "text, content='facts', content_rowid='id')"
                )
            except sqlite3.OperationalError:
                self._fts = False

    def add_fact(self, text: str, tier: str = "core") -> int:
        text = text.strip()
        if not text:
            raise ValueError("Empty fact")
        with self.conn:
            cursor = self.conn.execute(
                "INSERT INTO facts(tier, text) VALUES (?, ?)", (tier, text)
            )
            rowid = int(cursor.lastrowid)
            if self._fts:
                self.conn.execute(
                    "INSERT INTO facts_fts(rowid, text) VALUES (?, ?)", (rowid, text)
                )
        self._mirror(tier, text)
        return rowid

    def search(self, query: str, limit: int = 5) -> list[str]:
        query = query.strip()
        if not query:
            return []
        if self._fts:
            safe = '"' + query.replace('"', '""') + '"'
            rows = self.conn.execute(
                "SELECT f.text FROM facts_fts j JOIN facts f ON f.id = j.rowid "
                "WHERE facts_fts MATCH ? LIMIT ?",
                (safe, limit),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT text FROM facts WHERE text LIKE ? LIMIT ?",
                (f"%{query}%", limit),
            ).fetchall()
        return [row["text"] for row in rows]

    def append_daily(self, text: str) -> None:
        from datetime import date

        with self.conn:
            self.conn.execute(
                "INSERT INTO daily(day, text) VALUES (?, ?)",
                (date.today().isoformat(), text.strip()),
            )

    def recent_daily(self, limit: int = 20) -> Iterable[str]:
        rows = self.conn.execute(
            "SELECT day, text FROM daily ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [f"{row['day']}: {row['text']}" for row in rows]

    def _mirror(self, tier: str, text: str) -> None:
        path = self.memory_dir / f"{tier}.md"
        with path.open("a", encoding="utf-8") as fh:
            fh.write(f"- {text}\n")

    def close(self) -> None:
        self.conn.close()
