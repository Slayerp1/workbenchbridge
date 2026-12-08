import sqlite3
import unittest

from workbenchbridge.audit import AuditLog

from helpers import TempProject


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = TempProject()
        self.root = self.temp.__enter__()
        self.audit = AuditLog(self.root / "audit.db")

    def tearDown(self):
        self.audit.close()
        self.temp.__exit__(None, None, None)

    def test_hash_chain_and_tamper_detection(self):
        self.audit.append({"user_id": "u1", "tool": "query_metric", "decision": "allow"})
        self.audit.append({"user_id": "u1", "tool": "search_context", "decision": "allow"})
        self.assertTrue(self.audit.verify()["valid"])

        conn = sqlite3.connect(str(self.root / "audit.db"))
        conn.execute(
            "UPDATE audit_events SET event_json = ? WHERE id = 1",
            ('{"user_id":"attacker","tool":"query_metric","decision":"allow"}',),
        )
        conn.commit()
        conn.close()
        result = self.audit.verify()
        self.assertFalse(result["valid"])
        self.assertEqual(result["broken_at"], 1)

    def _delete_event(self, event_id):
        conn = sqlite3.connect(str(self.root / "audit.db"))
        conn.execute("DELETE FROM audit_events WHERE id = ?", (event_id,))
        conn.commit()
        conn.close()

    def _append_events(self, count):
        for index in range(count):
            self.audit.append({"user_id": "u1", "tool": f"tool_{index}", "decision": "allow"})
        self.assertTrue(self.audit.verify()["valid"])

    def test_deleted_middle_event_breaks_the_chain(self):
        self._append_events(4)
        self._delete_event(2)
        result = self.audit.verify()
        self.assertFalse(result["valid"])
        self.assertEqual(result["broken_at"], 3)
        self.assertEqual(result["checked"], 1)

    def test_deleted_first_event_breaks_the_chain(self):
        self._append_events(3)
        self._delete_event(1)
        result = self.audit.verify()
        self.assertFalse(result["valid"])
        self.assertEqual(result["broken_at"], 2)
        self.assertEqual(result["checked"], 0)
