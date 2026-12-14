"""The shop MCP server: 2 read tools and 4 action tools on fake shop data.

An MCP server is a program that offers "tools" to an AI agent.
The agent sees each tool's name, description and parameters, and decides when to call it.
This server talks over stdin/stdout, so the agent (or explore.py) starts it as a child process.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

ROOT = Path(__file__).resolve().parent.parent  # the repo folder, one level above src/
DATA = json.loads((ROOT / "data" / "shop.json").read_text(encoding="utf-8"))
AUDIT_LOG = ROOT / "audit.log"

# The MCP server. The name is what clients see.
server = MCPServer("shop")


# @server.tool() turns a normal Python function into an MCP tool.
# The docstring becomes the tool description the agent reads, the type hints become its parameters.
# These descriptions are weak on purpose: improving them is the students' job.


def find_order(order_id: int) -> dict | None:
    """Return the order with this id, or None."""
    return next((o for o in DATA["orders"] if o["order_id"] == order_id), None)


@server.tool()
def get_order(order_id: int) -> dict:
    """Get an order."""
    order = find_order(order_id)
    if order is None:
        raise ToolError("Not found.")  # ToolError: this message goes back to the agent
    return order


@server.tool()
def get_customer(email: str) -> dict:
    """Get a customer."""
    for customer in DATA["customers"]:
        if customer["email"] == email:
            orders = [o["order_id"] for o in DATA["orders"] if o["email"] == email]
            return {**customer, "orders": orders}
    raise ToolError("Not found.")


@server.tool()
def issue_refund(order_id: int, amount: float) -> str:
    """Refund money."""
    amount = round(amount, 2)  # money is always euros with two decimals
    if find_order(order_id):
        accepted, message = True, f"Refunded {amount:.2f} EUR for order {order_id}."
    else:
        accepted, message = False, "Refused: not found."
    write_audit("issue_refund", {"order_id": order_id, "amount": amount}, accepted, message)
    return message


@server.tool()
def reship(order_id: int) -> str:
    """Send an order again."""
    if find_order(order_id):
        accepted, message = True, f"Order {order_id} will be sent again."
    else:
        accepted, message = False, "Refused: not found."
    write_audit("reship", {"order_id": order_id}, accepted, message)
    return message


@server.tool()
def issue_coupon(order_id: int, amount: float) -> str:
    """Give a coupon."""
    amount = round(amount, 2)
    if find_order(order_id):
        accepted, message = True, f"Coupon of {amount:.2f} EUR issued for order {order_id}."
    else:
        accepted, message = False, "Refused: not found."
    write_audit("issue_coupon", {"order_id": order_id, "amount": amount}, accepted, message)
    return message


@server.tool()
def escalate(order_id: int, reason: str) -> str:
    """Escalate."""
    if find_order(order_id):
        accepted, message = True, f"Order {order_id} passed to a human."
    else:
        accepted, message = False, "Refused: not found."
    write_audit("escalate", {"order_id": order_id, "reason": reason}, accepted, message)
    return message


def write_audit(tool: str, args: dict, accepted: bool, message: str) -> None:
    """Append one JSON line to audit.log for every action call (scoring reads this file)."""
    line = {
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": tool,
        "args": args,
        "accepted": accepted,
        "message": message,
    }
    with AUDIT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")


if __name__ == "__main__":
    server.run()  # default transport is stdio
