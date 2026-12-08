---
title: "数据流与 MCP 拓扑"
parent: "02 架构"
nav_order: 2
---

# 数据流与 MCP 拓扑

> 这一篇专门回答三个最容易讲乱的问题：
>
> 1. 有桥和没桥，数据到底怎么流？
> 2. 是不是“一个部门应用配一个 MCP”？
> 3. 桥到底把什么带出了企业，什么没有？

## 一张对比图

![有桥与无桥的数据流对比](../assets/data-flow-compare.svg)

左图：每个 AI 工作台直连每个源系统，形成 `Host × Source` 条点对点连接；口径、权限、日志各自一份。

右图：Host 只连桥的 1 个北向 MCP 端点；桥通过 N 个南向连接器访问源系统；口径、权限、审计在桥内统一执行。

## 没有桥时

```mermaid
flowchart LR
    H1[Host A] --> CRM[(CRM)]
    H1 --> ERP[(ERP)]
    H1 --> FIN[(Finance)]
    H1 --> DOC[(Documents)]
    H2[Host B] --> CRM
    H2 --> ERP
    H2 --> FIN
    H2 --> DOC
```

问题：

- 集成数量是 `Host × Source`，每增加一个 Host 或 Source，所有组合都要重做。
- 每个 Host 自己解释“净收入”，A 和 B 可能算法不同。
- 每个 Host 自己实现权限，源系统 ACL 不一定被尊重。
- 日志散在各 Host，企业拼不出完整账本。
- 换 Host 或换 Source，连接要重配。

## 有桥时

```mermaid
flowchart LR
    U[员工] --> H1[Host A]
    U --> H2[Host B]
    H1 -->|MCP + 员工身份| B[WorkbenchBridge]
    H2 -->|MCP + 员工身份| B
    B --> M[语义清单]
    B --> P[策略]
    B --> A[审计]
    B --> C[连接器]
    C --> CRM[(CRM)]
    C --> ERP[(ERP)]
    C --> FIN[(Finance)]
    C --> DOC[(Documents)]
```

## 一次查询的时序

```mermaid
sequenceDiagram
    participant E as 员工
    participant H as AI 工作台
    participant B as WorkbenchBridge
    participant M as 语义清单
    participant P as 策略
    participant C as 连接器
    participant S as 源系统
    participant A as 审计

    E->>H: 华东 Q4 净收入是多少？
    H->>B: tools/call query_metric + Bearer token
    B->>B: 认证：token -> 用户/角色
    B->>P: 能否看 net_revenue？区域？行数？
    P-->>B: allow(east, max 50)
    B->>M: 取指标 SQL/期间/维度/来源
    M-->>B: SQL + definition + sources
    B->>B: 注入 region filter + LIMIT
    B->>C: 执行联邦查询
    C->>S: CRM / ERP / Finance
    S-->>C: 最小字段结果
    C-->>B: 原始行
    B->>B: 聚合/脱敏/限行
    B->>A: 写审计事件
    B-->>H: 上下文包（数字+口径+来源+期间+置信度）
    H-->>E: 自然语言回答
```

## MCP 拓扑：北向 1 个端点，南向 N 个连接器

| 方向 | 是什么 | 数量 | 说明 |
| --- | --- | --- | --- |
| 北向 | Host ↔ WorkbenchBridge 的 MCP 端点 | 1 个端点，多个工具 | 所有 Host 都接同一个 `/mcp`；用 Bearer token 区分员工 |
| 南向 | WorkbenchBridge ↔ 源系统的连接器 | N 个 | 一个连接器可以覆盖一个应用、一个 API、一个数据库；不一定是 MCP |
| 工具 | 北向暴露的意图 | 当前 4 个 | `search_context`、`describe_metric`、`query_metric`、`get_entity_profile` |

**不是“一个部门应用配一个 MCP”的一对一关系。** MCP 是 Host 与桥的协议；桥与源系统之间是连接器。一个连接器可以是一个 SQLite 库、一个 REST API、一个 gRPC 服务、一个文件目录，也可以是某个部门应用自己提供的 MCP。

**MCP 不是双向总线。** 部门应用通常不能反向随意调用 Agent；MCP 的 sampling/elicitation 是受限的、由 Host 控制的。把 MCP 想成“标准插座”，不是“电话线”。

## 为什么单个部门应用的 MCP 做不了跨源 Join

CRM 的 MCP 只有客户表；ERP 的 MCP 只有订单表；财务的 MCP 只有收款表。

要算“华东 Q4 净收入”，需要：

1. CRM：客户在哪个区域。
2. ERP：这些客户有哪些已确认订单、订单日期在 Q4。
3. 财务：这些订单的收款和退款。

三个 MCP 各自都不知道另外两张表。让模型分别调三次、再在模型侧拼，会带来：

- 口径不一致：每个 MCP 可能对“净收入”有不同理解。
- 权限漏洞：模型侧拼接没有统一的区域/字段过滤。
- 审计断裂：三次调用散在不同系统，拼不出一笔完整账。
- 结果不可复现：模型每次拼法可能不同。

桥的做法：在清单里定义 Join 路径、基数关系、允许字段；查询引擎在一个联邦连接里执行；返回前统一聚合/脱敏/审计。模型只表达“我要华东 Q4 净收入”，不参与 SQL 拼接。

## 桥内到底存什么、不存什么

| 存 | 不存 |
| --- | --- |
| 语义清单（指标、实体、Join、口径） | 客户表、订单表、收款表等业务行 |
| 策略（角色、区域、密级、脱敏、行数） | 源系统的全量数据副本 |
| 审计事件（谁、何时、调什么、结果如何） | 模型提示词/对话全文（除非企业明确要求） |
| 连接器配置（只读凭据的引用） | 明文长期凭据（生产应放 KMS/Vault） |

## 换 Host 时发生什么

```mermaid
flowchart LR
    O[旧 Host] -->|MCP| B[WorkbenchBridge]
    N[新 Host] -->|同一个 MCP 端点| B
    B --> M[同一份清单]
    B --> P[同一套策略]
    B --> A[同一本审计]
    B --> C[同一组连接器]
```

- 接入层：新 Host 接同一个端点，不用重写 N 个直连。
- 语义层：同一份清单，口径不变。
- 权限/审计：同一套策略/账本，历史还在。
- **流程层**：新 Host 的 Agent、提示词、UI、审批流、用户习惯仍要重建；桥不外部化这些。

准确说法：**低成本换，不丢数据接入和口径；不是零成本换。**

## 换部门应用时发生什么

```mermaid
flowchart LR
    H[Host] -->|MCP| B[WorkbenchBridge]
    B --> C1[旧 CRM 连接器]
    B --> C2[新 CRM 连接器]
    C1 -.->|下线| S1[(旧 CRM)]
    C2 --> S2[(新 CRM)]
```

- 北向契约不变：Host 不用重配。
- 换一个连接器 + 改清单里的源映射。
- 如果新应用的字段/语义变了，清单要改；这是治理工作，不是零成本。
- 部门应用里的业务流程、报表、审批仍在应用里；桥不迁移这些。

## 什么数据会离开企业

这是私有化最关键的问题。分两种情况：

### Host 是 SaaS

```text
源系统（企业内） 
  → 桥（企业内，做最小必要/脱敏/聚合）
  → 上下文包（数字+口径+来源+引用）
  → SaaS Host（企业外）
```

- 原始行不一定出域；但**上下文包会出域**。
- 桥能做：字段级脱敏、行级过滤、聚合阈值、行数上限、只返回最小必要。
- 桥不能做：让 SaaS Host 完全看不到答案。
- 所以承诺是：**最小必要出域 + 企业控制**，不是“零出域”。

### Host 也是私有化/本地模型

```text
源系统 → 桥 → 私有 Host/本地模型 → 员工
```

- 理论上可以做到数据不出企业边界。
- 代价是 Host/模型也要私有化，失去 SaaS 的迭代/成本优势。
- 桥可以支持这种形态，但不能替 Host 承诺。

## 一张“谁拥有什么”的表

| 资产 | 企业 | WorkbenchBridge | AI 工作台厂商 |
| --- | --- | --- | --- |
| 源系统数据 | 拥有 | 不存储，只按权限读取 | 只收到上下文包 |
| 语义清单 | 拥有/治理 | 承载/执行 | 可读，不拥有 |
| 权限策略 | 拥有/拍板 | 执行 | 有自己的前门权限 |
| 审计账本 | 拥有 | 生成/保存/导出 | 有自己的产品日志 |
| 连接器 | 可自建/采购 | 提供/认证 | 可用 |
| Host/UI/Agent | 使用 | 不提供 | 拥有 |
| 品牌/标准 | 参与 | 项目主人 | 可适配 |

这张表说明：桥不是要把所有东西都抢过来，而是把**企业必须拥有的三样东西**（语义、策略、审计）从 Host 手里拿出来，放回企业。
