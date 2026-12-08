---
title: "架构总览"
parent: "02 架构"
nav_order: 1
---

# 架构总览

## 一句话

WorkbenchBridge 是一个单进程、零第三方运行时依赖的轻量服务：北向接 MCP Host，南向接连接器，中间是语义清单、策略引擎、查询编排和审计账本。

## 组件

```mermaid
flowchart TB
    subgraph Hosts[AI 工作台 / Host]
        H1[Host A]
        H2[Host B]
    end

    subgraph Bridge[WorkbenchBridge]
        MCP[MCP 协议层<br/>HTTP /mcp + stdio]
        AUTH[认证]
        POLICY[策略引擎]
        MANIFEST[语义清单]
        QUERY[查询编排]
        AUDIT[审计账本]
        REG[工具注册表]
        CONN[连接器管理]
    end

    subgraph Sources[源系统]
        CRM[(CRM)]
        ERP[(ERP)]
        FIN[(财务)]
        DOC[(文档/知识库)]
    end

    H1 -->|JSON-RPC + Bearer| MCP
    H2 -->|JSON-RPC + Bearer| MCP
    MCP --> AUTH
    AUTH --> POLICY
    POLICY --> REG
    REG --> QUERY
    QUERY --> MANIFEST
    QUERY --> CONN
    CONN --> CRM
    CONN --> ERP
    CONN --> FIN
    CONN --> DOC
    REG --> AUDIT
    POLICY --> AUDIT
```

## 请求生命周期

一次 `query_metric`：

1. **传输层**：HTTP `POST /mcp` 或 stdio 读到 JSON-RPC。
2. **认证**：从 `Authorization: Bearer` 或 `WORKBENCHBRIDGE_TOKEN` 解析用户。
3. **工具路由**：`tools/call` 找到 `query_metric`。
4. **策略检查**：角色是否允许该指标？区域范围？行数上限？
5. **清单解析**：取指标 SQL、期间、维度、来源、定义。
6. **查询编排**：注入 `/*REGION_FILTER*/`、`LIMIT`，通过连接器执行。
7. **结果处理**：聚合、脱敏、行数限制、附上定义/来源/置信度。
8. **审计**：写哈希链事件。
9. **返回**：MCP `content` + `structuredContent`；错误用 `isError` 或 JSON-RPC error。

## 部署形态

### 开发/演示

- 单进程，SQLite 演示库，HTTP 或 stdio。
- 零第三方依赖，`pip install -e .` 即可。

### 企业私有化（目标形态）

```text
企业 VPC / 机房
├── WorkbenchBridge（单进程/容器）
├── 连接器（DMZ / 出站白名单）
├── 审计存储（本地 + SIEM 导出）
├── 密钥管理（KMS/HSM/BYOK）
└── 源系统（CRM/ERP/财务/文档）
```

- 北向只暴露给企业内的 Host 或经 API 网关。
- 南向连接器用只读凭据、最小权限、出站白名单。
- 策略/日志/密钥留在企业。
- SaaS Host 仍会收到上下文包；桥做最小必要/脱敏/聚合。

### 高可用（扩展方向）

- 多实例 + 共享审计存储 + 共享策略/清单。
- 连接器池化、限流、熔断。
- 审计 WORM/外部 SIEM。
- 这不是 MVP 的能力。

## 设计原则

1. **协议与业务分离**：MCP 层只做 JSON-RPC；工具层做意图；查询层做编排；连接器层做适配。
2. **模型不写 SQL**：SQL 来自清单，经过审核；模型只选指标/维度/过滤。
3. **默认拒绝**：没有明确允许的，一律拒绝；错误信息不泄露敏感数据。
4. **最小数据**：只取需要的字段/行；返回前脱敏/聚合/限行。
5. **可解释**：每个结果带定义、来源、期间、置信度。
6. **可审计**：每次调用都写事件；失败也写。
7. **可替换**：Host、连接器、语义清单都可以换；核心不绑定某一家。
8. **轻**：单进程、零依赖、Docker 可跑；不引入重型平台。

## 非目标

- 不做数据复制/ETL/数仓。
- 不做 Agent 编排/对话 UI。
- 不做模型路由/训练。
- 不做全量数据资产目录。
- 不做“唯一企业大库”。

## 代码结构

```text
src/workbenchbridge/
├── config.py        # 配置加载
├── manifest.py      # 语义清单
├── policy.py        # 认证/授权/脱敏
├── audit.py         # 哈希链审计
├── query.py         # 查询编排
├── tools.py         # 4 个工具
├── mcp.py           # JSON-RPC/MCP
├── server.py        # HTTP 服务 + 管理端点
├── stdio.py         # stdio 传输
├── demo.py          # 演示数据
├── cli.py           # 命令行
└── connectors/
    └── sqlite.py    # SQLite 联邦连接器
```
