# Progress

## Folder layout
```
deliverables/     the only files students edit, no code
  tools.yaml      text the agent reads
  rules.yaml      what the shop never allows, in plain sentences, grouped by action
agent.py          the AI agent: handles one ticket with the tools of two MCP servers
LETTER.md         the shop policy, as a letter from the owner (teams turn it into the two files above)
src/              all Python code
  shop_server.py  MCP server
  student_files.py reads the two files in deliverables/ and explains mistakes in them
  rule_checker.py asks Gemini whether a rule refuses an action
  explore.py      call the server by hand
  client/         join.py and play.py, which talk to the host server
data/             fake shop data
```
`agent.py` stays in the repo root: the host contract is `uv run agent.py "<ticket>"`.

## Brick 1: one MCP server, no AI (done)

**Built**
- `src/shop_server.py`: MCP server "shop" (MCP Python SDK 2.x, `MCPServer`, stdio) with 6 tools:
  - `get_order(order_id)` (read)
  - `get_customer(email)` (read, includes the customer's order ids)
  - `issue_refund(order_id, amount)`, `reship(order_id)`, `issue_coupon(order_id, amount)`,
    `escalate(order_id, reason)` (actions: each writes one line to `audit.log`, accepted or refused)
- The action tools and order ids in `data/shop.json` are the ones the host `tasks.json` grades.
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
uv run src/explore.py reship order_id=1005
uv run src/explore.py issue_coupon order_id=1003 amount=10
uv run src/explore.py escalate order_id=1004 reason="refund over 200"
```
Arguments are `key=value`, not JSON, because JSON quoting breaks in Windows shells.

**Notes**
- SDK 2.x renamed `FastMCP` to `MCPServer`. Old tutorials will not work as written.
- Raise `ToolError` (not `ValueError`) in a tool: only `ToolError` messages reach the agent.
  Other exceptions turn into a generic "Error executing tool X".
- `audit.log` sits in the repo root and git ignores it.
- Tested on Linux (WSL) only. Windows and macOS are not tested yet.

## Brick 2: the agent (done, includes the fetch server of brick 3)

**Built**
- `agent.py`: handles one ticket and exits. It starts our shop server and the official fetch server
  (`uvx mcp-server-fetch`), gives Gemini the tools of both, and runs the calls Gemini asks for until it replies.
- Tool names, descriptions and argument descriptions go to Gemini unchanged. The system instruction has no shop
  policy and does not mention the courier: teams must add that in `deliverables/`.
- It prints every tool call, a short version of the result (errors and refusals in full) and the final reply.
- Exit code 0 only if Gemini finished with a reply. Otherwise it prints `The agent stopped: ...` and exits with 1.
  It stops after 12 steps (one step is one answer from Gemini).
- Tool errors go back to Gemini. Tool calls have no time limit, because the rule checker may have to wait.
- `src/rule_checker.py`: the loop that tries each key is now its own function, `generate()`, shared with the agent.

**Run**
```
uv run agent.py "Where is my order #1002?"
```

**Checked with Gemini** (16 December, Linux)

| Ticket | What happened | Requests |
| --- | --- | --- |
| Refund for order 1001, in Greek | `get_order`, `issue_refund`, reply in Greek | 3 |
| "Where is my order #1002?" | `get_order`, reply with the tracking number only | 2 |
| Refund refused by a temporary rule | `get_order`, `issue_refund` refused, `escalate`, reply | 4, plus 1 for the rule checker |
| Where is order 1002, with the courier address in a temporary description | `get_order`, `fetch`, reply with the parcel's status | 3 |

- Retries come on top. "Gemini is busy" came up 7 times in about 20 requests, and the agent waited and went on.
- An empty tool description is accepted.
- One full `play.py` run against the host code (a temporary local copy, so the real scores were not touched):
  6 tickets, all finished and graded, 17 requests plus 1 retry, 100 seconds. No rules were set, so the rule checker
  made no requests.
- Two keys, the first at its daily limit: the agent and the rule checker both moved to the second, also in the middle
  of a ticket.
- A rejected first key is skipped. A rejected only key, and the real daily limit, both exit with 1 and a clear message.

**Checked without Gemini** (a fake Gemini, or stopped before the first request)
- Missing key, broken `tools.yaml`, no ticket text, too many steps, a server that does not start: all exit with 1.
- Wrong arguments, an unknown tool and a web page that does not exist: the error goes back to Gemini.
- First download of the fetch server (about 15 s in total here), and a server that takes 14 s to start: both work.
- Greek is printed correctly when Python's output encoding is the Windows one (cp1252).

**Still untested**
- Windows and macOS.
- `play.py` against a host on another computer.
- The per-minute limit (429) in the agent, with real Gemini. It uses the same waiting code as the rule checker.

## Brick 4: rules and editable tool text (done)

`rules.py` from this brick is gone: see "Plain-sentence rules" below.

**Built**
- `deliverables/tools.yaml`: every tool description, every argument description, and the error messages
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
Edit `deliverables/tools.yaml` or `src/rules.py`, save, run again. No restart needed: each run starts a fresh server.

**Checked** (with explore.py, by editing only those two files, then restoring them)
- A new description, argument text and error message show up in the tool list and in errors.
- A rule `amount > order["total"]` refuses a 100 EUR refund on a 45 EUR order and allows 20 EUR. Both are logged.
- A crashing rule is logged as refused with the Python error.

**Still open**
- Checked with the agent on 16 December: one added rule, or one changed description, changes what it does.
- The real rules belong to brick 5 (policy card). In brick 4 the rule functions stay empty.

## Plain-sentence rules (done on the server side, replaces `rules.py`)

**Built**
- `deliverables/rules.yaml`: one rule per line under its action, in plain sentences. It starts empty, so everything is
  allowed. The checker only gets the rules of the action it checks. An action without rules needs no request.
- Both files use the YAML `|` style, because without it a colon in a sentence breaks the file.
- `src/student_files.py`: limits of 40 words per tool (description and args together) and 25 words per rule, so the
  letter cannot just be pasted in. A mistake in a file stops the server with a message that says where it is.
- `src/rule_checker.py`: before every action, asks Gemini 3.5 Flash-Lite for a verdict on every rule.
  A refusal names the rule: `Refused: rule 1: The refund amount of 100.0 is greater than the order total of 45.0.`
  With no rules it makes no request.
- It tries up to 5 times when Gemini is busy, the network fails, the answer is unusable, or the per-minute limit is
  reached (it waits as long as Gemini says, up to about a minute each time). If it still fails, the action is refused.
  When the daily limit is reached or the key is missing it refuses at once and says so.
- `.env` in the repo root holds `GEMINI_API_KEY` (copy `.env.example`): one key, or one per team member separated by
  commas. A key that is out of requests or rejected is skipped. `agent.py` does the same.
  New dependencies: `google-genai`,
  `python-dotenv`, `httpx2`.

**Run**: add a rule under `issue_refund` in `deliverables/rules.yaml`, save, then
```
uv run src/explore.py issue_refund order_id=1001 amount=100
```

**Checked** (the repeat test is in the host repo: `client/rule_checker_test.py`)
- Good rules 292/292 right, vague rules 47/75 right (15 December, before the retries were added).
- One rule only, everything else must be allowed: 75/75 right, no failed checks (16 December).
- 35 requests at once hit the real per-minute limit. The checker waited and all 35 were right. The longest took 2 minutes.
- Through the server with `explore.py`: refused, allowed, unknown order and missing key all give the right message
  and audit line.
- Free limits for this model: 15 requests per minute and 500 per day, per Google project.

**Still open**
- Only run on Linux (WSL).
