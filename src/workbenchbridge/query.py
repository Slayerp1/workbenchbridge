"""Governed query execution.

The query engine never lets the model write raw SQL. It accepts business-level
intent (metric, entity, filters) and renders the SQL that the enterprise's
semantic manifest defines.
"""

from __future__ import annotations

from typing import Any

from .connectors import SQLiteFederation
from .manifest import Manifest, ManifestError
from .policy import Decision, Policy, User


class QueryError(RuntimeError):
    """Base class for governed query failures."""


class BadRequest(QueryError):
    """The caller supplied an unsupported or incomplete request."""


class PolicyDenied(QueryError):
    """The policy engine denied the request."""


class NotFound(QueryError):
    """The requested entity does not exist or is outside the allowed scope."""


class QueryEngine:
    def __init__(self, manifest: Manifest, policy: Policy, federation: SQLiteFederation):
        self.manifest = manifest
        self.policy = policy
        self.federation = federation

    def _require_metric_access(self, user: User, metric_name: str) -> tuple[dict[str, Any], Decision]:
        metric = self.manifest.metric(metric_name)
        decision = self.policy.can_access_metric(user, metric_name, metric)
        if not decision.allowed:
            raise PolicyDenied(decision.reason)
        return metric, decision

    def search_context(self, user: User, query: str, limit: int = 5) -> dict[str, Any]:
        query = (query or "").strip()
        if not query:
            raise BadRequest("query must be a non-empty string.")
        safe_limit = max(1, min(int(limit), 20))
        regions = tuple(user.regions or self.policy._role_regions(user.role))
        params: dict[str, Any] = {"q": f"%{query}%", "limit": safe_limit}
        sql = (
            "SELECT doc_id, title, body, region, sensitivity, updated_at "
            "FROM knowledge.documents "
            "WHERE (title LIKE :q OR body LIKE :q)"
        )
        if regions != ("*",):
            placeholders = []
            for index, region in enumerate(regions):
                key = f"r{index}"
                params[key] = region
                placeholders.append(f":{key}")
            sql += f" AND (region IS NULL OR region IN ({', '.join(placeholders)}))"
        sql += " ORDER BY updated_at DESC LIMIT :limit"

        rows = self.federation.query(sql, params)
        items: list[dict[str, Any]] = []
        for row in rows:
            doc_decision = self.policy.can_access_document(user, str(row["sensitivity"]))
            if not doc_decision.allowed:
                continue
            body = str(row["body"])
            items.append(
                {
                    "title": row["title"],
                    "snippet": body[:180] + ("..." if len(body) > 180 else ""),
                    "source": f"knowledge.documents#{row['doc_id']}",
                    "updated_at": row["updated_at"],
                    "sensitivity": row["sensitivity"],
                    "score": 1.0,
                }
            )
        return {"query": query, "items": items, "count": len(items)}

    def describe_metric(self, user: User, metric_name: str) -> dict[str, Any]:
        _, decision = self._require_metric_access(user, metric_name)
        summary = self.manifest.metric_summary(metric_name)
        summary["policy"] = {
            "policy_id": decision.policy_id,
            "regions": list(decision.regions),
        }
        return summary

    def query_metric(self, user: User, metric_name: str, args: dict[str, Any]) -> dict[str, Any]:
        metric, decision = self._require_metric_access(user, metric_name)
        filters = args.get("filters") or {}
        if not isinstance(filters, dict):
            raise BadRequest("filters must be an object.")

        period = str(filters.get("period") or metric.get("default_period"))
        period_def = metric.get("periods", {}).get(period)
        if not period_def:
            raise BadRequest(
                f"Unknown period '{period}'. Available: {', '.join(metric.get('periods', {}))}"
            )

        dimensions = args.get("dimensions") or ["region"]
        if dimensions != ["region"]:
            raise BadRequest("MVP supports exactly one dimension: ['region'].")

        requested_region = filters.get("region")
        if requested_region is not None:
            try:
                self.policy.assert_region_allowed(user, str(requested_region))
            except PermissionError as exc:
                raise PolicyDenied(str(exc)) from exc
            effective_regions = (str(requested_region),)
        else:
            effective_regions = tuple(decision.regions)

        params: dict[str, Any] = {
            "start": period_def["start"],
            "end": period_def["end"],
        }
        region_clause = ""
        if effective_regions != ("*",):
            placeholders = []
            for index, region in enumerate(effective_regions):
                key = f"r{index}"
                params[key] = region
                placeholders.append(f":{key}")
            region_clause = (
                f"AND {metric['region_column']} IN ({', '.join(placeholders)})"
            )

        sql = metric["sql"].replace("/*REGION_FILTER*/", region_clause).strip()
        if sql.endswith(";"):
            sql = sql[:-1]
        limit = max(1, min(int(args.get("limit") or decision.max_rows), decision.max_rows, 200))
        params["limit"] = limit
        if " LIMIT " not in sql.upper():
            sql += " LIMIT :limit"

        rows = self.federation.query(sql, params)
        rows = self.policy.filter_rows(rows, user, str(metric["region_column"]).split(".")[-1])
        return {
            "metric": metric_name,
            "name": metric.get("name", metric_name),
            "period": period,
            "dimensions": ["region"],
            "rows": rows,
            "row_count": len(rows),
            "unit": metric.get("unit", ""),
            "definition": metric.get("definition", {}),
            "sources": metric.get("sources", []),
            "confidence": "high" if rows else "none",
        }

    def get_entity_profile(self, user: User, entity_type: str, entity_id: str) -> dict[str, Any]:
        entity = self.manifest.entity(entity_type)
        decision = self.policy.can_access_entity(user, entity_type, entity)
        if not decision.allowed:
            raise PolicyDenied(decision.reason)

        fields = ", ".join(entity["fields"])
        params: dict[str, Any] = {"id": entity_id}
        sql = (
            f"SELECT {fields} FROM {entity['connector']}.{entity['table']} "
            f"WHERE {entity['id_column']} = :id"
        )
        regions = tuple(user.regions or self.policy._role_regions(user.role))
        if regions != ("*",):
            placeholders = []
            for index, region in enumerate(regions):
                key = f"r{index}"
                params[key] = region
                placeholders.append(f":{key}")
            sql += f" AND {entity['region_column']} IN ({', '.join(placeholders)})"

        rows = self.federation.query(sql, params)
        if not rows:
            raise NotFound(f"{entity_type} '{entity_id}' was not found or is outside your scope.")
        profile = self.policy.mask_row(rows[0], decision.mask_fields)

        related: list[dict[str, Any]] = []
        for rel in entity.get("related", []):
            rel_fields = ", ".join(rel["columns"])
            rel_sql = (
                f"SELECT {rel_fields} FROM {rel['connector']}.{rel['table']} "
                f"WHERE {rel['foreign_key']} = :id"
            )
            if rel.get("order_by"):
                rel_sql += f" ORDER BY {rel['order_by']}"
            rel_limit = max(1, min(int(rel.get("limit", 5)), 20))
            rel_sql += f" LIMIT {rel_limit}"
            rel_rows = self.federation.query(rel_sql, {"id": entity_id})
            related.append({"name": rel["name"], "rows": rel_rows})

        sources = [f"{entity['connector']}.{entity['table']}"]
        sources.extend(
            f"{rel['connector']}.{rel['table']}" for rel in entity.get("related", [])
        )
        return {
            "entity_type": entity_type,
            "entity_id": entity_id,
            "profile": profile,
            "related": related,
            "sources": sources,
        }
