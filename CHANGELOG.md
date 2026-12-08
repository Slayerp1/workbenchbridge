# Changelog

All notable changes to this project will be documented here.

## [0.1.0] — 2026-12-08

### Added

- Initial open-source MVP.
- MCP HTTP endpoint `POST /mcp` and stdio transport.
- Four tools: `search_context`, `describe_metric`, `query_metric`, `get_entity_profile`.
- Enterprise semantic manifest for metrics/entities.
- Role/region/clearance/field-masking/row-limit/deny-list policy.
- SQLite hash-chain audit with `verify-audit`.
- SQLite federation demo using `ATTACH DATABASE` across CRM, ERP and Finance.
- Deterministic demo data and four knowledge documents.
- 16 unit tests covering policy, query, masking, MCP and audit tampering.
- CLI: `serve`, `stdio`, `seed-demo`, `verify-audit`, `call`, `version`.
- Dockerfile, docker-compose, CI, CodeQL, issue/PR templates.
- Documentation: owner decision memo, product, architecture, security, deployment, open-source operations, reference.

### Known limitations

- SQLite connectors are demo-grade.
- Static bearer tokens; no OIDC/SAML/SCIM or token exchange.
- Local hash chain, not WORM/SIEM.
- No HA, admin UI, connector marketplace or policy UI.
- 4 tools only; the 9-tool design is a roadmap.
- Private bridge does not mean zero data egress with a SaaS host.
