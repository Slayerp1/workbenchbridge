---
title: "Security and private deployment"
parent: "English"
nav_order: 3
---

# Security and private deployment

WorkbenchBridge keeps policy, audit and connector credentials close to the enterprise. It does **not** claim "zero data egress": if a SaaS workbench asks for context, the workbench receives a context package. The bridge minimizes and governs what leaves, but it cannot make a remote host local.

## What the MVP controls

- **Server-side policy**: role, region, clearance, field masking, row limits and explicit deny lists are enforced by the bridge, not the client.
- **Read-only connectors**: source adapters are intended to use read-only credentials and push filters down.
- **Audit**: append-only SQLite hash chain; `verify-audit` detects tampering.
- **Least context**: return the fields needed for the task; mask PII where policy requires.
- **No model-written SQL**: the model asks for a governed metric/entity; the bridge builds the query.

## Private deployment options

| Mode | What stays with the enterprise | What to watch |
| --- | --- | --- |
| Local/stdio | Config, audit DB, source credentials | Host machine and local files |
| On-prem HTTP | All bridge state; source systems stay inside | Network exposure, TLS, admin token |
| DMZ | Bridge in a controlled zone; restricted source access | Egress rules, host connectivity |
| Air-gap | Bridge and sources offline; host may be outside | Context package import/export process |

## Threat model highlights

- A compromised host must not become an enterprise-wide data exporter; policy checks remain server-side.
- A stolen demo token is not an identity provider; production needs OIDC/SAML and token exchange to source ACLs.
- Audit is tamper-evident, not tamper-proof against someone with write access to the database and key material.
- SQLite is a demo store; production needs a hardened database, backup, retention and access control.
- Connector credentials must be scoped, rotated and stored outside the repository.

## Before production

Read the [production checklist](../04-deployment/production-checklist.md). At minimum: TLS, real identity, secret management, read-only source credentials, audit retention, monitoring, backup/restore and a security review.

For the full Chinese deep dive, see [security and threat model](../03-security/threat-model.md) and [private deployment](../03-security/private-deployment.md).
