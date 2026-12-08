---
title: "策略配置与演练"
parent: "06 运维"
nav_order: 2
---

# 策略配置与演练

> 策略是桥的“后门权限”。改策略比改代码风险更高，必须版本化、演练、审批、回滚。

## 策略文件

`config/policy.json`：

- `roles.<role>.regions`
- `clearance`
- `mask_fields`
- `max_rows`
- `deny_metrics`
- `deny_entities`

`config/users.json`：

- `id/name/role/token/regions`

生产不要把用户/角色写死在 JSON；从 IdP/SCIM 同步，JSON 只做本地映射/演示。

## 变更流程

1. **提出**：谁需要什么权限，为什么，范围多大。
2. **评审**：业务负责人 + 安全/数据治理。
3. **演练**：用 `/admin/policy/simulate` 或测试用例，看允许/拒绝。
4. **灰度**：先小范围用户/部门。
5. **上线**：版本化、记录变更、通知。
6. **监控**：拒绝率、异常访问、误拦。
7. **回滚**：保留上一版，出问题立即回。

## 策略演练

管理端点：

```bash
POST /admin/policy/simulate
X-Admin-Token: <admin-token>
Content-Type: application/json

{
  "user": "u-sales",
  "tool": "query_metric",
  "arguments": {"metric_name": "net_revenue", "filters": {"period": "2026Q4"}}
}
```

响应：

```json
{
  "allowed": true,
  "reason": "...",
  "policy_id": "...",
  "regions": ["east"],
  "mask_fields": ["email", "phone"],
  "max_rows": 50
}
```

注意：这是**决策演练**，不查源系统、不写审计。生产应把它做成“策略仿真 + 影响分析”，显示“会放过/拦住谁”。

## 测试用例（必须）

- 销售查华东 → 允许，1 行。
- 销售查华北 → 不在区域 → 拒绝/not found。
- 实习生查净收入 → 拒绝。
- 实习生查客户 → 拒绝。
- 财务查全部 → 允许，3 行。
- 普通员工查 PII → 脱敏。
- 未知 token → `-32001`。
- 超行数 → 截断到上限。
- 缺期间 → 默认期间/错误。
- 未知指标 → `-32602`。

## 常见策略错误

| 错误 | 后果 | 修复 |
| --- | --- | --- |
| 默认允许 | 越权 | 默认拒绝，显式允许 |
| 只在前端过滤 | 绕过 | 服务端执行 |
| 区域只过滤返回 | SQL 仍查全量 | 注入 SQL + 返回复核 |
| 脱敏只在文档写 | 实际没做 | 策略/实体 mask_fields + 测试 |
| 行数上限太大 | 拖库/泄露 | 按角色设硬上限 |
| 拒绝名单为空但以为拒绝 | 误以为安全 | 显式 deny + 测试 |
| 用户可覆盖角色区域为 `*` | 越权 | 生产禁止用户自改区域 |
| 策略无版本/无审批 | 无法追责 | 版本化/审批/回滚 |

## 生产建议

- ABAC：角色 + 区域 + 密级 + 目的 + 时间 + JIT。
- 策略即代码：Git/PR/CI/测试。
- 策略仿真：影响分析、diff、灰度。
- 策略版本：`effective_from`、回滚。
- 多租户：按租户隔离策略/密钥/审计。
- 管理面：SSO/RBAC/双人审批/审计。
