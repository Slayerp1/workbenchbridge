---
title: "MCP 工具参考"
parent: "07 参考"
nav_order: 1
---

# MCP 工具参考

> 协议版本：`2025-06-18`。当前实现是 MCP 子集：`initialize`、`ping`、`tools/list`、`tools/call`；不支持 resources/prompts/sampling。

## 端点

### HTTP

```text
POST http://<host>:<port>/mcp
Authorization: Bearer <user-token>
Content-Type: application/json
```

### stdio

```bash
python -m workbenchbridge --config config/config.json stdio --token <user-token>
```

stdin 读 JSON-RPC 行；stdout 只输出 JSON-RPC；日志走 stderr。

## 初始化

请求：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {"name": "my-host", "version": "1.0"}
  }
}
```

响应：

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2025-06-18",
    "capabilities": {"tools": {"listChanged": false}},
    "serverInfo": {"name": "workbenchbridge", "version": "0.1.0"}
  }
}
```

## 工具列表

请求：

```json
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
```

响应包含 4 个工具，每个有 `name`、`description`、`inputSchema`。

## 调用

请求：

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "query_metric",
    "arguments": {
      "metric_name": "net_revenue",
      "dimensions": ["region"],
      "filters": {"period": "2026Q4"}
    }
  }
}
```

成功响应：

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [{"type": "text", "text": "...JSON..."}],
    "structuredContent": {
      "metric": "net_revenue",
      "rows": [{"region": "east", "net_revenue": 315000.0, "orders": 4}],
      "unit": "CNY",
      "sources": ["crm.customers", "erp.orders", "finance.payments"],
      "confidence": "high"
    },
    "isError": false
  }
}
```

工具错误（策略拒绝）：

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [{"type": "text", "text": "..."}],
    "structuredContent": {"error": "Policy denied", "code": -32002, "reason": "..."},
    "isError": true
  }
}
```

## 4 个工具 schema

### `search_context`

```json
{
  "name": "search_context",
  "description": "Search permission-aware enterprise knowledge and return cited snippets.",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {"type": "string", "description": "Business question or keywords."},
      "limit": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20}
    },
    "required": ["query"],
    "additionalProperties": false
  }
}
```

返回：`query`、`items[]`（title/snippet/source/updated_at/sensitivity/score）、`count`。

### `describe_metric`

```json
{
  "name": "describe_metric",
  "inputSchema": {
    "type": "object",
    "properties": {"metric_name": {"type": "string"}},
    "required": ["metric_name"],
    "additionalProperties": false
  }
}
```

返回：`metric`、`name`、`description`、`unit`、`owner`、`version`、`sensitivity`、`definition`、`dimensions`、`periods`、`sources`。

### `query_metric`

```json
{
  "name": "query_metric",
  "inputSchema": {
    "type": "object",
    "properties": {
      "metric_name": {"type": "string"},
      "dimensions": {"type": "array", "items": {"type": "string", "enum": ["region"]}, "default": ["region"]},
      "filters": {
        "type": "object",
        "properties": {
          "period": {"type": "string"},
          "region": {"type": "string"}
        },
        "additionalProperties": false
      },
      "limit": {"type": "integer", "default": 50, "minimum": 1, "maximum": 200}
    },
    "required": ["metric_name"],
    "additionalProperties": false
  }
}
```

返回：`metric`、`name`、`period`、`dimensions`、`rows`、`row_count`、`unit`、`definition`、`sources`、`confidence`。

### `get_entity_profile`

```json
{
  "name": "get_entity_profile",
  "inputSchema": {
    "type": "object",
    "properties": {
      "entity_type": {"type": "string"},
      "entity_id": {"type": "string"}
    },
    "required": ["entity_type", "entity_id"],
    "additionalProperties": false
  }
}
```

返回：`entity_type`、`entity_id`、`profile`（脱敏后）、`related[]`（name/rows）、`sources`。

## 错误码

| 码 | 含义 | 典型原因 |
| --- | --- | --- |
| `-32001` | Unauthorized | token 缺失/无效 |
| `-32002` | Policy denied | 角色/区域/密级/拒绝名单 |
| `-32003` | Not found | 实体不存在/超出区域 |
| `-32601` | Unknown tool | 工具名错误 |
| `-32602` | Invalid request | 参数缺失/类型错误/清单错误 |
| `-32603` | Internal/source failure | 连接器/查询失败 |
| `-32600` | Invalid Request | 不是 JSON-RPC 2.0 |
| `-32700` | Parse error | JSON 解析失败（HTTP 层） |

## 限制

- 只支持 `dimensions=["region"]`。
- 只支持 `filters.period` / `filters.region`。
- 不支持分页游标；用 `limit` + 行数上限。
- 不支持 resources/prompts/sampling。
- 生产应加 OAuth/OIDC、速率限制、超时、审计导出。
