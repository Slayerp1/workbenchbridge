"""stdio transport for MCP hosts such as Claude Desktop, Codex and other clients.

Protocol rule: stdout carries JSON-RPC only. Logs go to stderr.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

from .config import AppConfig
from .server import BridgeService


def run_stdio(config: AppConfig, token: str | None = None) -> None:
    token = token or os.environ.get("WORKBENCHBRIDGE_TOKEN")
    if not token:
        raise SystemExit(
            "A user token is required. Pass --token or set WORKBENCHBRIDGE_TOKEN."
        )
    service = BridgeService.from_config(config)
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                request = json.loads(line)
            except json.JSONDecodeError as exc:
                response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                sys.stdout.flush()
                continue
            response = service.mcp.handle(request, token)
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                sys.stdout.flush()
    finally:
        service.close()
