"""SQLite storage for incoming messages (lives under data/, which is gitignored)."""

from __future__ import annotations

import sqlite3
import time
from collections.abc import Iterable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path

from assistant.parsing import IncomingMessage

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id              TEXT PRIMARY KEY,
    chat_id         TEXT NOT NULL,
    sender          TEXT NOT NULL,
    sender_name     TEXT,
    text            TEXT NOT NULL,
    timestamp       INTEGER NOT NULL,
    phone_number_id TEXT,
    group_id        TEXT,
    reply_to_id     TEXT,
    received_at     INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS messages_by_chat ON messages (chat_id, timestamp);
"""

COLUMNS = (
    "id",
    "chat_id",
    "sender",
    "sender_name",
    "text",
    "timestamp",
    "phone_number_id",
    "group_id",
    "reply_to_id",
)


class MessageStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        # One short-lived connection per call: safe across threads, nothing held open.
        with closing(sqlite3.connect(self.path, timeout=10)) as conn, conn:
            yield conn

    def save(self, messages: Iterable[IncomingMessage]) -> int:
        """Store messages. Meta redelivers webhooks, so known IDs are skipped.

        Returns how many messages were new.
        """
        now = int(time.time())
        rows = [(*(getattr(m, c) for c in COLUMNS), now) for m in messages]
        if not rows:
            return 0
        placeholders = ", ".join("?" * (len(COLUMNS) + 1))
        sql = (
            f"INSERT OR IGNORE INTO messages ({', '.join(COLUMNS)}, received_at) "  # noqa: S608
            f"VALUES ({placeholders})"
        )
        with self._connect() as conn:
            before = conn.total_changes
            conn.executemany(sql, rows)
            return conn.total_changes - before

    def get(self, message_id: str) -> IncomingMessage | None:
        with self._connect() as conn:
            row = conn.execute(
                f"SELECT {', '.join(COLUMNS)} FROM messages WHERE id = ?",  # noqa: S608
                (message_id,),
            ).fetchone()
        return IncomingMessage(**dict(zip(COLUMNS, row, strict=True))) if row else None

    def count(self) -> int:
        with self._connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
