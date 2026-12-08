---
title: "贡献指南"
parent: "05 开源"
nav_order: 2
---

# 贡献指南（摘要）

完整版见根目录 [CONTRIBUTING.md](../../CONTRIBUTING.md)。

## 最快路径

```bash
git clone https://github.com/agentshow/workbenchbridge.git
cd workbenchbridge
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
python -m pip install -e .
python -m workbenchbridge seed-demo
python -m unittest discover -s tests -v
```

## PR 规则

- 一个 PR 只做一件事。
- 行为变更必须加测试。
- 公开行为/配置/schema 变更必须改文档。
- 权限检查必须在服务端；不能只靠客户端。
- 不能让模型写 SQL。
- 不要记录 token/客户数据/PII。
- `git commit -s` 签 DCO；核心不要求 CLA。

审核按风险分层：

- **快速通道**：文档、翻译、示例、测试、连接器模板、无行为变化的重构；维护者检查 CI、DCO 和范围后合并。
- **核心审核**：MCP 行为、manifest、policy、audit 核心、新连接器、配置 schema、不改变产品目标的架构/性能改动；维护者读 diff 后决定。
- **项目主人确认**：认证/授权、加密、审计链完整性、数据边界/出域、新增运行时依赖、外部网络调用/遥测、CI secrets/发布流程、许可证/商标/商业边界、破坏 API/MCP 兼容、不可逆迁移。

完整规则见根目录 [GOVERNANCE.md](../../GOVERNANCE.md)。

## 适合新手的任务

- Host 接入示例/文档。
- 连接器模板（Postgres、MySQL、REST、CSV）。
- 文档翻译/校对。
- 测试/错误信息改进。
- Docker/CI/发布脚本。
- 演示数据/演示脚本。

## 不适合放进核心的

- 某家 Host 的专有逻辑（放 examples/connectors）。
- 主要是企业特有、需要单独合同/部署的能力（高级身份/策略、WORM、HA、认证连接器、合规包）；维护者可能建议放到独立模块。
- 重型数据平台/数据目录功能。
- 模型训练/路由/对话 UI。

不确定时，开 Discussion；维护者会判断 open-core 边界。核心始终是 Apache-2.0，不要求 CLA。
