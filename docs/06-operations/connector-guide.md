---
title: "连接器开发指南"
parent: "06 运维"
nav_order: 1
---

# 连接器开发指南

> 连接器是桥的“南向适配器”。它不是 MCP Server；它是桥访问源系统的一种方式。可以是 SQL、REST、gRPC、文件、消息队列，也可以是某个部门应用自己的 MCP。

## 当前 MVP

`SQLiteFederation`：

- 一个 `:memory:` SQLite 连接。
- 对每个 `connectors[]` 执行 `ATTACH DATABASE`。
- 逻辑名（`crm`/`erp`/`finance`/`knowledge`）成为 schema 名。
- `query(sql, params)` 执行并返回 `list[dict]`。
- `scalar` 取第一行第一列。
- 线程锁保护。

只适合演示。不要用它接生产大库。

## 连接器接口（建议）

生产连接器应实现：

```python
class Connector:
    name: str
    def query(self, sql: str, params: dict) -> list[dict]: ...
    def scalar(self, sql: str, params: dict) -> Any: ...
    def close(self) -> None: ...
```

扩展建议：

- `health()`：源系统可达/延迟。
- `capabilities()`：支持 Join/聚合/分页/参数化。
- `explain(sql)`：查询计划/成本。
- `cancel(query_id)`：取消长查询。
- `metadata()`：表/字段/类型/敏感标签。

## 新增一个 SQL 连接器

1. 在 `src/workbenchbridge/connectors/` 新建模块。
2. 实现 `query/scalar/close`。
3. 用只读连接/只读账号。
4. 参数化查询；不要让模型拼 SQL。
5. 超时/重试/熔断/限流。
6. 错误映射为 `ConnectorError`，不要泄露源细节。
7. 在 `config.json` 注册 `type`。
8. 在 `server.py`/`query.py` 选择连接器。
9. 加测试（本地容器/模拟）。
10. 加文档/认证清单。

## 新增一个 REST 连接器

REST 源通常不能直接执行 SQL。做法：

- 连接器暴露“取实体/取指标”的方法，不是通用 SQL。
- 清单里定义资源路径/字段映射/分页/过滤。
- 桥的查询层做内存 Join/聚合（注意数据量/权限）。
- 或者要求源端提供聚合 API，桥只做权限/组装。
- 不要把所有分页数据拉到桥里；用聚合/阈值/限制。

## 新增一个 MCP 源

如果部门应用自己提供 MCP：

- 桥可以作为 MCP Client 调它。
- 但要注意：MCP 不是双向总线；桥只调用允许的工具。
- 权限要下推到源 MCP；桥仍做自己的策略。
- 审计要记录源 MCP 调用。
- 不要让源 MCP 反向控制桥/Agent。

## 安全要求

- 只读账号/最小权限。
- 凭据在 KMS/Vault，不在配置文件。
- TLS/mTLS。
- 出站白名单/DMZ。
- 查询超时/行数上限/聚合阈值。
- 错误不泄露表名/连接串/凭据。
- 记录源系统/表/行数到审计（不记录具体敏感值）。

## 测试清单

- [ ] 连接成功/失败。
- [ ] 只读（写操作被拒）。
- [ ] 参数化/注入尝试。
- [ ] 超时/取消。
- [ ] 分页/大结果。
- [ ] 权限下推/区域过滤。
- [ ] 错误映射。
- [ ] 凭据轮换。
- [ ] 审计事件。
- [ ] 性能基线。

## 认证连接器（扩展）

认证不是“代码能跑”，而是：

- 版本/兼容矩阵。
- 权限下推测试。
- 性能/限流测试。
- 安全评审。
- 升级/回滚。
- 支持/SLA。
- 文档/示例。
- 认证徽章/目录。

认证连接器与社区连接器分开管理；具体认证计划、范围和条款另行公布，不在公开仓库中列价格或客户承诺。
