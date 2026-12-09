---
title: "Troubleshooting"
parent: "English"
nav_order: 6
---

# Troubleshooting

Fixes for the failures a first-time user is most likely to hit with the [quick start](quickstart.md). Run every command from the repository root.

## `ModuleNotFoundError: No module named 'workbenchbridge'`

The package is neither installed nor on `PYTHONPATH`. Pick one:

```bash
python -m pip install -e .
```

```bash
# macOS/Linux
export PYTHONPATH=src
```

```powershell
# Windows PowerShell
$env:PYTHONPATH = "src"
```

For stdio hosts, the `"PYTHONPATH": "src"` entry in the host config only works if the host starts the server from the repository root. Otherwise install the package with `pip install -e .`.

## Port already in use

`serve` fails with `OSError: [Errno 98] Address already in use` (Linux), `[Errno 48]` (macOS) or `[WinError 10048]` (Windows) when something else is listening on `127.0.0.1:8787`.

Find the process:

```bash
# macOS/Linux
lsof -i :8787
```

```powershell
# Windows
Get-NetTCPConnection -LocalPort 8787 | Select-Object OwningProcess
```

Stop it, or change `server.port` in `config/config.json` and use the new port in your host's URL.

## `Source database not found: ...`

The demo SQLite files under `examples/demo/data/` are missing or were deleted. Recreate them:

```bash
python -m workbenchbridge seed-demo
```

If the path in the message is not under `examples/demo/data/`, check the connector paths in `config/config.json`. They are resolved relative to the config file.

## Windows blocks `.venv\Scripts\Activate.ps1`

PowerShell's execution policy can refuse to run the activation script. Allow scripts for the current window only:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

Or skip activation and call the venv's Python directly: `.venv\Scripts\python -m workbenchbridge ...`.

## "Unauthorized" vs "Policy denied"

These are different failures. Fix them in different places.

| What you see | Code | Meaning | Fix |
| --- | --- | --- | --- |
| `Unauthorized`, reason `Unknown bearer token.` | `-32001` | The token is missing or not in the users file. Authentication failed before any policy ran. | Send `Authorization: Bearer <token>` with a valid token (for the demo: `demo-sales-token`, `demo-finance-token` or `demo-intern-token`). |
| `Policy denied`, reason such as `Metric 'net_revenue' is explicitly denied for role 'intern'.` | `-32002` | The user is known, but their role may not see this metric or entity. | This is the policy working. Use a role that is allowed, or change `policy.json` if the rule is wrong. |

Over HTTP, `/mcp` returns both as JSON-RPC errors in an HTTP `200` response, not as HTTP `401`/`403`. Check `error.code`, not the status line. HTTP `403 Forbidden` only comes from the `/admin/*` endpoints when `X-Admin-Token` is wrong.

To reproduce each from the CLI:

```bash
# -32002 Policy denied: interns cannot see net_revenue
python -m workbenchbridge --config config/config.json call \
  --tool query_metric --user demo-intern-token \
  --args '{"metric_name":"net_revenue","filters":{"period":"2026Q4"}}'
```

`call` with an unknown `--user` token stops with `AuthError: Unknown bearer token.`

## stdio produces no output

The stdio transport is a JSON-RPC loop: it reads one JSON request per line on stdin and writes one response per line on stdout. Started on its own, it waits silently for input. That is expected.

- If it exits immediately with `A user token is required. Pass --token or set WORKBENCHBRIDGE_TOKEN.`, set the token in the host config's `env` block, or pass `--token`.
- To check it by hand, send one request:

```bash
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
  | WORKBENCHBRIDGE_TOKEN=demo-finance-token \
    python -m workbenchbridge --config config/config.json stdio
```

```powershell
$env:WORKBENCHBRIDGE_TOKEN = "demo-finance-token"
'{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' |
  python -m workbenchbridge --config config/config.json stdio
```

A line starting with `{"jsonrpc": "2.0", "id": 1, "result": {"tools": [...` means the server works. Any remaining problem is in the host config: the working directory, `PYTHONPATH`, or the `python` on the host's `PATH`.

## Broken audit chain (`"valid": false`)

Check the chain:

```bash
python -m workbenchbridge --config config/config.json verify-audit
```

or, with the server running:

```bash
curl -H "X-Admin-Token: <admin_token from config>" http://127.0.0.1:8787/admin/audit/verify
```

A healthy chain returns `"valid": true` with the number of events `checked`. `"valid": false` with `"broken_at": <id>` and `"reason": "Hash chain mismatch"` means the event with that id, or the link to the one before it, no longer matches its hash. The usual local causes are editing `runtime/audit.db` by hand or copying in an old database.

- **Demo or local development:** stop the server, delete `runtime/audit.db`, and start again. A new, empty chain is created.
- **Anywhere the audit log matters:** do not delete it. Keep the file as evidence and treat the mismatch as a possible tampering incident. See the [security notes](security.md).

## Still stuck?

See [SUPPORT.md](../../SUPPORT.md). Include the exact command, the full error and your OS and Python version. Leave out real tokens and customer data.
