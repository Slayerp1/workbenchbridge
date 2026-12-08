---
title: "路线图"
parent: "07 参考"
nav_order: 4
---

# 路线图（参考）

完整版见根目录 [ROADMAP.md](../../ROADMAP.md)。

## 阶段

| 版本 | 主题 | 关键能力 |
| --- | --- | --- |
| 0.1（当前） | MVP | 4 工具、Manifest、策略、哈希链审计、SQLite 联邦、HTTP/stdio、16 测试 |
| 0.2 | 协议/连接器硬化 | MCP 兼容测试、Postgres/MySQL/REST 连接器、JSON Schema、超时/限流、审计导出 |
| 0.3 | 身份/策略基础 | OIDC 登录、token exchange、策略版本/审批/回滚、只读管理台/审计查看 |
| 0.4 | 证据/可靠性基础 | JSONL 审计导出/保留、查询预算/熔断、监控、升级/回滚/备份演练、连接器一致性测试 |
| 1.0 | 生产候选 | 安全评审/渗透、SBOM/签名、升级/回滚/备份、兼容矩阵、参考部署、稳定协议/连接器接口 |

## 开源优先

1. 5 分钟 demo 在 Windows/macOS/Linux 可靠。
2. Host 适配示例（Claude Desktop/Cursor/VS Code/通用 HTTP/stdio）。
3. 连接器模板（Postgres、MySQL、REST、CSV）。
4. 文档/翻译。
5. good first issue + 连接器接口测试清单。

## 独立扩展

高级企业身份/策略、WORM/证据、HA/SLA、认证连接器、OEM/白标、培训认证等企业特有需求，可能作为独立模块/服务推进。它们不属于开源核心路线图，也不会为了收费而移除核心能力；具体范围和条款不在这份公开文档中列出。

## 不做

- AI 工作台/聊天 UI。
- 通用数仓/ETL。
- 全量数据目录/重型治理平台。
- 模型训练/路由。
- “唯一企业大库”。
