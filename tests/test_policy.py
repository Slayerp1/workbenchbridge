import unittest

from workbenchbridge.manifest import Manifest
from workbenchbridge.policy import AuthError, Policy

from helpers import PROJECT_ROOT


class PolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = Policy.load(
            PROJECT_ROOT / "config" / "policy.json",
            PROJECT_ROOT / "config" / "users.json",
        )
        cls.manifest = Manifest.load(PROJECT_ROOT / "config" / "manifest.json")
        cls.metric = cls.manifest.metric("net_revenue")

    def test_unknown_token_is_rejected(self):
        with self.assertRaises(AuthError):
            self.policy.authenticate("not-a-token")

    def test_sales_is_limited_to_east(self):
        user = self.policy.authenticate("demo-sales-token")
        decision = self.policy.can_access_metric(user, "net_revenue", self.metric)
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.regions, ("east",))
        self.assertEqual(decision.mask_fields, ("email", "phone"))

    def test_intern_is_denied_metric(self):
        user = self.policy.authenticate("demo-intern-token")
        decision = self.policy.can_access_metric(user, "net_revenue", self.metric)
        self.assertFalse(decision.allowed)
        self.assertIn("explicitly denied", decision.reason)

    def test_finance_has_all_regions(self):
        user = self.policy.authenticate("demo-finance-token")
        decision = self.policy.can_access_metric(user, "net_revenue", self.metric)
        self.assertTrue(decision.allowed)
        self.assertEqual(decision.regions, ("*",))

    def test_mask_row(self):
        row = {"email": "a@example.com", "phone": "123", "name": "A"}
        masked = self.policy.mask_row(row, ("email", "phone"))
        self.assertEqual(masked["email"], "***")
        self.assertEqual(masked["phone"], "***")
        self.assertEqual(masked["name"], "A")
