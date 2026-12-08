# Security Policy

## Status

WorkbenchBridge 0.1 is an MVP. It is **not** production-certified and should not be used with real customer data until the [production checklist](docs/04-deployment/production-checklist.md) is satisfied.

## Reporting a vulnerability

**Do not open a public issue.**

Use GitHub's private vulnerability reporting on the repository's **Security** tab (if enabled), or contact the maintainer listed in [MAINTAINERS.md](MAINTAINERS.md) through a private channel.

Please include:

- Affected version/commit.
- Deployment mode (stdio/HTTP/Docker).
- Reproduction steps or a proof of concept.
- Impact: confidentiality, integrity, availability, or policy bypass.
- Whether customer data/tokens are involved.

Do not include real customer data, tokens, or personal information. Redact logs.

## What to expect

- Best-effort acknowledgement within 7 days for the MVP.
- A triage decision and, where possible, a fix or mitigation.
- Credit if you want it, after the fix is released.
- No formal SLA until a commercial support contract exists.

## Scope

In scope:

- MCP protocol handling, authentication, policy bypass, SQL/manifest injection.
- Audit tampering, token leakage, connector credential handling.
- Path traversal, SSRF, denial of service, unsafe deserialization.
- Docker/deployment defaults that expose the bridge.

Out of scope (for MVP):

- Vulnerabilities in third-party Hosts/workbenches.
- Misconfiguration of customer infrastructure.
- Social engineering.
- Findings that require root/admin access to the audit database (documented limitation: local hash chain is not WORM).
- “Zero data egress” claims: the bridge explicitly does not promise that with a SaaS Host.

## Security design

- [Threat model](docs/03-security/threat-model.md)
- [Policy and audit](docs/02-architecture/policy-and-audit.md)
- [Private deployment](docs/03-security/private-deployment.md)
- [Production checklist](docs/04-deployment/production-checklist.md)

## Safe defaults

- Demo tokens are fixtures; never use them in production.
- Change `admin_token`; do not expose `/admin/*` to the internet.
- Run behind TLS and an API gateway.
- Use read-only source credentials.
- Do not commit `runtime/audit.db`, `.env`, or connector credentials.
