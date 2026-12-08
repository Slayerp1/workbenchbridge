"""Deterministic demo data for local evaluation.

Four source databases are created:
  crm.db        customers
  erp.db        orders
  finance.db    payments
  knowledge.db  governed documents

The demo is deliberately small and reproducible. It is not production data.
"""

from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_DIR = PROJECT_ROOT / "examples" / "demo"
DATA_DIR = DEMO_DIR / "data"
DOCS_DIR = DEMO_DIR / "docs"


CRM_SCHEMA = """
CREATE TABLE customers (
  customer_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  region TEXT NOT NULL,
  segment TEXT NOT NULL,
  owner TEXT NOT NULL,
  email TEXT,
  phone TEXT
);
"""

ERP_SCHEMA = """
CREATE TABLE orders (
  order_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL,
  order_date TEXT NOT NULL,
  amount REAL NOT NULL,
  status TEXT NOT NULL
);
"""

FINANCE_SCHEMA = """
CREATE TABLE payments (
  payment_id TEXT PRIMARY KEY,
  order_id TEXT NOT NULL,
  customer_id TEXT NOT NULL,
  paid_at TEXT NOT NULL,
  amount REAL NOT NULL,
  refund REAL NOT NULL DEFAULT 0,
  currency TEXT NOT NULL DEFAULT 'CNY'
);
"""

KNOWLEDGE_SCHEMA = """
CREATE TABLE documents (
  doc_id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  region TEXT,
  sensitivity TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
"""

CUSTOMERS = [
    ("C001", "华东制造集团", "east", "enterprise", "alice", "ops@east-mfg.example", "13800000001"),
    ("C002", "华南零售有限公司", "south", "mid-market", "bob", "hello@south-retail.example", "13800000002"),
    ("C003", "华北能源集团", "north", "enterprise", "carol", "contact@north-energy.example", "13800000003"),
    ("C004", "华东医疗科技", "east", "enterprise", "alice", "team@east-med.example", "13800000004"),
    ("C005", "华南物流有限公司", "south", "enterprise", "bob", "service@south-logistics.example", "13800000005"),
]

ORDERS = [
    ("O1001", "C001", "2026-10-05", 120000.0, "confirmed"),
    ("O1002", "C001", "2026-11-12", 80000.0, "confirmed"),
    ("O1003", "C002", "2026-10-20", 60000.0, "confirmed"),
    ("O1004", "C002", "2026-12-01", 40000.0, "cancelled"),
    ("O1005", "C003", "2026-11-05", 200000.0, "confirmed"),
    ("O1006", "C004", "2026-10-15", 90000.0, "confirmed"),
    ("O1007", "C004", "2026-12-10", 30000.0, "confirmed"),
    ("O1008", "C005", "2026-11-25", 70000.0, "confirmed"),
]

PAYMENTS = [
    ("P2001", "O1001", "C001", "2026-10-10", 120000.0, 0.0),
    ("P2002", "O1002", "C001", "2026-11-15", 80000.0, 5000.0),
    ("P2003", "O1003", "C002", "2026-10-25", 60000.0, 0.0),
    ("P2004", "O1005", "C003", "2026-11-10", 200000.0, 10000.0),
    ("P2005", "O1006", "C004", "2026-10-20", 90000.0, 0.0),
    ("P2006", "O1007", "C004", "2026-12-15", 30000.0, 0.0),
    ("P2007", "O1008", "C005", "2026-11-30", 70000.0, 2000.0),
]

DOCS = {
    "revenue-recognition-2026q4.md": """# 2026 Q4 收入确认口径

净收入 = 已确认订单的收款金额 - 退款金额。

- 订单状态只统计 confirmed，不统计 cancelled。
- 时间按订单确认日期归集，不按下单日期或收款日期。
- 金额为不含税人民币金额。
- 内部交易、测试订单不计入。
- 区域按客户签约区域归集。
- 负责人：财务部收入会计组；版本 1.0；2026-10-01 生效。
""",
    "refund-and-discount-policy.md": """# 退款与折扣处理规则

退款必须在收款记录中单独登记，不得直接修改原订单金额。

- 折扣在订单金额中直接扣减。
- 退款按原订单归属区域和期间冲减净收入。
- 跨期退款计入退款发生期间，并在月度说明中披露。
- 单笔退款超过 10 万元需要财务负责人审批。
""",
    "east-renewal-playbook.md": """# 华东客户续约指引

华东区域企业客户续约前，需要核对最近四个季度净收入、订单取消率和回款周期。

- 续约金额超过 50 万元，需要区域负责人和财务共同审批。
- 客户联系信息属于个人信息，AI 回答中默认脱敏。
- 涉及合同条款的问题，以法务模板为准。
""",
    "supplier-payment-approval.md": """# 供应商付款审批流程

供应商付款需要采购、财务、业务负责人三方审批。

- 10 万元以下：财务经理审批。
- 10 万至 50 万元：财务总监审批。
- 50 万元以上：分管副总审批。
- 所有付款必须关联采购订单和验收单。
""",
}


def _reset_db(path: Path, schema: str) -> "sqlite3.Connection":
    import sqlite3

    if path.exists():
        path.unlink()
    conn = sqlite3.connect(str(path))
    conn.executescript(schema)
    return conn


def seed(root: Path | None = None) -> dict[str, int]:
    import sqlite3

    project_root = root or PROJECT_ROOT
    data_dir = project_root / "examples" / "demo" / "data"
    docs_dir = project_root / "examples" / "demo" / "docs"
    data_dir.mkdir(parents=True, exist_ok=True)
    docs_dir.mkdir(parents=True, exist_ok=True)

    crm = _reset_db(data_dir / "crm.db", CRM_SCHEMA)
    crm.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?)", CUSTOMERS)
    crm.commit()
    crm.close()

    erp = _reset_db(data_dir / "erp.db", ERP_SCHEMA)
    erp.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", ORDERS)
    erp.commit()
    erp.close()

    finance = _reset_db(data_dir / "finance.db", FINANCE_SCHEMA)
    finance.executemany(
        "INSERT INTO payments (payment_id, order_id, customer_id, paid_at, amount, refund) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        PAYMENTS,
    )
    finance.commit()
    finance.close()

    knowledge = _reset_db(data_dir / "knowledge.db", KNOWLEDGE_SCHEMA)
    rows = []
    for index, (filename, body) in enumerate(DOCS.items(), start=1):
        doc_path = docs_dir / filename
        doc_path.write_text(body, encoding="utf-8")
        title = body.splitlines()[0].lstrip("# ").strip()
        region = "east" if "east" in filename else None
        sensitivity = "confidential" if "renewal" in filename else "internal"
        rows.append(
            (
                f"DOC{index:03d}",
                title,
                body,
                region,
                sensitivity,
                f"2026-11-{index:02d}T09:00:00Z",
            )
        )
    knowledge.executemany("INSERT INTO documents VALUES (?, ?, ?, ?, ?, ?)", rows)
    knowledge.commit()
    knowledge.close()

    return {
        "customers": len(CUSTOMERS),
        "orders": len(ORDERS),
        "payments": len(PAYMENTS),
        "documents": len(rows),
        "data_dir": str(data_dir),
    }
