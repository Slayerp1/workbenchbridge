import unittest

from workbenchbridge.server import BridgeService
from workbenchbridge.tools import ToolError

from helpers import TempProject, make_config


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TempProject()
        self.root = self.temp.__enter__()
        self.service = BridgeService.from_config(make_config(self.root))

    def tearDown(self):
        self.service.close()
        self.temp.__exit__(None, None, None)

    def _call(self, tool, token, args):
        user = self.service.policy.authenticate(token)
        return self.service.registry.call(tool, args, user)

    def test_cross_source_metric(self):
        result = self._call(
            "query_metric",
            "demo-finance-token",
            {"metric_name": "net_revenue", "dimensions": ["region"], "filters": {"period": "2026Q4"}},
        )
        values = {row["region"]: row["net_revenue"] for row in result["rows"]}
        self.assertEqual(values["east"], 315000.0)
        self.assertEqual(values["south"], 128000.0)
        self.assertEqual(values["north"], 190000.0)
        self.assertEqual(result["sources"], ["crm.customers", "erp.orders", "finance.payments"])

    def test_sales_only_sees_east(self):
        result = self._call(
            "query_metric",
            "demo-sales-token",
            {"metric_name": "net_revenue", "filters": {"period": "2026Q4"}},
        )
        self.assertEqual(result["row_count"], 1)
        self.assertEqual(result["rows"][0]["region"], "east")

    def test_intern_is_denied(self):
        with self.assertRaises(ToolError) as ctx:
            self._call(
                "query_metric",
                "demo-intern-token",
                {"metric_name": "net_revenue", "filters": {"period": "2026Q4"}},
            )
        self.assertEqual(ctx.exception.code, -32002)

    def test_entity_profile_is_masked_and_joins_orders(self):
        result = self._call(
            "get_entity_profile",
            "demo-sales-token",
            {"entity_type": "customer", "entity_id": "C001"},
        )
        self.assertEqual(result["profile"]["email"], "***")
        self.assertEqual(result["profile"]["phone"], "***")
        self.assertEqual(result["related"][0]["name"], "recent_orders")
        self.assertGreaterEqual(len(result["related"][0]["rows"]), 1)

    def test_entity_outside_region_is_not_found(self):
        with self.assertRaises(ToolError) as ctx:
            self._call(
                "get_entity_profile",
                "demo-sales-token",
                {"entity_type": "customer", "entity_id": "C003"},
            )
        self.assertEqual(ctx.exception.code, -32003)

    def test_search_filters_confidential_docs(self):
        result = self._call("search_context", "demo-sales-token", {"query": "续约"})
        titles = [item["title"] for item in result["items"]]
        self.assertNotIn("华东客户续约指引", titles)

    def test_audit_chain_is_valid(self):
        self._call(
            "query_metric",
            "demo-finance-token",
            {"metric_name": "net_revenue", "filters": {"period": "2026Q4"}},
        )
        self.assertTrue(self.service.audit.verify()["valid"])
