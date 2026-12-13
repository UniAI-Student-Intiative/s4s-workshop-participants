"""The shop MCP server: 3 tools on fake shop data.

An MCP server is a program that offers "tools" to an AI agent.
The agent sees each tool's name, description and parameters, and decides when to call it.
This server talks over stdin/stdout, so the agent (or explore.py) starts it as a child process.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

HERE = Path(__file__).parent
DATA = json.loads((HERE / "data" / "shop.json").read_text(encoding="utf-8"))
AUDIT_LOG = HERE / "audit.log"

# The MCP server. The name is what clients see.
server = MCPServer("shop")


# @server.tool() turns a normal Python function into an MCP tool.
# The docstring becomes the tool description the agent reads, the type hints become its parameters.
# These descriptions are weak on purpose: improving them is the students' job.


@server.tool()
def get_order(order_id: int) -> dict:
    """Get an order."""
    for order in DATA["orders"]:
        if order["order_id"] == order_id:
            return order
    raise ToolError("Not found.")  # ToolError: this message goes back to the agent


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
    if any(o["order_id"] == order_id for o in DATA["orders"]):
        accepted, message = True, f"Refunded {amount:.2f} EUR for order {order_id}."
    else:
        accepted, message = False, "Refused: not found."
    write_audit("issue_refund", {"order_id": order_id, "amount": amount}, accepted, message)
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
