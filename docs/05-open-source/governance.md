---
title: "开源治理"
parent: "05 开源"
nav_order: 1
---

# 开源治理（摘要）

完整版见根目录 [GOVERNANCE.md](../../GOVERNANCE.md)。

## 角色

- **项目主人**：Forrest Yue。最终决定方向、许可证、商标、商业边界、安全披露。
- **维护者**：triage、review、release、docs、security、community。
- **贡献者**：issue、PR、连接器、文档、翻译、测试。
- **商业合作方**：OEM/白标等企业服务，单独签约。

## 决策

- 日常技术：维护者 lazy consensus。
- 路线图：GitHub Discussions + ROADMAP。
- 许可证/商标/商业边界/治理变更：项目主人决定。
- 安全：私密处理，项目主人最终披露。

## 贡献

- DCO sign-off（`git commit -s`）。
- 核心不要求 CLA。
- 核心 Apache-2.0；商业模块单独许可。

## 中立性

- 核心不偏袒任何 AI 工作台厂商。
- Host 特定代码放 examples/connectors，不放核心协议路径。
- OEM 合同不得要求开源项目偏袒某厂商。

## 变更

治理变更需公开 PR/discussion + 项目主人批准，并记录在 CHANGELOG。
