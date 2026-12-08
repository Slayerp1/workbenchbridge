---
title: "错误码"
parent: "07 参考"
nav_order: 3
---

# 错误码

## JSON-RPC / MCP

| 码 | 名称 | 何时出现 | 客户端应该做什么 |
| --- | --- | --- | --- |
| `-32700` | Parse error | HTTP 层 JSON 解析失败 | 修 JSON |
| `-32600` | Invalid Request | 不是 JSON-RPC 2.0 | 检查 `jsonrpc`/`method` |
| `-32601` | Method not found / Unknown tool | 方法/工具名错 | 查 `tools/list` |
| `-32602` | Invalid params / Invalid request | 参数缺失/类型错/清单错 | 修参数/清单 |
| `-32603` | Internal error / Source query failed | 连接器/查询失败 | 看服务端日志/源系统 |
| `-32001` | Unauthorized | token 缺失/无效 | 换 token/重新登录 |
| `-32002` | Policy denied | 角色/区域/密级/拒绝名单 | 不要重试；联系管理员 |
| `-32003` | Not found | 实体不存在/超出区域 | 检查 ID/区域 |

## 工具错误结构

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [{"type": "text", "text": "..."}],
    "structuredContent": {
      "error": "Policy denied",
      "code": -32002,
      "reason": "Metric 'net_revenue' is explicitly denied for role 'intern'."
    },
    "isError": true
  }
}
```

## 常见业务错误

| 场景 | 码 | 文案 |
| --- | --- | --- |
| 实习生查净收入 | `-32002` | `Metric 'net_revenue' is explicitly denied for role 'intern'.` |
| 销售查华北客户 | `-32003` | `customer 'C003' was not found or is outside your scope.` |
| 指标不存在 | `-32602` | `Unknown metric: ...` |
| 期间不存在 | `-32602` | `Period '...' is not configured for metric ...` |
| SQL 缺区域标记 | `-32602` | `Manifest SQL must contain /*REGION_FILTER*/` |
| 源库不存在 | `-32603` | `Source database not found: ...` |
| 连接器失败 | `-32603` | `Source query failed` |

## 排查顺序

1. `GET /health` 是否 ok。
2. `initialize`/`tools/list` 是否成功。
3. token 是否对应用户。
4. 用户角色/区域/密级是否允许。
5. manifest 是否有该指标/期间。
6. 演示库是否生成。
7. 看 `runtime/audit.db` 的拒绝/错误事件。
8. 看服务端 stderr 日志。

## 不要做

- 不要把 `-32002` 当网络错误重试；策略拒绝重试无用。
- 不要把错误信息原样返回给终端用户（可能含内部字段/角色名）。
- 不要在错误里带 token/客户数据。
