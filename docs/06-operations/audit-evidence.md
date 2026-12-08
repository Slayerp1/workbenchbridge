---
title: "审计与证据包"
parent: "06 运维"
nav_order: 3
---

# 审计与证据包

> 审计不是“多打日志”，而是“出了事能说清楚”。桥的审计目标是：谁、何时、以什么身份、通过什么工具、访问了哪个源系统的什么数据、返回多少行、是否被拒绝。

## 当前 MVP

- SQLite 表 `audit_events`。
- 每次工具调用写一条。
- 哈希链：`prev_hash + canonical(event) -> hash`。
- `python -m workbenchbridge verify-audit` 校验。
- 管理端点：
  - `GET /admin/audit/verify`
  - `GET /admin/audit/events?limit=10`
- 失败/拒绝也写；`result_hash` 只存摘要哈希，不存具体行。

## 事件字段

| 字段 | 说明 |
| --- | --- |
| `id` | 自增 |
| `ts` | 时间戳 |
| `user_id` | 员工 ID |
| `role` | 角色 |
| `tool` | 工具名 |
| `arguments` | 调用参数（生产应脱敏/白名单） |
| `decision` | `allow/deny/error` |
| `reason` | 决策原因 |
| `sources` | 命中的源系统 |
| `result_count` | 返回行数 |
| `result_hash` | 结果 JSON 的 SHA-256（不存具体行） |
| `prev_hash` | 前一条哈希 |
| `hash` | 本条哈希 |

## 校验

```bash
python -m workbenchbridge --config config/config.json verify-audit
```

响应：

```json
{"valid": true, "checked": 12, "last_hash": "..."}
```

篡改后：

```json
{"valid": false, "checked": 12, "broken_at": 5, "reason": "hash mismatch"}
```

## 查看

```bash
curl -H "X-Admin-Token: demo-admin-token" \
  "http://127.0.0.1:8787/admin/audit/events?limit=20"
```

## 证据包（建议格式）

生产部署应能导出：

```text
evidence-pack/
├── manifest.json          # 导出范围/时间/版本/哈希
├── policy-snapshot.json   # 策略版本
├── semantic-snapshot.json # 清单版本
├── audit-events.jsonl     # 事件流
├── audit-chain-proof.json # 哈希链/锚定
├── access-summary.csv     # 按用户/工具/源系统汇总
├── denied-summary.csv     # 拒绝事件
└── README.md              # 说明/验证方法
```

证据包应回答：

- 时间范围/系统范围。
- 谁导出的、何时、用什么版本。
- 策略/清单快照。
- 事件完整性（哈希/锚定/签名）。
- 缺口（哪些日志没有/哪些源不支持）。

## 生产要求

- WORM/对象锁/一次性写入。
- 每日哈希锚定到独立存储/区块链/公证（可选）。
- SIEM/日志平台接入。
- 保留/删除策略（法规/诉讼保留）。
- 字段级脱敏，不记录完整敏感参数。
- 双人审批导出。
- 备份/恢复演练。

## 合规场景

| 场景 | 证据 |
| --- | --- |
| 等保安全审计 | 事件、用户、时间、源、结果、完整性 |
| SOX 财务口径 | 指标定义/版本/审批/访问 |
| GDPR 最小必要 | 脱敏/行过滤/聚合/访问记录 |
| 数据出境 | 字段级最小化/接收方/审批 |
| 内部调查 | 谁在何时看了什么/是否拒绝 |

## 限制（MVP）

- 本地 SQLite，不是 WORM。
- 管理员可重写整个库；哈希链只能发现“改动”，不能阻止。
- 没有 SIEM/证据包导出。
- `arguments` 可能含敏感信息；生产要脱敏/白名单。
- 没有跨 Host 会话关联。
- 没有保留/删除策略。

不要对客户说“我们的审计不可篡改”。准确说法：**“本地哈希链可检测篡改；生产版可接 WORM/SIEM 做不可抵赖。”**
