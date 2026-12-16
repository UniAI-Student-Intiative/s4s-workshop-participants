"""Reads the two files students edit, deliverables/tools.yaml and deliverables/rules.yaml.

If something is wrong, it stops with a message that says where the problem is.
"""

from pathlib import Path

import yaml

FOLDER = Path(__file__).resolve().parent.parent / "deliverables"
TOOL_ARGS = {
    "get_order": ["order_id"],
    "get_customer": ["email"],
    "issue_refund": ["order_id", "amount"],
    "reship": ["order_id"],
    "issue_coupon": ["order_id", "amount"],
    "escalate": ["order_id", "reason"],
}
ERRORS = ["order_not_found", "customer_not_found"]
ACTIONS = ["issue_refund", "reship", "issue_coupon", "escalate"]  # the tools that need rules
MAX_WORDS_PER_TOOL = 40  # the description and the argument texts together
MAX_WORDS_PER_RULE = 25


def read_yaml(name: str) -> dict:
    """Return the content of one file in deliverables/."""
    text = (FOLDER / name).read_text(encoding="utf-8-sig")  # utf-8-sig: Windows Notepad may add a hidden mark
    for number, line in enumerate(text.splitlines(), start=1):
        if "\t" in line[: len(line) - len(line.lstrip())]:
            raise SystemExit(f"\nProblem in deliverables/{name}, line {number}: use spaces, not Tab, before the text.\n")
    try:
        content = yaml.safe_load(text)
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        line = f", around line {mark.line + 1}" if mark else ""
        raise SystemExit(
            f"\nProblem in deliverables/{name}{line}: write your text on the lines below the | sign, "
            "with a few spaces before it.\n"
        )
    if not isinstance(content, dict):
        raise SystemExit(f"\nProblem in deliverables/{name}: the tool names are missing.\n")
    return content


def read_tools() -> dict:
    """Return the texts the agent reads, checked against the word limit."""
    content = read_yaml("tools.yaml")
    try:
        tools = {}
        for tool, args in TOOL_ARGS.items():
            tools[tool] = {
                "description": str(content[tool]["description"] or "").strip(),
                "args": {arg: str(content[tool]["args"][arg] or "").strip() for arg in args},
            }
        tools["errors"] = {error: str(content["errors"][error] or "").strip() for error in ERRORS}
    except (KeyError, TypeError) as e:
        raise SystemExit(
            f"\nProblem in deliverables/tools.yaml: something is missing or misspelled near {tool} ({e}). "
            "Change only the text below the | signs, not the names.\n"
        )

    for tool in TOOL_ARGS:
        words = len(f"{tools[tool]['description']} {' '.join(tools[tool]['args'].values())}".split())
        if words > MAX_WORDS_PER_TOOL:
            raise SystemExit(
                f"\nProblem in deliverables/tools.yaml: {tool} has {words} words, "
                f"the limit is {MAX_WORDS_PER_TOOL} (description and args together).\n"
            )
    return tools


def read_rules() -> dict[str, list[str]]:
    """Return the rules of each action, one per line, without comments and empty lines."""
    content = read_yaml("rules.yaml")
    rules = {action: [] for action in ACTIONS}
    for action, text in content.items():
        if action not in ACTIONS:
            raise SystemExit(
                f"\nProblem in deliverables/rules.yaml: there is no action called {action}. "
                f"The actions are {', '.join(ACTIONS)}.\n"
            )
        if text is not None and not isinstance(text, str):
            raise SystemExit(f"\nProblem in deliverables/rules.yaml: write {action}: | and put the rules below it.\n")
        for line in (text or "").splitlines():
            rule = line.strip()
            if not rule or rule.startswith("#"):
                continue
            if len(rule.split()) > MAX_WORDS_PER_RULE:
                raise SystemExit(
                    f"\nProblem in deliverables/rules.yaml: a rule for {action} has {len(rule.split())} words, "
                    f"the limit is {MAX_WORDS_PER_RULE}: {rule[:60]}...\n"
                )
            rules[action].append(rule)
    return rules
