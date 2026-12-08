"""HTTP server and demo-grade admin endpoints."""

from __future__ import annotations

import hmac
import json
import sys
import uuid
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from . import __version__
from .audit import AuditLog
from .config import AppConfig
from .connectors import SQLiteFederation
from .manifest import Manifest
from .mcp import MCPHandler
from .policy import Policy
from .query import QueryEngine
from .tools import ToolError, ToolRegistry


@dataclass
class BridgeService:
    config: AppConfig
    manifest: Manifest
    policy: Policy
    audit: AuditLog
    federation: SQLiteFederation
    registry: ToolRegistry
    mcp: MCPHandler

    @classmethod
    def from_config(cls, config: AppConfig) -> "BridgeService":
        manifest = Manifest.load(config.manifest_path)
        policy = Policy.load(config.policy_path, config.users_path)
        audit = AuditLog(config.audit_path)
        federation = SQLiteFederation(config.connectors)
        engine = QueryEngine(manifest, policy, federation)
        registry = ToolRegistry(engine, policy, audit)
        mcp = MCPHandler(registry, policy)
        return cls(config, manifest, policy, audit, federation, registry, mcp)

    def close(self) -> None:
        self.federation.close()
        self.audit.close()


class BridgeHTTPHandler(BaseHTTPRequestHandler):
    service: BridgeService
    server_version = "WorkbenchBridge/" + __version__

    def _body(self) -> bytes:
        length = int(self.headers.get("Content-Length", "0"))
        if length > 10 * 1024 * 1024:
            raise ValueError("Request body too large")
        return self.rfile.read(length)

    def _json_body(self) -> dict[str, Any]:
        raw = self._body()
        if not raw:
            return {}
        return json.loads(raw.decode("utf-8"))

    def _send_json(self, status: int, payload: dict[str, Any], session_id: str | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, Mcp-Session-Id, X-Admin-Token")
        self.send_header("Access-Control-Expose-Headers", "Mcp-Session-Id")
        if session_id:
            self.send_header("Mcp-Session-Id", session_id)
        self.end_headers()
        self.wfile.write(body)

    def _token(self) -> str | None:
        header = self.headers.get("Authorization", "")
        if header.lower().startswith("bearer "):
            return header[7:].strip()
        return None

    def _is_admin(self) -> bool:
        supplied = self.headers.get("X-Admin-Token", "")
        return hmac.compare_digest(str(supplied), str(self.service.config.admin_token))

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type, Mcp-Session-Id, X-Admin-Token")
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send_json(
                200,
                {
                    "status": "ok",
                    "name": "workbenchbridge",
                    "version": __version__,
                    "tools": len(self.service.registry.list_tools()),
                    "sources": list(self.service.federation.sources.keys()),
                },
            )
            return
        if parsed.path.startswith("/admin/audit/"):
            if not self._is_admin():
                self._send_json(403, {"error": "Forbidden"})
                return
            if parsed.path == "/admin/audit/verify":
                self._send_json(200, self.service.audit.verify())
                return
            if parsed.path == "/admin/audit/events":
                limit = parse_qs(parsed.query).get("limit", ["10"])[0]
                self._send_json(200, {"events": self.service.audit.recent(int(limit))})
                return
        self._send_json(
            200,
            {
                "name": "WorkbenchBridge",
                "version": __version__,
                "description": "Vendor-neutral context bridge for AI workbench deployment.",
                "endpoints": ["/mcp", "/health", "/admin/audit/verify", "/admin/policy/simulate"],
                "docs": "See README.md and docs/.",
            },
        )

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            payload = self._json_body()
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"error": f"Invalid JSON: {exc}"})
            return

        if parsed.path == "/mcp":
            session_id = self.headers.get("Mcp-Session-Id") or uuid.uuid4().hex
            response = self.service.mcp.handle(payload, self._token())
            if response is None:
                self.send_response(204)
                self.send_header("Mcp-Session-Id", session_id)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                return
            self._send_json(200, response, session_id)
            return

        if parsed.path == "/admin/policy/simulate":
            if not self._is_admin():
                self._send_json(403, {"error": "Forbidden"})
                return
            try:
                user_id = str(payload["user"])
                tool = str(payload["tool"])
                arguments = payload.get("arguments") or {}
                user = self.service.policy.user_by_id(user_id)
                decision = self.service.registry.simulate(user, tool, arguments)
                self._send_json(200, decision)
            except (KeyError, ToolError, ValueError) as exc:
                self._send_json(400, {"error": str(exc)})
            return

        self._send_json(404, {"error": "Not found"})

    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write(
            "%s - - [%s] %s\n"
            % (self.address_string(), self.log_date_time_string(), fmt % args)
        )


def run_server(config: AppConfig) -> None:
    service = BridgeService.from_config(config)
    BridgeHTTPHandler.service = service
    server = ThreadingHTTPServer((config.host, config.port), BridgeHTTPHandler)
    server.daemon_threads = True
    print(
        f"WorkbenchBridge {__version__} listening on http://{config.host}:{config.port}/mcp",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.", flush=True)
    finally:
        server.server_close()
        service.close()
