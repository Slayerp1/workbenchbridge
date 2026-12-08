---
title: "配置文件参考"
parent: "07 参考"
nav_order: 2
---

# 配置文件参考

> MVP 用 JSON（零依赖）。生产可加 YAML/环境变量/密钥管理，但公共模型不变。

## 文件

```text
config/
├── config.json    # 服务/连接器/路径
├── manifest.json  # 语义契约
├── policy.json    # 角色策略
└── users.json     # 演示用户（生产应来自 IdP）
```

## `config.json`

```json
{
  "server": {"host": "127.0.0.1", "port": 8787},
  "admin_token": "demo-admin-token",
  "manifest": "manifest.json",
  "policy": "policy.json",
  "users": "users.json",
  "audit_db": "../runtime/audit.db",
  "connectors": [
    {"name": "crm", "type": "sqlite", "path": "../examples/demo/data/crm.db"},
    {"name": "erp", "type": "sqlite", "path": "../examples/demo/data/erp.db"},
    {"name": "finance", "type": "sqlite", "path": "../examples/demo/data/finance.db"},
    {"name": "knowledge", "type": "sqlite", "path": "../examples/demo/data/knowledge.db"}
  ]
}
```

| 字段 | 必填 | 默认 | 说明 |
| --- | --- | --- | --- |
| `server.host` | 否 | `127.0.0.1` | 监听地址；生产前面加网关 |
| `server.port` | 否 | `8787` | 端口 |
| `admin_token` | 否 | `change-me-admin` | 管理端点 token；生产必须改/走 SSO |
| `manifest` | 是 | — | 语义清单路径 |
| `policy` | 是 | — | 策略路径 |
| `users` | 是 | — | 用户路径 |
| `audit_db` | 否 | `audit.db` | 审计 SQLite 路径 |
| `connectors` | 是 | — | 至少一个连接器 |
| `connectors[].name` | 是 | — | 逻辑名，manifest 引用 |
| `connectors[].type` | 否 | `sqlite` | MVP 只实现 `sqlite` |
| `connectors[].path` | 是 | — | SQLite 文件路径 |
| `connectors[].options` | 否 | — | 预留 |

**路径解析**：相对路径相对 `config.json` 所在目录。

**安全**：不要提交真实 `config.json` 里的凭据；生产用环境变量/KMS/Vault。

## `manifest.json`

完整规范见[语义契约](../02-architecture/semantic-contract.md)。最小结构：

```json
{
  "version": "0.1",
  "owner": "Enterprise Data Governance",
  "metrics": {
    "<metric_key>": {
      "name": "...",
      "description": "...",
      "unit": "CNY",
      "owner": "...",
      "version": "1.0",
      "sensitivity": "internal|confidential|...",
      "sql": "SELECT ... /*REGION_FILTER*/ ...",
      "region_column": "c.region",
      "dimensions": {"region": "c.region"},
      "periods": {"2026Q4": {"start": "2026-10-01", "end": "2027-01-01"}},
      "default_period": "2026Q4",
      "sources": ["crm.customers", "erp.orders"],
      "definition": {
        "formula": "...",
        "time_basis": "...",
        "excludes": ["..."],
        "region_basis": "...",
        "currency": "CNY"
      }
    }
  },
  "entities": {
    "<entity_key>": {
      "name": "...",
      "connector": "crm",
      "table": "customers",
      "id_column": "customer_id",
      "region_column": "region",
      "sensitivity": "internal",
      "mask_fields": ["email", "phone"],
      "fields": ["customer_id", "name", "region"],
      "related": []
    }
  }
}
```

校验规则（MVP）：

- `metrics` 非空。
- 每个指标有 `name/sql/region_column/sources/periods`。
- SQL 必须含 `/*REGION_FILTER*/`。
- `dimensions` 目前只允许 `region`（查询层限制）。

## `policy.json`

```json
{
  "roles": {
    "sales": {
      "regions": ["east"],
      "clearance": "internal",
      "mask_fields": ["email", "phone"],
      "max_rows": 50,
      "deny_metrics": [],
      "deny_entities": []
    }
  }
}
```

| 字段 | 说明 |
| --- | --- |
| `regions` | `["*"]` 或具体区域；用户可覆盖 |
| `clearance` | `public/internal/confidential/restricted` |
| `mask_fields` | 返回前脱敏的字段 |
| `max_rows` | 硬行数上限 |
| `deny_metrics` | 显式拒绝的指标 |
| `deny_entities` | 显式拒绝的实体 |

## `users.json`

```json
{
  "users": [
    {
      "id": "u-sales",
      "name": "Sales Demo",
      "role": "sales",
      "token": "demo-sales-token",
      "regions": ["east"]
    }
  ]
}
```

- `role` 必须存在于 `policy.roles`。
- `regions` 可选；覆盖角色区域。
- `token` 仅用于 MVP；生产用 IdP/token exchange。

## 环境变量

MVP 支持：

- `WORKBENCHBRIDGE_TOKEN`：stdio 模式下用户 token（`--token` 优先）。

生产建议：

- `WORKBENCHBRIDGE_ADMIN_TOKEN`
- `WORKBENCHBRIDGE_DB_DSN`
- `WORKBENCHBRIDGE_KMS_KEY_ID`
- `WORKBENCHBRIDGE_OIDC_ISSUER`
- `WORKBENCHBRIDGE_LOG_LEVEL`

## 常见错误

| 错误 | 原因 | 处理 |
| --- | --- | --- |
| `Configuration file not found` | 路径错 | 用绝对路径 |
| `Missing required configuration key` | 缺 manifest/policy/users | 补 key |
| `At least one connector must be configured` | 没连接器 | 加 `connectors` |
| `Source database not found` | 演示库没生成 | 跑 `seed-demo` |
| `Manifest SQL must contain /*REGION_FILTER*/` | SQL 缺标记 | 加标记 |
| `Role not found` | users 引用不存在角色 | 补 policy |
