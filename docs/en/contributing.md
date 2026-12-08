---
title: "Contributing"
parent: "English"
nav_order: 4
---

# Contributing

WorkbenchBridge is early-stage; small, focused contributions are most useful. You do not need to be a maintainer or sign a CLA.

## Fast path

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
python -m workbenchbridge seed-demo
python -m unittest discover -s tests -v
```

## What to send

- **Small fixes, docs, tests, connector examples**: open a PR directly.
- **Larger feature or protocol change**: open an issue/discussion first so we can agree on scope.
- **Security issue**: do not open a public issue; see [SECURITY.md](../../SECURITY.md).
- **Connector**: use the connector request template.

## PR expectations

- One concern per PR.
- Tests for behavior changes.
- Docs when public behavior/config/schema changes.
- DCO sign-off: `git commit -s`.
- Do not log tokens, customer data or PII.
- Permission checks stay server-side; no model-written SQL.

## Language

- README: English + Chinese.
- English core docs live in `docs/en/`; Chinese deep docs live in `docs/`.
- Code comments and public API examples: English.
- Translations are welcome.

## Boundary

The open core is Apache-2.0 and does not require a CLA. If a feature is mostly enterprise-specific, maintainers may suggest a separate package. See [LICENSING.md](../05-open-source/licensing.md) and the root [CONTRIBUTING.md](../../CONTRIBUTING.md).
