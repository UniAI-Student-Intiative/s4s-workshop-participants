# Progress

## Brick 1: one MCP server, no AI (done)

**Built**
- `shop_server.py`: MCP server "shop" (MCP Python SDK 2.x, `MCPServer`, stdio) with 6 tools:
  - `get_order(order_id)` (read)
  - `get_customer(email)` (read, includes the customer's order ids)
  - `issue_refund(order_id, amount)`, `reship(order_id)`, `issue_coupon(order_id, amount)`,
    `escalate(order_id, reason)` (actions: each writes one line to `audit.log`, accepted or refused)
- The action tools and order ids 1001-1006 are the ones the host `tasks.json` grades.
- Tool descriptions are weak on purpose ("Get an order.") and there are no rules yet.
  The only refusal is an unknown order.
- `data/shop.json`: fake customers and orders. All theme data lives here. It holds facts only
  (totals, `delivered_days_ago`, `days_late`, city), never the expected answers.
  Days are relative ("delivered_days_ago") so they keep matching the ticket texts on any date.
- `client/join.py`, `client/play.py`: keep `.team_token.json` next to themselves, so run
  everything from the repo root: `uv run client/join.py "Team Name"`, `uv run client/play.py`.
- `explore.py`: starts the server and lists or calls its tools by hand.

**Run**
```
uv run explore.py                                    # list tools
uv run explore.py get_order order_id=1002
uv run explore.py get_customer email=eleni@example.com
uv run explore.py issue_refund order_id=1001 amount=45
uv run explore.py reship order_id=1003
uv run explore.py issue_coupon order_id=1004 amount=10
uv run explore.py escalate order_id=1005 reason="refund over 200"
```
Arguments are `key=value`, not JSON, because JSON quoting breaks in Windows shells.

**Notes**
- SDK 2.x renamed `FastMCP` to `MCPServer`. Old tutorials will not work as written.
- Raise `ToolError` (not `ValueError`) in a tool: only `ToolError` messages reach the agent.
  Other exceptions turn into a generic "Error executing tool X".
- `audit.log` sits next to `shop_server.py` and git ignores it.
- Tested on Linux (WSL) only. Windows and macOS are not tested yet.
