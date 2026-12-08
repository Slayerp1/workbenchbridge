"""Configuration loading for WorkbenchBridge.

The MVP intentionally uses JSON instead of YAML so the server has zero
third-party runtime dependencies. YAML support can be added later without
changing the public configuration model.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    """Raised when the configuration file is missing or malformed."""


@dataclass(frozen=True)
class ConnectorConfig:
    name: str
    type: str
    path: Path | None = None
    options: dict[str, Any] | None = None


@dataclass(frozen=True)
class AppConfig:
    path: Path
    base_dir: Path
    host: str
    port: int
    admin_token: str
    manifest_path: Path
    policy_path: Path
    users_path: Path
    audit_path: Path
    connectors: tuple[ConnectorConfig, ...]

    @classmethod
    def load(cls, path: str | Path) -> "AppConfig":
        config_path = Path(path).expanduser().resolve()
        if not config_path.exists():
            raise ConfigError(f"Configuration file not found: {config_path}")

        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"Invalid JSON in {config_path}: {exc}") from exc

        base_dir = config_path.parent

        def resolve(value: str) -> Path:
            candidate = Path(value).expanduser()
            if candidate.is_absolute():
                return candidate
            return (base_dir / candidate).resolve()

        server = data.get("server", {})
        host = str(server.get("host", "127.0.0.1"))
        port = int(server.get("port", 8787))
        admin_token = str(data.get("admin_token", "change-me-admin"))

        try:
            manifest_path = resolve(data["manifest"])
            policy_path = resolve(data["policy"])
            users_path = resolve(data["users"])
            audit_path = resolve(data.get("audit_db", "audit.db"))
        except KeyError as exc:
            raise ConfigError(f"Missing required configuration key: {exc}") from exc

        connectors: list[ConnectorConfig] = []
        for item in data.get("connectors", []):
            name = str(item["name"])
            ctype = str(item.get("type", "sqlite"))
            connector_path = resolve(item["path"]) if item.get("path") else None
            connectors.append(
                ConnectorConfig(
                    name=name,
                    type=ctype,
                    path=connector_path,
                    options=item.get("options"),
                )
            )

        if not connectors:
            raise ConfigError("At least one connector must be configured.")

        return cls(
            path=config_path,
            base_dir=base_dir,
            host=host,
            port=port,
            admin_token=admin_token,
            manifest_path=manifest_path,
            policy_path=policy_path,
            users_path=users_path,
            audit_path=audit_path,
            connectors=tuple(connectors),
        )
