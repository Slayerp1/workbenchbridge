import unittest

from workbenchbridge.mcp import MCPHandler
from workbenchbridge.server import BridgeService

from helpers import TempProject, make_config


class MCPTests(unittest.TestCase):
    def setUp(self):
        self.temp = TempProject()
        self.root = self.temp.__enter__()
        self.service = BridgeService.from_config(make_config(self.root))
        self.handler = MCPHandler(self.service.registry, self.service.policy)

    def tearDown(self):
        self.service.close()
        self.temp.__exit__(None, None, None)

    def test_initialize_and_tools_list(self):
        init = self.handler.handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            },
            None,
        )
        self.assertEqual(init["result"]["serverInfo"]["name"], "workbenchbridge")

        listed = self.handler.handle(
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            "demo-finance-token",
        )
        names = [tool["name"] for tool in listed["result"]["tools"]]
        self.assertIn("query_metric", names)

    def test_tool_call_and_denial(self):
        response = self.handler.handle(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "query_metric",
                    "arguments": {
                        "metric_name": "net_revenue",
                        "filters": {"period": "2026Q4"},
                    },
                },
            },
            "demo-sales-token",
        )
        self.assertFalse(response["result"]["isError"])
        self.assertEqual(response["result"]["structuredContent"]["row_count"], 1)

        denied = self.handler.handle(
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {
                    "name": "query_metric",
                    "arguments": {"metric_name": "net_revenue"},
                },
            },
            "demo-intern-token",
        )
        self.assertTrue(denied["result"]["isError"])
        self.assertEqual(denied["result"]["structuredContent"]["code"], -32002)

    def test_unknown_token_is_error(self):
        response = self.handler.handle(
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "search_context", "arguments": {"query": "x"}},
            },
            "bad-token",
        )
        self.assertEqual(response["error"]["code"], -32001)
