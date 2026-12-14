"""Shop rules. The server checks these before every action.

Each function gets the order (a dict, as get_order returns it) and the call's arguments.
  return None           -> the action goes ahead
  return "some reason"  -> the action is refused; the agent is told "Refused: some reason"
Every call ends up in audit.log, accepted or refused.
"""


def check_issue_refund(order: dict, amount: float) -> str | None:
    return None


def check_reship(order: dict) -> str | None:
    return None


def check_issue_coupon(order: dict, amount: float) -> str | None:
    return None


def check_escalate(order: dict, reason: str) -> str | None:
    return None
