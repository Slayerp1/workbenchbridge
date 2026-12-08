---
title: "Architecture"
parent: "English"
nav_order: 2
---

# Architecture

WorkbenchBridge is a **context contract layer + lightweight runtime** between AI workbenches and enterprise source systems.

```text
Employee
  -> AI workbench (host)
  -> MCP endpoint (WorkbenchBridge)
  -> semantic manifest + policy + audit
  -> connectors
  -> CRM / ERP / finance / documents / ...
```

The bridge does not copy business data into a new database. It translates intent, applies permissions, federates queries, assembles a cited context package, and records the access.

## Components

| Component | Responsibility |
| --- | --- |
| MCP server | JSON-RPC over `POST /mcp`; stdio for desktop hosts |
| Semantic manifest | Metric/entity definitions, formulas, owners, periods, dimensions, source mappings |
| Policy engine | Role/region/clearance, field masking, row limits, explicit deny lists — enforced server-side |
| Audit | Append-only SQLite hash chain; `verify-audit` detects tampering |
| Connectors | Source adapters; the MVP uses SQLite federation via `ATTACH DATABASE` |

## Four intent tools

| Tool | Purpose |
| --- | --- |
| `search_context` | Find governed docs/metrics/entities relevant to a question |
| `describe_metric` | Explain definition, formula, owner, period, sources and confidence |
| `query_metric` | Query a governed metric with policy filters and masking |
| `get_entity_profile` | Return a governed entity profile with related context |

## Request path

1. The host sends an MCP request with the end-user identity (Bearer token in the MVP).
2. The bridge resolves the user to role, region, clearance and policy.
3. The semantic manifest resolves the requested metric/entity to a definition and source mapping.
4. The policy engine applies region scope, masking, row limits and deny lists.
5. The connector executes a read-only query or federation.
6. The bridge assembles a response with definition, sources, period, confidence and caveats.
7. An audit event records who requested what, which policy applied, and what was returned.

## Design constraints

- No model-written SQL: the model selects a governed intent; the bridge builds the query.
- Server-side enforcement: the host is not trusted to enforce enterprise policy.
- Vendor neutrality: no host-specific branch in the core protocol path.
- Zero third-party runtime dependencies in the MVP; Python standard library only.
- Private deployment is a spectrum: the bridge minimizes what leaves the enterprise, but a SaaS host still receives the context package it requested.

For the full Chinese deep dive, see [architecture overview](../02-architecture/architecture-overview.md) and [data flow and MCP topology](../02-architecture/data-flow-and-mcp-topology.md).
