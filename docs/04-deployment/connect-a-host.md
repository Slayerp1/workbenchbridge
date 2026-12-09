---
title: "接入 AI 工作台"
parent: "04 部署"
nav_order: 2
---

# 接入 AI 工作台

> 目标：让一个 MCP Host 连上 WorkbenchBridge，并能调用 4 个工具。
>
> 不同 Host 的配置格式/UI 不一样；下面给通用做法和常见示例，具体以 Host 官方文档为准。

## 两种传输

| 传输 | 适用 | 入口 |
| --- | --- | --- |
| HTTP | SaaS/支持远程 MCP 的 Host | `POST http://<bridge>/mcp` |
| stdio | 桌面 Host，由 Host 启动子进程 | `python -m workbenchbridge ... stdio` |

生产建议 HTTP + TLS + API 网关；桌面/本地开发可用 stdio。

## 兼容性矩阵

只有实际跑过、留有记录的配置才标“已验证”；其余都是“示例，未验证”——按 MCP 规范应该能用，但没人确认过。Host 版本更新很快，日期比版本号更能说明结果有多新。

| Host | 传输 | 验证版本 / 日期 | 状态 | 说明 |
| --- | --- | --- | --- | --- |
| 通用 MCP HTTP 客户端 | HTTP `POST /mcp` | `c19bd5c`，Python 3.12.10，Windows 11，2026-12-09 | 已验证（协议冒烟） | 用 `curl` 走完 `GET /health`、`initialize`、`tools/list`（4 个工具）、实习生 `query_metric` 返回 `-32002`。未接真实 Host。配置：[`generic-http.json`](../../examples/hosts/generic-http.json) |
| 通用 MCP stdio 客户端 | stdio | `c19bd5c`，Python 3.12.10，Windows 11，2026-12-09 | 已验证（协议冒烟） | 通过 stdin 发送 `tools/list`，stdout 返回一行 JSON-RPC 结果。未接真实 Host。配置：[`generic-stdio.json`](../../examples/hosts/generic-stdio.json) |
| Claude Desktop | stdio | — | 示例，未验证 | 见下方 [Claude Desktop](#claude-desktop) |
| Cursor | HTTP / stdio | — | 示例，未验证 | 见下方 [Cursor](#cursor) |
| VS Code（MCP 扩展） | HTTP / stdio | — | 示例，未验证 | 见下方 [VS Code](#vs-codemcp-扩展) |
| 豆包工作 / WorkBuddy / 千问办公 | 取决于厂商 | — | 示例，未验证 | 只有支持远程或自定义 MCP 时才能直连，见下方说明 |

另外，MCP 请求处理（`initialize`、`tools/list`、`tools/call`、拒绝和未知 token）由 `tests/test_mcp.py` 在进程内覆盖，每次 CI 都会跑。但这只测协议处理，不测任何 Host。

### 提交新的验证结果

在真实 Host 里跑通后，开一个 issue 或 PR 更新上表，至少写明：

1. Host 名称和版本，操作系统，传输方式（HTTP 或 stdio）；
2. WorkbenchBridge 的 commit 和 Python 版本；
3. 用的配置（去掉真实 token，demo token 可以保留）；
4. 跑过的[验证清单](#验证清单)条目，以及失败项的现象；
5. 日期。

没有记录的结果不要标“已验证”。结果过时了（Host 大版本升级后没人复测），就改回“示例，未验证”，或者在说明里写清楚。

## 通用 HTTP 配置

```text
Name: workbenchbridge
URL:  http://127.0.0.1:8787/mcp
Auth: Authorization: Bearer <user-token>
```

- 每个员工一个 token；不要共用。
- 不要把 `admin_token` 给 Host。
- 生产用 OIDC/SAML 换 token；MVP 的 demo token 只用于演示。

## 通用 stdio 配置

```json
{
  "mcpServers": {
    "workbenchbridge": {
      "command": "python",
      "args": [
        "-m",
        "workbenchbridge",
        "--config",
        "D:\\path\\to\\workbenchbridge\\config\\config.json",
        "stdio"
      ],
      "env": {
        "WORKBENCHBRIDGE_TOKEN": "<user-token>",
        "PYTHONPATH": "D:\\path\\to\\workbenchbridge\\src"
      }
    }
  }
}
```

- `--config` 用绝对路径，避免 Host 工作目录不同。
- `PYTHONPATH` 指向 `src`，或者先 `pip install -e .` 后省略。
- `WORKBENCHBRIDGE_TOKEN` 是员工 token，不是 admin token。

## 常见 Host 示例

### Claude Desktop

配置文件通常在：

- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`

示例：

```json
{
  "mcpServers": {
    "workbenchbridge": {
      "command": "python",
      "args": [
        "-m", "workbenchbridge",
        "--config", "D:\\企业私有数据库\\WorkbenchBridge\\config\\config.json",
        "stdio"
      ],
      "env": {
        "WORKBENCHBRIDGE_TOKEN": "demo-finance-token",
        "PYTHONPATH": "D:\\企业私有数据库\\WorkbenchBridge\\src"
      }
    }
  }
}
```

重启 Claude Desktop 后，在工具列表里应能看到 `search_context`、`describe_metric`、`query_metric`、`get_entity_profile`。

### Cursor

Cursor 的 MCP 配置通常在项目/用户设置里，支持 `mcpServers`。示例：

```json
{
  "mcpServers": {
    "workbenchbridge": {
      "url": "http://127.0.0.1:8787/mcp",
      "headers": {
        "Authorization": "Bearer demo-finance-token"
      }
    }
  }
}
```

如果当前 Cursor 版本只支持 stdio，用上面的 stdio 配置。

### VS Code（MCP 扩展）

不同扩展的配置键不同，通常是 `mcp.servers` 或 `mcpServers`。示例：

```json
{
  "servers": {
    "workbenchbridge": {
      "type": "http",
      "url": "http://127.0.0.1:8787/mcp",
      "headers": {
        "Authorization": "Bearer demo-finance-token"
      }
    }
  }
}
```

以你安装的 MCP 扩展文档为准。

### 豆包工作 / WorkBuddy / 千问办公

这类 Host 的 MCP 接入方式由厂商决定，常见两种：

1. **支持远程 MCP/自定义 MCP**：填 URL `http://<bridge>/mcp`，Header `Authorization: Bearer <token>`。
2. **只支持 stdio/本地插件**：用上面的 stdio 配置，或让厂商的 FDE 做一个 Host 侧适配。

如果 Host 只支持厂商私有连接器、不支持 MCP，WorkbenchBridge 不能直接接入；需要 Host 侧适配器，或改用支持 MCP 的 Host。这是产品边界，不要承诺“任何 Host 都能接”。

## 多 Host 共用

```text
Host A（豆包工作）──┐
Host B（WorkBuddy）─┼──> 同一个 http://bridge:8787/mcp
Host C（其他）─────┘
```

- 每个 Host 用不同员工的 token。
- 同一个语义清单、同一套策略、同一本审计。
- 换 Host 只换连接配置，不换桥。
- 注意：Host 的 Agent/提示词/UI 仍各自独立，桥不外部化这些。

## 验证清单

- [ ] `GET /health` 返回 `status=ok`。
- [ ] `initialize` 返回 `serverInfo.name=workbenchbridge`。
- [ ] `tools/list` 返回 4 个工具。
- [ ] `query_metric` 财务 token 返回 3 行。
- [ ] `query_metric` 销售 token 只返回 east。
- [ ] `query_metric` 实习生 token 返回 `-32002`。
- [ ] `verify-audit` 返回 `valid=true`。
- [ ] Host 侧能看到工具调用记录。

## 常见问题

### Host 找不到工具

- 检查 `initialize`/`tools/list` 是否成功。
- 检查 URL 是否带 `/mcp`。
- 检查 token 是否是用户 token（不是 admin token）。
- 检查 Host 是否支持 HTTP MCP；不支持就用 stdio 或适配器。

### 401/403

- `401`：token 缺失/无效。
- `403`：策略拒绝（桥返回 `-32002`，不是 HTTP 403）。
- 检查 `config/users.json` 和 `config/policy.json`。

### 返回空/区域不对

- 检查用户的 `regions`。
- 检查 manifest 的 `region_column` 和 `/*REGION_FILTER*/`。
- 检查期间 `2026Q4` 是否存在。

### stdio 无输出

- stdout 只输出 JSON-RPC；日志走 stderr。
- 检查 `PYTHONPATH`/`--config` 绝对路径。
- 先手工跑一遍：
  ```powershell
  '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' |
    python -m workbenchbridge --config config/config.json stdio --token demo-finance-token
  ```
