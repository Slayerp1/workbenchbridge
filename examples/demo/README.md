# Demo data

`python -m workbenchbridge seed-demo` creates deterministic SQLite databases and four knowledge documents.

## Databases

| File | Logical name | Rows |
| --- | --- | --- |
| `data/crm.db` | `crm` | 5 customers |
| `data/erp.db` | `erp` | 8 orders |
| `data/finance.db` | `finance` | 7 payments |
| `data/knowledge.db` | `knowledge` | 4 documents |

The databases are ignored by Git (`.gitignore`). Re-run `seed-demo` to reset.

## Customers

| ID | Name | Region | Segment |
| --- | --- | --- | --- |
| C001 | 华东制造集团 | east | enterprise |
| C002 | 华南零售集团 | south | enterprise |
| C003 | 华北能源集团 | north | enterprise |
| C004 | 华东医疗集团 | east | mid-market |
| C005 | 华南物流集团 | south | mid-market |

## Expected net revenue (2026Q4)

| Region | Net revenue | Orders |
| --- | --- | --- |
| east | 315,000 | 4 |
| south | 128,000 | 2 |
| north | 190,000 | 1 |
| total | 633,000 | 7 |

## Demo tokens

| Token | Role | Scope |
| --- | --- | --- |
| `demo-sales-token` | sales | east only, PII masked |
| `demo-finance-token` | finance | all regions, unmasked |
| `demo-intern-token` | intern | east only, no net_revenue, no customer |

These are fixtures. Never use them in production.

## Knowledge documents

- `policy/revenue-recognition-2026q4.md` — internal
- `policy/refund-and-discount-rules.md` — internal
- `playbooks/east-renewal-playbook.md` — confidential
- `policy/supplier-onboarding.md` — internal

Sales can search internal docs; the confidential renewal playbook is filtered. Interns are denied internal docs because their clearance is `public`.
