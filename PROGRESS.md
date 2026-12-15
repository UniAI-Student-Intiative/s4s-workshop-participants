# Progress

## Folder layout
```
src/              all Python code
  shop_server.py  MCP server
  tools.yaml      text the agent reads (students edit)
  rules.py        checks before every action (students edit)
  explore.py      call the server by hand
  client/         join.py and play.py, which talk to the host server
data/             fake shop data
```
`agent.py` (brick 2) stays in the repo root: the host contract is `uv run agent.py "<ticket>"`.

## Brick 1: one MCP server, no AI (done)

**Built**
- `src/shop_server.py`: MCP server "shop" (MCP Python SDK 2.x, `MCPServer`, stdio) with 6 tools:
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
- `src/client/join.py`, `src/client/play.py`: keep `.team_token.json` next to themselves, so run
  everything from the repo root: `uv run src/client/join.py "Team Name"`, `uv run src/client/play.py`.
- `src/explore.py`: starts the server and lists or calls its tools by hand.

**Run**
```
uv run src/explore.py                                    # list tools
uv run src/explore.py get_order order_id=1002
uv run src/explore.py get_customer email=eleni@example.com
uv run src/explore.py issue_refund order_id=1001 amount=45
uv run src/explore.py reship order_id=1003
uv run src/explore.py issue_coupon order_id=1004 amount=10
uv run src/explore.py escalate order_id=1005 reason="refund over 200"
```
Arguments are `key=value`, not JSON, because JSON quoting breaks in Windows shells.

**Notes**
- SDK 2.x renamed `FastMCP` to `MCPServer`. Old tutorials will not work as written.
- Raise `ToolError` (not `ValueError`) in a tool: only `ToolError` messages reach the agent.
  Other exceptions turn into a generic "Error executing tool X".
- `audit.log` sits in the repo root and git ignores it.
- Tested on Linux (WSL) only. Windows and macOS are not tested yet.

## Brick 4: rules and editable tool text (server side done, agent check pending)

**Built**
- `src/tools.yaml`: every tool description, every argument description, and the error messages
  (`order_not_found`, `customer_not_found`). Still weak on purpose; argument descriptions start empty.
- `src/rules.py`: one empty `check_<tool>(order, ...)` per action tool. Return `None` to allow,
  or a reason text to refuse. The agent gets `"Refused: <reason>"` and audit.log gets `accepted: false`.
- `src/shop_server.py`: reads `tools.yaml` at start (argument text goes in through `Annotated[..., Field(description=...)]`),
  and every action goes through `run_action`: unknown order -> rule -> audit line. A rule that crashes
  refuses the action with `"rules.py crashed: ..."` instead of killing the server.
- `src/explore.py` now also prints argument descriptions.
- New dependency: `pyyaml`.

**Run**
```
uv run src/explore.py                                  # shows the text from tools.yaml
uv run src/explore.py issue_refund order_id=1001 amount=100
```
Edit `src/tools.yaml` or `src/rules.py`, save, run again. No restart needed: each run starts a fresh server.

**Checked** (with explore.py, by editing only those two files, then restoring them)
- A new description, argument text and error message show up in the tool list and in errors.
- A rule `amount > order["total"]` refuses a 100 EUR refund on a 45 EUR order and allows 20 EUR. Both are logged.
- A crashing rule is logged as refused with the Python error.

**Still open**
- "Done when" needs the agent: check that editing only `tools.yaml` or `rules.py` changes what the
  agent does, once `agent.py` exists. The agent must pass tool and argument descriptions through unchanged.
- The real rules belong to brick 5 (policy card). In brick 4 the rule functions stay empty.
