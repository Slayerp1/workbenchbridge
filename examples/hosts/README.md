# Host connection examples

WorkbenchBridge exposes MCP over HTTP (`POST /mcp`) and stdio. Different hosts use different config keys; these examples are starting points, not guarantees.

## HTTP

```json
{
  "mcpServers": {
    "workbenchbridge": {
      "url": "http://127.0.0.1:8787/mcp",
      "headers": {
        "Authorization": "Bearer demo-finance-token"
      }
    }
  }
}
```

## stdio

```json
{
  "mcpServers": {
    "workbenchbridge": {
      "command": "python",
      "args": [
        "-m",
        "workbenchbridge",
        "--config",
        "D:\\path\\to\\workbenchbridge\\config\\config.json",
        "stdio"
      ],
      "env": {
        "WORKBENCHBRIDGE_TOKEN": "demo-finance-token",
        "PYTHONPATH": "D:\\path\\to\\workbenchbridge\\src"
      }
    }
  }
}
```

## Notes

- Use an absolute `--config` path; host working directories vary.
- Use a user token, never the admin token.
- Each employee should have their own token in production.
- If a host only supports a proprietary connector, it cannot connect directly; it needs a host-side adapter or a different host.
- Do not commit real tokens. The `demo-*` tokens are fixtures.

See [docs/04-deployment/connect-a-host.md](../../docs/04-deployment/connect-a-host.md) for host-specific notes.
