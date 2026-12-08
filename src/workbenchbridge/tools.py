"""MCP tool definitions and dispatch.

The model sees business intents, not tables. Each call is policy-checked,
executed by the query engine, and written to the audit chain.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Callable

from .audit import AuditLog
from .connectors import ConnectorError
from .manifest import ManifestError
from .policy import AuthError, Policy, PolicyError, User
from .query import BadRequest, NotFound, PolicyDenied, QueryEngine, QueryError


class ToolError(RuntimeError):
    """A JSON-RPC-style tool failure with a stable code."""

    def __init__(self, code: int, message: str, data: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data or {}


def _hash_result(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
    ).hexdigest()


TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_context",
        "description": (
            "Search permission-aware enterprise knowledge (documents, policies, "
            "playbooks) and return cited snippets. Use this before answering a "
            "question that depends on internal definitions or procedures."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Business question or keywords."},
                "limit": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "describe_metric",
        "description": (
            "Explain a governed metric: definition, formula, owner, version, "
            "source systems, dimensions and available periods. Use this when the "
            "user asks 'what does this number mean?' or when two teams may use "
            "different definitions."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "metric_name": {"type": "string", "description": "Manifest metric key."}
            },
            "required": ["metric_name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "query_metric",
        "description": (
            "Query a governed metric with permission-aware filtering. The bridge "
            "renders the SQL from the semantic manifest; the model never writes SQL."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "metric_name": {"type": "string", "description": "Manifest metric key."},
                "dimensions": {
                    "type": "array",
                    "items": {"type": "string", "enum": ["region"]},
                    "default": ["region"],
                },
                "filters": {
                    "type": "object",
                    "properties": {
                        "period": {"type": "string", "description": "e.g. 2026Q4"},
                        "region": {"type": "string", "description": "e.g. east"},
                    },
                    "additionalProperties": False,
                },
                "limit": {"type": "integer", "default": 50, "minimum": 1, "maximum": 200},
            },
            "required": ["metric_name"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_entity_profile",
        "description": (
            "Get a permission-masked profile for a business entity such as a "
            "customer, plus related records from other source systems."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "entity_type": {"type": "string", "description": "Manifest entity key."},
                "entity_id": {"type": "string", "description": "Business identifier."},
            },
            "required": ["entity_type", "entity_id"],
            "additionalProperties": False,
        },
    },
]


class ToolRegistry:
    def __init__(self, engine: QueryEngine, policy: Policy, audit: AuditLog):
        self.engine = engine
        self.policy = policy
        self.audit = audit
        self._handlers: dict[str, Callable[[User, dict[str, Any]], dict[str, Any]]] = {
            "search_context": self._search_context,
            "describe_metric": self._describe_metric,
            "query_metric": self._query_metric,
            "get_entity_profile": self._get_entity_profile,
        }

    def list_tools(self) -> list[dict[str, Any]]:
        return TOOLS

    def _record(
        self,
        user: User,
        tool: str,
        args: dict[str, Any],
        decision: str,
        reason: str,
        sources: list[str] | None = None,
        result: Any = None,
        result_count: int = 0,
    ) -> None:
        self.audit.append(
            {
                "user_id": user.id,
                "role": user.role,
                "tool": tool,
                "arguments": args,
                "decision": decision,
                "reason": reason,
                "sources": sources or [],
                "result_count": result_count,
                "result_hash": _hash_result(result) if result is not None else None,
            }
        )

    def call(self, name: str, args: dict[str, Any], user: User) -> dict[str, Any]:
        if name not in self._handlers:
            raise ToolError(-32601, f"Unknown tool: {name}")
        if not isinstance(args, dict):
            raise ToolError(-32602, "arguments must be an object")

        try:
            result = self._handlers[name](user, args)
        except PolicyDenied as exc:
            self._record(user, name, args, "deny", str(exc))
            raise ToolError(-32002, "Policy denied", {"reason": str(exc)}) from exc
        except NotFound as exc:
            self._record(user, name, args, "deny", str(exc))
            raise ToolError(-32003, "Not found", {"reason": str(exc)}) from exc
        except (BadRequest, ManifestError) as exc:
            self._record(user, name, args, "error", str(exc))
            raise ToolError(-32602, "Invalid request", {"reason": str(exc)}) from exc
        except ConnectorError as exc:
            self._record(user, name, args, "error", str(exc))
            raise ToolError(-32603, "Source query failed", {"reason": str(exc)}) from exc
        except (AuthError, PolicyError) as exc:
            self._record(user, name, args, "error", str(exc))
            raise ToolError(-32603, "Policy error", {"reason": str(exc)}) from exc
        except QueryError as exc:
            self._record(user, name, args, "error", str(exc))
            raise ToolError(-32603, "Query failed", {"reason": str(exc)}) from exc

        sources = result.get("sources", []) if isinstance(result, dict) else []
        count = result.get("count", result.get("row_count", 1)) if isinstance(result, dict) else 0
        self._record(user, name, args, "allow", "allowed", sources, result, int(count or 0))
        return result

    def _search_context(self, user: User, args: dict[str, Any]) -> dict[str, Any]:
        return self.engine.search_context(
            user,
            query=str(args.get("query", "")),
            limit=int(args.get("limit", 5)),
        )

    def _describe_metric(self, user: User, args: dict[str, Any]) -> dict[str, Any]:
        return self.engine.describe_metric(user, str(args.get("metric_name", "")))

    def _query_metric(self, user: User, args: dict[str, Any]) -> dict[str, Any]:
        return self.engine.query_metric(
            user,
            str(args.get("metric_name", "")),
            {
                "dimensions": args.get("dimensions"),
                "filters": args.get("filters", {}),
                "limit": args.get("limit", 50),
            },
        )

    def _get_entity_profile(self, user: User, args: dict[str, Any]) -> dict[str, Any]:
        return self.engine.get_entity_profile(
            user,
            str(args.get("entity_type", "")),
            str(args.get("entity_id", "")),
        )

    def simulate(self, user: User, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        """Return a policy decision without querying any source."""
        if tool in ("describe_metric", "query_metric"):
            metric_name = str(args.get("metric_name", ""))
            metric = self.engine.manifest.metric(metric_name)
            decision = self.policy.can_access_metric(user, metric_name, metric)
        elif tool == "get_entity_profile":
            entity_type = str(args.get("entity_type", ""))
            entity = self.engine.manifest.entity(entity_type)
            decision = self.policy.can_access_entity(user, entity_type, entity)
        elif tool == "search_context":
            decision = self.policy.can_access_document(user, "internal")
        else:
            raise ToolError(-32601, f"Unknown tool: {tool}")
        return {
            "allowed": decision.allowed,
            "reason": decision.reason,
            "policy_id": decision.policy_id,
            "regions": list(decision.regions),
            "mask_fields": list(decision.mask_fields),
            "max_rows": decision.max_rows,
        }
