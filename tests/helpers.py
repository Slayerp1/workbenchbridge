"""Shared test helpers.

Tests use a temporary demo directory so they never touch the checked-in demo
databases or the local audit log.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from workbenchbridge.config import AppConfig, ConnectorConfig
from workbenchbridge.demo import seed

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def make_config(root: Path) -> AppConfig:
    seed(root)
    data = root / "examples" / "demo" / "data"
    return AppConfig(
        path=root / "config.json",
        base_dir=root,
        host="127.0.0.1",
        port=0,
        admin_token="test-admin",
        manifest_path=PROJECT_ROOT / "config" / "manifest.json",
        policy_path=PROJECT_ROOT / "config" / "policy.json",
        users_path=PROJECT_ROOT / "config" / "users.json",
        audit_path=root / "audit.db",
        connectors=(
            ConnectorConfig("crm", "sqlite", data / "crm.db"),
            ConnectorConfig("erp", "sqlite", data / "erp.db"),
            ConnectorConfig("finance", "sqlite", data / "finance.db"),
            ConnectorConfig("knowledge", "sqlite", data / "knowledge.db"),
        ),
    )


class TempProject:
    def __enter__(self) -> Path:
        self._tmp = tempfile.TemporaryDirectory()
        return Path(self._tmp.name)

    def __exit__(self, exc_type, exc, tb) -> None:
        self._tmp.cleanup()
