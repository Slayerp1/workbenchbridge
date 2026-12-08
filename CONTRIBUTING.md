# Contributing to WorkbenchBridge

Thanks for helping. WorkbenchBridge is an early-stage open-source project; small, focused contributions are most useful.

## Before you start

- Read [README](README.md), [docs/02-architecture/architecture-overview.md](docs/02-architecture/architecture-overview.md) and [docs/05-open-source/governance.md](docs/05-open-source/governance.md).
- Small fixes, docs, tests and connector examples: open a PR directly.
- A larger feature or protocol change: open an issue/discussion first so we can agree on scope. Not every feature belongs in the open core.
- For a security issue: **do not open a public issue**. See [SECURITY.md](SECURITY.md).
- For a connector: use the connector request template.

## Development

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
python -m workbenchbridge seed-demo
python -m unittest discover -s tests -v
```

Zero third-party runtime dependencies is a deliberate constraint. Please do not add a runtime dependency without discussing it first.

## Pull requests

- Keep the change focused; one concern per PR.
- Add or update tests for behavior changes.
- Update docs when the public behavior/config/schema changes.
- Run `python -m unittest discover -s tests -v`.
- Sign off your commits with DCO:

```bash
git commit -s -m "your message"
```

The sign-off means you have the right to submit the contribution under the project license. The open core does not require a CLA.

### Review tiers

We review by risk, so small contributions are not blocked by process:

- **Fast lane:** docs, translations, examples, tests, connector templates, non-behavioral refactors. A maintainer checks CI, DCO and scope, then merges.
- **Core review:** MCP behavior, manifest, policy, audit core, new connectors, config schema, architecture/performance changes that do not change the product goal. A maintainer reads the diff, checks tests/security/compatibility/maintenance cost, then decides.
- **Owner confirmation:** authentication/authorization, encryption, audit-chain integrity, data boundary/egress, a new runtime dependency, external network calls/telemetry, CI secrets/release pipeline, license/trademark/commercial boundary, breaking MCP/API compatibility, irreversible migration. Do not expect these to merge without an explicit owner decision.

If your change stays within the core architecture and goal — make AI workbench deployment efficient while the enterprise keeps control — it should fit the fast lane or core review. See [GOVERNANCE.md](GOVERNANCE.md) for the full policy.

## Code style

- Python 3.11+; standard library first.
- Type hints where they clarify interfaces.
- Prefer small functions and explicit error codes.
- Do not log tokens, customer data or PII.
- Do not let the model write SQL.
- Permission checks must be server-side; never rely on the client.

## What belongs in the open core

Good candidates:

- MCP protocol correctness, transports, compatibility.
- Semantic manifest, policy engine, audit chain.
- Basic connectors and connector interfaces.
- Docker, tests, docs, examples.
- Security hardening that benefits every user.

If a feature is mostly enterprise-specific (advanced identity, WORM/evidence, HA, certified connectors, compliance packs), maintainers may suggest a separate package. The core stays Apache-2.0 and does not require a CLA. The boundary is in [LICENSING.md](LICENSING.md).

## Community

- Be respectful; see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- Do not use issues for vendor promotion or support requests that belong in Discussions.
- Maintainers may close duplicates with a link to existing docs/issues.

## Docs language

- README: English + Chinese.
- English core docs live in `docs/en/`; Chinese deep docs live in `docs/` and are maintained for the China market.
- Code comments and public API examples: English.
- Translations are welcome; do not translate internal/private material into the public repo.
