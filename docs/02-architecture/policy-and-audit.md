---
title: "权限与审计模型"
parent: "02 架构"
nav_order: 4
---

# 权限与审计模型

> 这一篇要回答一个关键问题：AI 工作台自带权限和审计，为什么还需要桥？
>
> 答案：工作台权限是“前门”，桥权限是“后门”；工作台审计是“产品日志”，桥审计是“企业数据访问账本”。两者互补，不是替代。

## 前门与后门

| 维度 | 工作台权限（前门） | 桥权限（后门） |
| --- | --- | --- |
| 管什么 | 能不能登录、能不能用这个 Agent/知识库/空间 | 能从源系统拿走哪些行、字段、指标 |
| 谁定 | 工作台管理员/厂商默认 | 企业安全/数据治理/业务负责人 |
| 在哪执行 | 工作台 SaaS/私有部署 | 桥（企业私有化） |
| 换 Host 后 | 新 Host 重新配 | 策略留在桥，继续生效 |
| 典型问题 | “这个员工能不能用 AI？” | “这个员工能不能看华东客户的手机号？” |

一个员工可以“有工作台权限”，但“没有权限看某个区域/字段”。反过来，一个员工可能“没有某个 Host 权限”，但“有源系统权限”。桥管的是后者。

## 策略模型（MVP）

### 角色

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
    },
    "finance": {
      "regions": ["*"],
      "clearance": "confidential",
      "mask_fields": [],
      "max_rows": 200,
      "deny_metrics": [],
      "deny_entities": []
    },
    "intern": {
      "regions": ["east"],
      "clearance": "public",
      "mask_fields": ["email", "phone"],
      "max_rows": 20,
      "deny_metrics": ["net_revenue"],
      "deny_entities": ["customer"]
    }
  }
}
```

### 用户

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

- `role` 决定基础策略。
- `regions` 可以覆盖角色区域；不填则用角色。
- `token` 在 MVP 是静态演示 token；生产必须换成 OIDC/SAML + token exchange。

### 密级

`public < internal < confidential < restricted`

- 文档、指标、实体都有密级。
- 用户有 `clearance`；低于对象密级则拒绝。
- 拒绝发生在查询前，不是返回后过滤。

### 区域

- `regions: ["east"]` 表示只能看华东。
- `regions: ["*"]` 表示全部。
- 桥把区域过滤注入 SQL 的 `/*REGION_FILTER*/` 位置。
- 返回后再按 `region_column` 过滤一次，防止 SQL 写错/注入遗漏。

### 字段脱敏

- 角色/用户级 `mask_fields`。
- 实体级 `mask_fields`。
- 返回前把字段替换为 `***`。
- 生产应支持格式保留脱敏（如 `138****1234`）、哈希、令牌化。

### 行数上限

- `max_rows` 是硬上限。
- 工具参数 `limit` 不能超过角色上限。
- SQL 自动加 `LIMIT`。
- 生产还应做聚合阈值（小于 N 行不返回，防推断）。

### 拒绝名单

- `deny_metrics`：显式禁止某指标。
- `deny_entities`：显式禁止某实体。
- 拒绝优先于允许；默认拒绝。

## 决策顺序

```text
token -> 用户 -> 角色
  -> 指标/实体是否存在？
  -> 是否在 deny 名单？
  -> 用户密级 >= 对象密级？
  -> 区域是否允许？
  -> 计算有效行数上限
  -> 执行查询
  -> 返回前脱敏/区域复核/限行
  -> 写审计（允许/拒绝/失败）
```

任何一步失败都写审计；错误信息不泄露具体敏感值。

## 审计事件

每次工具调用写一条事件：

```json
{
  "user_id": "u-sales",
  "role": "sales",
  "tool": "query_metric",
  "decision": "allow",
  "reason": "role=sales; metric=net_revenue; regions=east; max_rows=50",
  "args": {"metric_name": "net_revenue", "filters": {"period": "2026Q4"}},
  "result_summary": {"row_count": 1, "sources": ["crm.customers", "erp.orders", "finance.payments"]},
  "request_id": "...",
  "ts": "2026-12-08T...",
  "prev_hash": "...",
  "hash": "..."
}
```

- `args` 可能含敏感信息；生产应做字段级脱敏/白名单，不记录完整查询内容。
- `result_summary` 只记行数/来源，不记具体行。
- 失败/拒绝也写，`decision=deny/error`。

## 哈希链

MVP 的审计是 SQLite 追加表 + 哈希链：

```text
hash_n = sha256(prev_hash + canonical(event_n without hash))
```

- 每条事件带前一条的 `hash`。
- 第一条 `prev_hash=GENESIS`。
- 改一条事件，后续链断，`verify-audit` 报 `broken_at`。
- 这不是 WORM，也不是外部不可篡改存储；它只能证明“本地库被改过”，不能防 root/管理员直接重写整个库。

生产需要：

- WORM/对象锁/一次性写入存储。
- 外部 SIEM/日志服务。
- 定期签名/锚定（如每日哈希写到独立存储）。
- 证据包导出（谁、何时、什么策略、什么结果）。
- 保留策略/删除策略（合规要求）。

## 审计能回答什么问题

- 谁在什么时候调用了哪个工具？
- 看了哪个指标/实体/文档？
- 命中了哪些源系统？
- 返回多少行？
- 是否被拒绝？为什么？
- 策略版本是什么？
- 这次访问是否脱敏？

不能回答（MVP）：

- 具体返回了哪些行（只记摘要）。
- 跨 Host 的统一会话（只记桥内调用）。
- 工作台侧的对话内容（那属于 Host 日志）。

## 私有化：五个问题

见[私有化部署与数据边界](../03-security/private-deployment.md)。核心是：

1. 策略谁定？
2. 日志谁有？
3. 密钥谁管？
4. 供应商能不能进？
5. 数据能不能只给最小必要？

五个都归企业，才叫真控制。

## 常见误区

| 误区 | 纠正 |
| --- | --- |
| “工作台有权限，桥不用做” | 工作台管前门，桥管后门；源系统行/字段权限是另一层 |
| “桥权限可以替代工作台” | 不能；桥不负责登录、Agent、知识库空间 |
| “私有化就等于零出域” | 不；SaaS Host 仍收到上下文包 |
| “哈希链就是 WORM” | 不；本地哈希链只防本地篡改，不防管理员重写 |
| “审计越多越好” | 不；过度记录会泄露敏感信息，还会拖垮性能 |
| “默认允许，再按角色收紧” | 错；必须默认拒绝，显式允许 |
