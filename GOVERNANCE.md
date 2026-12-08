# Governance

## Current stage

WorkbenchBridge is an early-stage project founded and owned by **Forrest Yue**. It is not a foundation-governed project yet. The goal is to keep the open core healthy; commercial add-ons and services, when offered, are separate from the open core.

## Roles

| Role | Who | Responsibilities |
| --- | --- | --- |
| Project owner | Forrest Yue | Final decision on direction, license, trademark, commercial boundary, security response |
| Maintainers | See [MAINTAINERS.md](MAINTAINERS.md) | Triage, review, release, docs, security, community |
| Contributors | Anyone | Issues, PRs, connectors, docs, translations, tests |
| Commercial partners | Contracted separately | OEM/white-label and enterprise services, when offered |

## Decision making

- **Lazy consensus**: a PR/issue can proceed if no maintainer objects within a reasonable review window.
- **Maintainer decision**: routine technical decisions are made by maintainers.
- **Owner decision**: license, trademark, commercial boundary, security disclosure, governance changes, and anything that affects the project's neutrality.
- **Public roadmap**: direction is discussed in GitHub Discussions and reflected in [ROADMAP.md](ROADMAP.md). Commercial modules may have a separate roadmap.

## Open-core boundary

- Open core: MCP, manifest, policy, audit, basic connectors, docs, tests, Docker.
- Some enterprise-specific capabilities and services may be developed separately; the open core remains Apache-2.0 and genuinely usable.

The boundary is not a moat against users. The open core must remain genuinely useful. See [LICENSING.md](LICENSING.md).

## Contributions

- DCO sign-off (`git commit -s`); no CLA required for the open core.
- Contributions are accepted under Apache-2.0.
- Commercial modules may require a separate agreement.

## Trademark

The WorkbenchBridge and 智台桥 names and logos are project trademarks. Apache-2.0 does not grant trademark rights. See [TRADEMARK.md](TRADEMARK.md).

## Neutrality

The open core must not privilege a specific AI workbench vendor. Host-specific code belongs in examples/connectors, not in the core protocol path. A commercial OEM agreement must not force the open project to favor one vendor.

## Security

Security reports are private. See [SECURITY.md](SECURITY.md). The project owner has final authority on disclosure.

## Changes to this document

Changes require a public PR/discussion and owner approval. Material changes should be recorded in [CHANGELOG.md](CHANGELOG.md).
