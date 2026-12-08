"""Tamper-evident audit log.

Every tool call is recorded as a hash-chained event. The MVP stores events in
SQLite; production deployments can ship the same JSONL events to a WORM store
or SIEM. No raw business data is written to the log.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


class AuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                event_json TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                hash TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def append(self, event: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            row = self._conn.execute(
                "SELECT hash FROM audit_events ORDER BY id DESC LIMIT 1"
            ).fetchone()
            prev_hash = row["hash"] if row else "GENESIS"
            payload = dict(event)
            payload.setdefault("ts", datetime.now(timezone.utc).isoformat())
            payload["prev_hash"] = prev_hash
            digest = hashlib.sha256((prev_hash + _canonical(payload)).encode("utf-8")).hexdigest()
            payload["hash"] = digest
            self._conn.execute(
                "INSERT INTO audit_events (ts, event_json, prev_hash, hash) VALUES (?, ?, ?, ?)",
                (payload["ts"], _canonical(payload), prev_hash, digest),
            )
            self._conn.commit()
            return payload

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        safe_limit = max(1, min(int(limit), 200))
        with self._lock:
            rows = self._conn.execute(
                "SELECT event_json FROM audit_events ORDER BY id DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
        return [json.loads(row["event_json"]) for row in rows]

    def verify(self) -> dict[str, Any]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, event_json, prev_hash, hash FROM audit_events ORDER BY id ASC"
            ).fetchall()
        prev_hash = "GENESIS"
        checked = 0
        for row in rows:
            payload = json.loads(row["event_json"])
            payload_without_hash = {k: v for k, v in payload.items() if k != "hash"}
            expected = hashlib.sha256(
                (prev_hash + _canonical(payload_without_hash)).encode("utf-8")
            ).hexdigest()
            if row["prev_hash"] != prev_hash or row["hash"] != expected:
                return {
                    "valid": False,
                    "checked": checked,
                    "broken_at": row["id"],
                    "reason": "Hash chain mismatch",
                }
            prev_hash = row["hash"]
            checked += 1
        return {"valid": True, "checked": checked, "last_hash": prev_hash}

    def close(self) -> None:
        self._conn.close()
