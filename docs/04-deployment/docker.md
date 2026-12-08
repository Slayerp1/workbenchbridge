---
title: "Docker 部署"
parent: "04 部署"
nav_order: 3
---

# Docker 部署

> 适合本地演示、内网试点、私有化 PoC。生产还需 TLS、身份、审计、密钥、监控。

## 构建

```bash
docker build -t workbenchbridge:0.1.0 .
```

Dockerfile：

- `python:3.13-slim`
- `pip install .`
- 复制 `config/` 和 `examples/`
- 暴露 `8787`
- 健康检查 `/health`

## 运行

先在宿主机生成演示数据（数据写入 `examples/demo/data/`，容器只读挂载）：

```bash
python -m workbenchbridge seed-demo
```

然后启动容器：

```bash
docker run --rm -p 8787:8787 \
  -v "$PWD/config:/app/config:ro" \
  -v "$PWD/examples:/app/examples:ro" \
  -v "$PWD/runtime:/app/runtime" \
  workbenchbridge:0.1.0
```

Windows PowerShell：

```powershell
python -m workbenchbridge seed-demo
docker run --rm -p 8787:8787 `
  -v "${PWD}\config:/app/config:ro" `
  -v "${PWD}\examples:/app/examples:ro" `
  -v "${PWD}\runtime:/app/runtime" `
  workbenchbridge:0.1.0
```

## docker compose

先确认宿主机已有演示数据，再启动：

```bash
python -m workbenchbridge seed-demo
docker compose up --build
```

`docker-compose.yml` 已提供：

- 端口 `8787`
- 配置/演示数据只读挂载
- `runtime/` 持久化审计
- `WORKBENCHBRIDGE_TOKEN` 环境变量示例

容器内不写演示数据；要重建演示数据，先在宿主机执行 `seed-demo`。

## 健康检查

```bash
curl http://127.0.0.1:8787/health
```

## 配置

容器内路径：

- `/app/config/config.json`
- `/app/config/manifest.json`
- `/app/config/policy.json`
- `/app/config/users.json`
- `/app/examples/demo/data/*.db`
- `/app/runtime/audit.db`

`config.json` 的相对路径是相对 `config/` 目录：

- `../examples/demo/data/crm.db`
- `../runtime/audit.db`

## 生产建议

- 不要用 `demo-*` token。
- 不要暴露 `admin_token`。
- 前面加 TLS/API 网关。
- 连接器用只读凭据/KMS。
- `runtime/` 放持久卷 + 备份；审计另接 SIEM/WORM。
- 限制容器出站（只允许源系统）。
- 加资源限制/健康检查/重启策略。
- 镜像签名/SBOM/漏洞扫描。

## 限制

- MVP 是单进程 SQLite；不适合高并发/HA。
- 容器内没有 OIDC/SAML。
- Dockerfile 以演示为主，不是生产加固镜像。
