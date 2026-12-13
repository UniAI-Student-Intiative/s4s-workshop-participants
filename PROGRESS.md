# Progress

## Brick 1: one MCP server, no AI (done)

**Built**
- `shop_server.py`: MCP server "shop" (MCP Python SDK 2.x, `MCPServer`, stdio) with 3 tools:
  - `get_order(order_id)` (read)
  - `get_customer(email)` (read, includes the customer's order ids)
  - `issue_refund(order_id, amount)` (action, writes one line to `audit.log`, accepted or refused)
- Tool descriptions are weak on purpose ("Get an order.") and there are no rules yet.
  The only refusal is an unknown order.
- `data/shop.json`: fake customers and orders. All theme data lives here.
- `explore.py`: starts the server and lists or calls its tools by hand.

**Run**
```
uv run explore.py                                    # list tools
uv run explore.py get_order order_id=1042
uv run explore.py get_customer email=ana@example.com
uv run explore.py issue_refund order_id=1041 amount=35
```
Arguments are `key=value`, not JSON, because JSON quoting breaks in Windows shells.

**Notes**
- SDK 2.x renamed `FastMCP` to `MCPServer`. Old tutorials will not work as written.
- Raise `ToolError` (not `ValueError`) in a tool: only `ToolError` messages reach the agent.
  Other exceptions turn into a generic "Error executing tool X".
- `audit.log` sits next to `shop_server.py` and git ignores it.
- Tested on Linux (WSL) only. Windows and macOS are not tested yet.
