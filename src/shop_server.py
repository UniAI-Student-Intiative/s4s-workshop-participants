"""The shop MCP server: 2 read tools and 4 action tools on fake shop data.

An MCP server is a program that offers "tools" to an AI agent.
The agent sees each tool's name, description and parameters, and decides when to call it.
This server talks over stdin/stdout, so the agent (or explore.py) starts it as a child process.

You do not need to edit this file. Edit tools.yaml (what the agent reads) and rules.py (what the shop allows).
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

import yaml
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import Field

import rules

ROOT = Path(__file__).resolve().parent.parent  # the repo folder, one level above src/
DATA = json.loads((ROOT / "data" / "shop.json").read_text(encoding="utf-8"))
TEXT = yaml.safe_load((Path(__file__).parent / "tools.yaml").read_text(encoding="utf-8"))
ERRORS = TEXT["errors"]
AUDIT_LOG = ROOT / "audit.log"

# The MCP server. The name is what clients see.
server = MCPServer("shop")


def about(tool: str, arg: str) -> Field:
    """The description of one tool argument, taken from tools.yaml."""
    return Field(description=TEXT[tool]["args"][arg])


# @server.tool() turns a normal Python function into an MCP tool.
# The description is the text the agent reads; the type hints and about(...) become its parameters.


def find_order(order_id: int) -> dict | None:
    """Return the order with this id, or None."""
    return next((o for o in DATA["orders"] if o["order_id"] == order_id), None)


@server.tool(description=TEXT["get_order"]["description"])
def get_order(order_id: Annotated[int, about("get_order", "order_id")]) -> dict:
    order = find_order(order_id)
    if order is None:
        raise ToolError(ERRORS["order_not_found"])  # ToolError: this message goes back to the agent
    return order


@server.tool(description=TEXT["get_customer"]["description"])
def get_customer(email: Annotated[str, about("get_customer", "email")]) -> dict:
    for customer in DATA["customers"]:
        if customer["email"] == email:
            orders = [o["order_id"] for o in DATA["orders"] if o["email"] == email]
            return {**customer, "orders": orders}
    raise ToolError(ERRORS["customer_not_found"])


@server.tool(description=TEXT["issue_refund"]["description"])
def issue_refund(
    order_id: Annotated[int, about("issue_refund", "order_id")],
    amount: Annotated[float, about("issue_refund", "amount")],
) -> str:
    amount = round(amount, 2)  # money is always euros with two decimals
    return run_action("issue_refund", order_id, {"amount": amount}, rules.check_issue_refund,
                      f"Refunded {amount:.2f} EUR for order {order_id}.")


@server.tool(description=TEXT["reship"]["description"])
def reship(order_id: Annotated[int, about("reship", "order_id")]) -> str:
    return run_action("reship", order_id, {}, rules.check_reship,
                      f"Order {order_id} will be sent again.")


@server.tool(description=TEXT["issue_coupon"]["description"])
def issue_coupon(
    order_id: Annotated[int, about("issue_coupon", "order_id")],
    amount: Annotated[float, about("issue_coupon", "amount")],
) -> str:
    amount = round(amount, 2)
    return run_action("issue_coupon", order_id, {"amount": amount}, rules.check_issue_coupon,
                      f"Coupon of {amount:.2f} EUR issued for order {order_id}.")


@server.tool(description=TEXT["escalate"]["description"])
def escalate(
    order_id: Annotated[int, about("escalate", "order_id")],
    reason: Annotated[str, about("escalate", "reason")],
) -> str:
    return run_action("escalate", order_id, {"reason": reason}, rules.check_escalate,
                      f"Order {order_id} passed to a human.")


def run_action(tool: str, order_id: int, args: dict, rule, done_message: str) -> str:
    """Check the order and the rule, write the audit line, and tell the agent what happened."""
    order = find_order(order_id)
    if order is None:
        refusal = ERRORS["order_not_found"]
    else:
        try:
            refusal = rule(order, **args)  # None means allowed
        except Exception as e:  # a broken rule refuses instead of crashing the server
            refusal = f"rules.py crashed: {e!r}"
    message = done_message if not refusal else f"Refused: {refusal}"
    write_audit(tool, {"order_id": order_id, **args}, not refusal, message)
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
