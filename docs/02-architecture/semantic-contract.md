---
title: "语义契约规范"
parent: "02 架构"
nav_order: 3
---

# 语义契约规范

> 语义契约（Semantic Contract）是 WorkbenchBridge 的核心资产。它不是“数据字典”那么简单，而是企业对自己数据的**解释权**：这个指标叫什么、怎么算、从哪来、谁负责、谁能看、什么版本生效。

## 为什么需要它

没有契约时：

- 两个 Host 对“净收入”各有各的算法。
- 换 Host 时，口径留在旧厂商的提示词里，拿不走。
- 审计时说不清“这个数怎么来的”。
- 模型自由写 SQL，权限和口径都不可控。

有契约时：

- 指标、实体、Join、权限、审计规范化。
- 多 Host 共用一份口径。
- 换 Host 不换契约。
- 模型只选意图，不写 SQL。

## 契约包含什么

| 类别 | 字段/内容 | 作用 |
| --- | --- | --- |
| 业务实体 | 实体名、主键、字段、密级、脱敏字段、关联记录 | 定义“客户/订单/员工”是什么 |
| 指标 | 名称、描述、公式、单位、负责人、版本、密级 | 定义“净收入”是什么 |
| SQL | 只读查询、区域过滤标记、来源表 | 让桥渲染可审核的查询 |
| 维度 | 区域、产品线、渠道、时间粒度 | 支持分组/切片 |
| 期间 | 季度/月度/自定义起止 | 统一时间口径 |
| 数据源映射 | 每个指标/实体对应哪个 connector/table/field | 跨源 Join 的基础 |
| 权限 | 角色、区域、密级、脱敏、行数、拒绝名单 | 策略执行 |
| 审计 | 记录字段、保留、导出 | 访问账本 |
| 质量/新鲜度 | 延迟、完整性、可信度 | 回答置信度 |
| 版本/负责人 | 谁负责、何时生效、如何回滚 | 治理 |

## 一个指标的完整例子

`config/manifest.json` 里的 `net_revenue`：

```json
{
  "name": "净收入",
  "description": "已确认订单的收款金额扣除退款后的净额。",
  "unit": "CNY",
  "owner": "Finance / Revenue Accounting",
  "version": "1.0",
  "sensitivity": "internal",
  "sql": "SELECT c.region AS region, ROUND(SUM(p.amount - p.refund), 2) AS net_revenue, COUNT(DISTINCT p.order_id) AS orders FROM crm.customers c JOIN erp.orders o ON o.customer_id = c.customer_id JOIN finance.payments p ON p.order_id = o.order_id WHERE o.order_date >= :start AND o.order_date < :end AND o.status = 'confirmed' /*REGION_FILTER*/ GROUP BY c.region ORDER BY c.region",
  "region_column": "c.region",
  "dimensions": {
    "region": "c.region"
  },
  "periods": {
    "2026Q4": {
      "start": "2026-10-01",
      "end": "2027-01-01"
    }
  },
  "default_period": "2026Q4",
  "sources": ["crm.customers", "erp.orders", "finance.payments"],
  "definition": {
    "formula": "SUM(payment.amount - payment.refund) for confirmed orders",
    "time_basis": "order confirmation date",
    "excludes": ["cancelled orders", "internal transactions", "test orders", "tax"],
    "region_basis": "customer contract region",
    "currency": "CNY"
  }
}
```

### 关键字段解释

| 字段 | 作用 |
| --- | --- |
| `sql` | 桥实际执行的查询；必须包含 `/*REGION_FILTER*/` 标记 |
| `region_column` | 区域字段，用于策略注入过滤和结果校验 |
| `dimensions` | 允许的维度；MVP 只支持 `region` |
| `periods` | 允许的期间；`start` 含、`end` 不含 |
| `default_period` | 不传期间时用哪个 |
| `sources` | 结果里展示的来源，便于审计/引用 |
| `definition` | 人话解释：公式、时间、排除项、区域、币种 |
| `owner` | 谁对口径负责；没有 owner 的指标不应上线 |
| `version` | 口径版本；变更要留痕 |
| `sensitivity` | 指标密级；策略会检查 |

### 为什么 SQL 里要有 `/*REGION_FILTER*/`

桥不让模型写 SQL，但桥自己也不能把区域过滤写死。做法是：

- 清单 SQL 里留一个标记 `/*REGION_FILTER*/`。
- 查询时，桥把 `AND c.region IN (...)` 替换进去。
- 这样同一份 SQL 可以服务不同区域范围的员工，而不用复制多份。

如果没有这个标记，清单加载会失败。这是故意的：防止有人写一条绕过区域过滤的 SQL。

### 为什么 `start` 含、`end` 不含

统一用半开区间 `[start, end)`，避免“季度最后一天算不算”的争议。`2026Q4` 是 `2026-10-01` 到 `2027-01-01`（不含）。

## 实体定义

`customer` 实体：

```json
{
  "name": "客户",
  "connector": "crm",
  "table": "customers",
  "id_column": "customer_id",
  "region_column": "region",
  "sensitivity": "internal",
  "mask_fields": ["email", "phone"],
  "fields": ["customer_id", "name", "region", "segment", "owner", "email", "phone"],
  "related": [
    {
      "name": "recent_orders",
      "connector": "erp",
      "table": "orders",
      "foreign_key": "customer_id",
      "columns": ["order_id", "order_date", "amount", "status"],
      "order_by": "order_date DESC",
      "limit": 5
    }
  ]
}
```

- `sensitivity` 是实体密级；策略会检查用户密级。
- `mask_fields` 是返回前必须脱敏的字段；策略也可以追加脱敏。
- `related` 允许“客户 + 最近订单”跨源组装；每个关联有独立 limit。
- 区域过滤会作用在主实体；关联记录不自动继承区域，生产应显式加策略。

## 版本与治理

### 版本

- 每个指标/实体有 `version`。
- 变更记录在 `CHANGELOG.md` 或企业自己的变更系统。
- 破坏性变更（改公式、改时间口径）必须新版本 + 生效日 + 通知。
- MVP 不做自动版本切换；生产应支持 `metric@version` 或 `effective_from`。

### 负责人

- 没有 owner 的指标不允许上线。
- owner 对公式、排除项、时间口径负责。
- 跨部门指标由数据治理委员会/财务口径负责人拍板。

### 评审

上线前至少检查：

1. SQL 是否只读、是否含区域标记。
2. 公式是否与业务解释一致。
3. 排除项是否完整（取消单、内部交易、测试单、税）。
4. 时间口径是否明确（下单/确认/收款）。
5. 区域口径是否明确（签约区域/发货区域/服务区域）。
6. 权限/脱敏是否配置。
7. 来源是否列全。
8. 是否有 owner/version。

## 常见错误

| 错误 | 后果 |
| --- | --- |
| SQL 没有 `/*REGION_FILTER*/` | 清单加载失败，防止绕过区域 |
| 公式和描述不一致 | 两个 Host 给出不同答案 |
| 时间口径不说清 | 季度末数字对不上 |
| 区域口径不说清 | 销售和财务吵架 |
| 没有 owner | 没人对口径负责，变更失控 |
| 把 PII 字段放进 `fields` 但不 mask | 数据泄露 |
| 直接复制源表全量字段 | 返回过大，权限/性能风险 |
| 让模型写 SQL | 权限/口径/审计全部失控 |

## 怎么新增一个指标

1. 在 `config/manifest.json` 的 `metrics` 下加一个 key。
2. 写 `name/description/unit/owner/version/sensitivity`。
3. 写只读 SQL，包含 `/*REGION_FILTER*/`。
4. 配 `region_column`、`dimensions`、`periods`、`default_period`、`sources`、`definition`。
5. 在 `config/policy.json` 里确认角色可见/拒绝。
6. 跑 `python -m unittest discover -s tests -v`。
7. 用 `python -m workbenchbridge call --tool query_metric ...` 验证。
8. 更新文档/变更记录。

## 与旧版 9 工具设计的关系

旧研究报告里的 9 工具/6 连接器是完整产品愿景；当前 MVP 收敛为 4 工具，因为：

- 先证明“语义 + 权限 + 审计 + 跨源”机制。
- 工具越多，权限/审计面越大，MVP 越难验证。
- 4 工具已能覆盖“知识检索、指标解释、指标查询、实体画像”四条主路径。

9 工具是路线图，不是当前 API。见 [Roadmap](../../ROADMAP.md)。
