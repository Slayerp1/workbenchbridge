---
title: "MVP 设计说明"
parent: "02 架构"
nav_order: 5
---

# MVP 设计说明

> 版本：0.1.0。目标不是“功能全”，而是“用最小代码证明机制”：语义契约、权限、审计、跨源 Join、MCP 接入。

## 技术选型

| 选择 | 原因 | 代价 |
| --- | --- | --- |
| Python 3.11+ | 普及、标准库够用、易读 | 性能不如 Go/Rust；生产需优化 |
| 零第三方运行时依赖 | 5 分钟跑起来；企业安全审查简单 | 没有 FastAPI/Pydantic 的便利 |
| SQLite | 演示跨源 Join；零配置 | 不是生产数据库；并发/性能有限 |
| SQLite `ATTACH DATABASE` | 一个连接跨多个库查询 | 只适合演示；生产需各源连接器 |
| HTTP + stdio | 覆盖 SaaS/桌面 Host | 没有 OAuth/OIDC；MVP 用 Bearer |
| 哈希链审计 | 简单、可验证、可演示 | 不是 WORM；不防管理员重写 |

## 模块

```text
src/workbenchbridge/
├── config.py        # 加载 config.json，解析路径/连接器
├── manifest.py      # 加载/校验 manifest.json
├── policy.py        # 认证、授权、区域、密级、脱敏、行数
├── audit.py         # SQLite 哈希链
├── connectors/
│   └── sqlite.py    # ATTACH DATABASE 多库
├── query.py         # 指标查询/实体画像
├── tools.py         # 4 工具 schema + 实现
├── mcp.py           # JSON-RPC/MCP 方法
├── server.py        # HTTP /mcp + /health + /admin
├── stdio.py         # stdio 传输
├── demo.py          # 4 个演示库 + 4 篇文档
└── cli.py           # serve/stdio/seed-demo/verify-audit/call/version
```

## HTTP 端点

| 方法 | 路径 | 用途 | 认证 |
| --- | --- | --- | --- |
| POST | `/mcp` | MCP JSON-RPC | `Authorization: Bearer <user-token>` |
| GET | `/health` | 健康检查 | 无 |
| GET | `/admin/audit/verify` | 校验审计链 | `X-Admin-Token` |
| GET | `/admin/audit/events?limit=` | 查看审计事件 | `X-Admin-Token` |
| POST | `/admin/policy/simulate` | 策略演练 | `X-Admin-Token` |

管理端点不是生产级：没有 RBAC、没有审计、没有速率限制。生产必须加。

## MCP 方法

支持：

- `initialize`
- `notifications/initialized`
- `ping`
- `tools/list`
- `tools/call`

协议版本：`2025-06-18`。返回 `content` + `structuredContent` + `isError`。

不支持（MVP）：

- `resources/*`
- `prompts/*`
- `sampling`
- `elicitation`
- 通知/订阅
- OAuth 授权流程

## 4 个工具

### `search_context`

输入：`query`、`limit`。
行为：在知识库文档里做关键词检索；按文档密级/区域过滤；返回标题、片段、来源、更新时间、密级、分数。

### `describe_metric`

输入：`metric_name`。
行为：返回指标名称、描述、单位、负责人、版本、密级、公式、时间口径、排除项、区域口径、币种、维度、期间、来源。

### `query_metric`

输入：`metric_name`、`dimensions`（MVP 只支持 `region`）、`filters.period`、`filters.region`、`limit`。
行为：策略检查 → 取清单 SQL → 注入区域过滤 → 加 LIMIT → 执行 → 返回行、定义、来源、置信度。

### `get_entity_profile`

输入：`entity_type`、`entity_id`。
行为：策略检查 → 按区域取主实体 → 脱敏 → 查关联记录（最近订单）→ 返回画像 + 关联 + 来源。

## 演示数据

`python -m workbenchbridge seed-demo` 创建：

- `crm.db`：5 个客户（华东 2、华南 2、华北 1）
- `erp.db`：8 个订单（7 个 confirmed，1 个 cancelled）
- `finance.db`：7 条收款（含 3 笔退款）
- `knowledge.db`：4 篇文档（1 篇 confidential，3 篇 internal）

预期净收入：

- 华东：315,000
- 华南：128,000
- 华北：190,000
- 合计：633,000 CNY

## 测试

16 项单元测试：

- 策略：未知 token、销售区域、实习生拒绝、财务全区域、脱敏。
- 查询：跨源指标、销售仅华东、实习生拒绝、实体脱敏+关联、区域外 not found、机密文档过滤、审计链有效。
- 审计：哈希链有效、篡改检测。
- MCP：initialize、tools/list、tools/call、拒绝、未知 token。

运行：

```bash
python -m unittest discover -s tests -v
```

## 配置

`config/config.json`：

- `server.host/port`
- `admin_token`
- `manifest/policy/users` 路径
- `audit_db`
- `connectors[]`：name/type/path

路径相对 config 文件目录解析。

## 扩展点

### 新增工具

1. 在 `tools.py` 注册 schema + handler。
2. 在 `mcp.py` 的 `tools/list` 自动带出。
3. 加策略检查/审计。
4. 加测试/文档。

### 新增连接器

1. 在 `connectors/` 加类，实现 `execute`/`fetch`。
2. 在 `config.json` 注册。
3. 在 `query.py` 使用。
4. 加只读凭据/超时/限流/错误映射。
5. 加测试。

### 换数据库

MVP 的 `SQLiteFederation` 只用于演示。生产建议：

- 每个源系统一个连接器，做查询下推。
- 跨源 Join 由桥的查询层做（内存 Join 或源端预聚合），不是 ATTACH 到 SQLite。
- 大数据量用流式/分页/聚合阈值。

## 明确限制

- 没有 OIDC/SAML/SCIM。
- 没有 token exchange 到源系统 ACL。
- 没有 WORM/SIEM/证据包。
- 没有 HA/集群/管理台/策略 UI。
- 没有连接器市场/认证。
- 没有速率限制/熔断/连接池。
- SQLite 只适合演示。
- 4 工具是刻意收窄的。

生产前必读[生产检查表](../04-deployment/production-checklist.md)。
