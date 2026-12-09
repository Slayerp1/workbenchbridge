---
title: "快速开始"
parent: "04 部署"
nav_order: 1
---

# 快速开始

> 目标：5 分钟内跑起来，用演示数据看到“跨源查询 + 权限 + 审计”三件事。

## 前置

- Python 3.11+
- Windows PowerShell / macOS / Linux
- 不需要数据库，不需要 Docker（可选）

## 1. 获取代码

```bash
git clone https://github.com/agentshow/workbenchbridge.git
cd workbenchbridge
```

没有 GitHub 仓库时，直接在项目目录 `D:\企业私有数据库\WorkbenchBridge` 操作。

## 2. 创建虚拟环境

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e .
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

如果不想安装，也可以直接设 `PYTHONPATH=src`：

```powershell
$env:PYTHONPATH = "src"
python -m workbenchbridge version
```

## 3. 生成演示数据

```bash
python -m workbenchbridge seed-demo
```

预期输出：

```json
{
  "customers": 5,
  "orders": 8,
  "payments": 7,
  "documents": 4,
  "data_dir": ".../examples/demo/data"
}
```

## 4. 启动 HTTP 服务

```bash
python -m workbenchbridge --config config/config.json serve
```

默认 `http://127.0.0.1:8787`。另开一个终端：

```bash
curl http://127.0.0.1:8787/health
```

预期：

```json
{"status":"ok","name":"workbenchbridge","version":"0.1.0","tools":4,"sources":["crm","erp","finance","knowledge"]}
```

## 5. 调一个真实查询

### 财务：全国净收入

```bash
python -m workbenchbridge --config config/config.json call \
  --tool query_metric \
  --user demo-finance-token \
  --args '{"metric_name":"net_revenue","filters":{"period":"2026Q4"}}'
```

预期：

```json
{
  "rows": [
    {"region": "east", "net_revenue": 315000.0, "orders": 4},
    {"region": "north", "net_revenue": 190000.0, "orders": 1},
    {"region": "south", "net_revenue": 128000.0, "orders": 2}
  ],
  "unit": "CNY",
  "sources": ["crm.customers", "erp.orders", "finance.payments"]
}
```

### 销售：只能看华东

```bash
python -m workbenchbridge --config config/config.json call \
  --tool query_metric \
  --user demo-sales-token \
  --args '{"metric_name":"net_revenue","filters":{"period":"2026Q4"}}'
```

预期只有 `east` 一行。

### 实习生：被拒绝

```bash
python -m workbenchbridge --config config/config.json call \
  --tool query_metric \
  --user demo-intern-token \
  --args '{"metric_name":"net_revenue","filters":{"period":"2026Q4"}}'
```

预期：

```json
{"error":"Policy denied","code":-32002}
```

### 客户画像：脱敏 + 关联订单

```bash
python -m workbenchbridge --config config/config.json call \
  --tool get_entity_profile \
  --user demo-sales-token \
  --args '{"entity_type":"customer","entity_id":"C001"}'
```

预期：`email`/`phone` 为 `***`，`related.recent_orders` 有订单。

## 6. 校验审计

```bash
python -m workbenchbridge --config config/config.json verify-audit
```

预期：

```json
{"valid": true, "checked": 5, "last_hash": "..."}
```

篡改测试：改 `runtime/audit.db` 里任意事件，再跑一次，`valid=false`、`broken_at` 指向被改的行。

## 7. 跑测试

```bash
python -m unittest discover -s tests -v
```

预期 16 项通过。

## 8. 用 MCP 客户端接入

HTTP：

```text
URL:  http://127.0.0.1:8787/mcp
Auth: Authorization: Bearer demo-finance-token
```

stdio：

```json
{
  "mcpServers": {
    "workbenchbridge": {
      "command": "python",
      "args": ["-m", "workbenchbridge", "--config", "config/config.json", "stdio"],
      "env": {"WORKBENCHBRIDGE_TOKEN": "demo-finance-token", "PYTHONPATH": "src"}
    }
  }
}
```

详见[接入 AI 工作台](connect-a-host.md)。

## Windows 一键自检

`scripts/quickstart-smoke.ps1` 依次检查 `version`、`seed-demo`、启动服务并请求 `/health`、财务 token 的允许查询、实习生 token 的拒绝查询（`-32002`）和 `verify-audit`，输出通过/失败表；任一步失败返回非零退出码，结束时一定会停掉它启动的服务：

```powershell
powershell -ExecutionPolicy Bypass -File scripts\quickstart-smoke.ps1
```

## 常见问题

### `ModuleNotFoundError: No module named 'workbenchbridge'`

没有安装包，也没设 `PYTHONPATH`。二选一：

```powershell
python -m pip install -e .
# 或
$env:PYTHONPATH = "src"
```

### 端口被占用

改 `config/config.json` 的 `server.port`，或关掉占用进程。

### `Source database not found`

先跑 `python -m workbenchbridge seed-demo`。演示库不提交到 Git（`.gitignore` 已忽略）。

### 审计链 `valid=false`

本地 `runtime/audit.db` 被改过，或复制了旧库。删掉 `runtime/audit.db` 重新跑；生产不要随便删审计。

### Windows 执行策略阻止激活

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

### 想看请求/响应

```powershell
$body = '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
Invoke-RestMethod -Uri 'http://127.0.0.1:8787/mcp' -Method Post `
  -ContentType 'application/json' `
  -Headers @{Authorization='Bearer demo-finance-token'} `
  -Body $body
```

## 下一步

- 接真实 Host：[接入 AI 工作台](connect-a-host.md)
- 改语义清单：[语义契约规范](../02-architecture/semantic-contract.md)
- 生产前：[生产检查表](production-checklist.md)
- Docker：[Docker 部署](docker.md)
