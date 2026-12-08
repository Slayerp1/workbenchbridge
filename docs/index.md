---
title: 首页
nav_order: 1
permalink: /
---

# WorkbenchBridge · 智台桥

**让 AI 工作台真正落地企业的中立上下文桥。**

WorkbenchBridge 站在 AI 工作台与企业真实系统之间：工作台只连一个受治理的 MCP 端点，桥用企业自有的语义契约解释“这个数是什么意思”，用策略控制“谁能看到哪些行和字段”，用审计账本记录“谁在什么时候拿走了什么”，用连接器访问 CRM、ERP、财务、文档等源系统。

它不复制业务数据，不替代工作台，也不把企业锁死在某一家厂商。

![有桥与无桥的数据流对比](assets/data-flow-compare.svg)

## 先读哪一篇

- **你是海外用户 / global reader**：从 [English docs](en/index.md) 开始。
- **你是 AI 工作台厂商的 FDE / 解决方案架构师**：读[为什么是 WorkbenchBridge](00-overview/why-workbenchbridge.md) 与[接入 AI 工作台](04-deployment/connect-a-host.md)。
- **你是企业 IT / 安全 / 数据治理负责人**：读[私有化部署与数据边界](03-security/private-deployment.md)、[权限与审计模型](02-architecture/policy-and-audit.md)、[生产检查表](04-deployment/production-checklist.md)。
- **你是开发者**：从[快速开始](04-deployment/quickstart.md)与仓库根 README 开始。
- **你想参与开源**：读[开源治理](05-open-source/governance.md)、[贡献指南](05-open-source/contributing.md)、[许可与商业边界](05-open-source/licensing.md)。

## 一句话边界

WorkbenchBridge 是**企业上下文契约层 + 轻运行时**，不是数据库、不是 AI 工作台、不是数据中台。

## 当前状态

0.1 MVP：4 个 MCP 工具、SQLite 演示连接器、服务端权限、哈希链审计、HTTP + stdio 传输、16 项测试。生产使用前必须完成[生产检查表](04-deployment/production-checklist.md)。
