---
title: "Quick start"
parent: "English"
nav_order: 1
---

# Quick start

Requirements: Python 3.11+.

## Run the demo

```bash
# from the repository root
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
python -m workbenchbridge seed-demo
python -m workbenchbridge --config config/config.json serve
```

The server starts at `http://127.0.0.1:8787`. Health check:

```bash
curl http://127.0.0.1:8787/health
```

Call a tool from the command line:

```bash
python -m workbenchbridge --config config/config.json call \
  --tool query_metric \
  --user demo-finance-token \
  --args '{"metric_name":"net_revenue","filters":{"period":"2026Q4"}}'
```

Expected result: `east=315000`, `south=128000`, `north=190000`, unit `CNY`, with definition, sources and confidence.

## Demo identities

| Token | Role | What it can see |
| --- | --- | --- |
| `demo-sales-token` | Sales | East region only; PII masked; internal docs only |
| `demo-finance-token` | Finance | All regions; unmasked; confidential docs |
| `demo-intern-token` | Intern | East region only; no `net_revenue`; no customer profiles |

These tokens are fixtures. Never use them in production.

## Connect an MCP host

Any host that supports MCP over HTTP can connect to:

```text
URL:   http://127.0.0.1:8787/mcp
Auth:  Authorization: Bearer <user-token>
Name:  workbenchbridge
```

For a desktop host that launches MCP servers over stdio:

```json
{
  "mcpServers": {
    "workbenchbridge": {
      "command": "python",
      "args": ["-m", "workbenchbridge", "--config", "config/config.json", "stdio"],
      "env": {
        "WORKBENCHBRIDGE_TOKEN": "demo-finance-token",
        "PYTHONPATH": "src"
      }
    }
  }
}
```

A workbench connection is not a trust boundary: the bridge still authenticates the user and enforces policy on every call.

## Something went wrong?

See [Troubleshooting](troubleshooting.md) for missing modules, busy ports, missing demo databases, Windows execution policy, `Unauthorized` vs `Policy denied`, a silent stdio server, and a broken audit chain.

## Before real data

Read the [production checklist](../04-deployment/production-checklist.md). The SQLite connector is a demo; production needs read-only credentials, pooling, timeouts, rate limits and query pushdown.
