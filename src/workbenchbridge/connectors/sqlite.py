"""SQLite federation connector.

The MVP uses one in-memory SQLite connection with each source database attached
under its logical name. That demonstrates governed cross-source joins without
copying data into a new warehouse. Production can replace this with DuckDB,
Trino, a warehouse connector or a remote MCP proxy behind the same interface.
"""

from __future__ import annotations

import re
import sqlite3
import threading
from pathlib import Path
from typing import Any, Iterable

from ..config import ConnectorConfig

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class ConnectorError(RuntimeError):
    """Raised when a source cannot be attached or queried."""


class SQLiteFederation:
    def __init__(self, connectors: Iterable[ConnectorConfig]):
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(":memory:", check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.sources: dict[str, Path] = {}
        for connector in connectors:
            if connector.type != "sqlite":
                raise ConnectorError(
                    f"Unsupported connector type '{connector.type}' for '{connector.name}'."
                )
            if not _IDENTIFIER.match(connector.name):
                raise ConnectorError(f"Invalid connector name: {connector.name}")
            if connector.path is None or not connector.path.exists():
                raise ConnectorError(f"Source database not found: {connector.path}")
            self._conn.execute(
                f"ATTACH DATABASE ? AS {connector.name}",
                (str(connector.path),),
            )
            self.sources[connector.name] = connector.path

    def query(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        with self._lock:
            try:
                cursor = self._conn.execute(sql, params or {})
                return [dict(row) for row in cursor.fetchall()]
            except sqlite3.Error as exc:
                raise ConnectorError(f"Source query failed: {exc}") from exc

    def scalar(self, sql: str, params: dict[str, Any] | None = None) -> Any:
        rows = self.query(sql, params)
        if not rows:
            return None
        return next(iter(rows[0].values()))

    def close(self) -> None:
        with self._lock:
            self._conn.close()
