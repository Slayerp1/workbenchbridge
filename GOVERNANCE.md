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

## PR review and merge policy

Review is tiered by risk, not by contributor status. The goal is to keep contribution friction low while protecting the project's trust boundary and direction.

| Tier | Scope | Decision |
| --- | --- | --- |
| **1 — Fast lane** | Docs, translations, examples, tests, connector templates, non-behavioral refactors | A maintainer checks CI, DCO and scope, then merges. No owner approval. |
| **2 — Core review** | MCP protocol/tool behavior, manifest, policy, audit core, new connectors, config schema, architecture or performance changes that keep the product goal and technical framework | Maintainer reads the diff, checks tests, security, compatibility and maintenance cost, then decides. This is the final decision for ordinary core PRs. |
| **3 — Owner confirmation** | Authentication/authorization, encryption or key management, audit-chain integrity, data boundary or egress, a new runtime dependency, external network calls or telemetry, CI secrets or release pipeline, license/trademark/commercial boundary, breaking MCP/API compatibility, irreversible migration | Do not merge without explicit owner approval. |

A contribution that stays inside the core architecture and goal — make AI workbench deployment efficient, with the enterprise keeping control — fits Tier 1 or 2. A change that alters the technical framework, product goal, trust boundary or commercial boundary is Tier 3.

This is **not** "zero-review auto-merge". It is risk-tiered review: low-risk contributions move fast; high-risk changes get one explicit human decision.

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
