# CLAUDE.md: S4S MCP Workshop, mcp-agent branch

## The workshop

An 80 minute hands-on workshop about MCP servers for university students, technical and non-technical, in teams of 2 or 3.

Teams get an AI agent that uses two MCP servers: one custom server we write, and one existing server (the official fetch server). The agent needs both to do its job. The custom server starts with weak tool descriptions and no rules, so the agent makes costly mistakes. Teams improve the server (descriptions, error messages, rules in plain sentences) and run their agent to see their score go up.

Current theme candidate: customer support for a small e-shop (refunds, lost packages, a courier tracking page). **The theme may change.** Until we decide it, use simple fake data and keep anything theme-specific in data files, not in code.

## This branch

This branch builds the MCP servers and the agent. Scoring, the leaderboard and student setup are built elsewhere, so do not build them here.

## Two repos

* **This repo is what students get.** It holds the MCP servers, the agent, the data, and `src/client/join.py` and `src/client/play.py` (they send results to the host).
* **A private host repo** holds the grading server, the leaderboard page and `tasks.json`. Only we run it, locally on the host laptop during the workshop.
* **Never put expected answers in this repo.** Students can read everything here. Ticket text reaches them from the host server at run time.

## Contract with the host repo

`src/client/play.py` relies on this, so keep it stable:

* `uv run agent.py "<ticket text>"` run from the repo root handles one ticket and then exits. It exits with an error code if it could not finish (crash, request limit): the host never passes such a ticket.
* The MCP server appends to `audit.log` in the repo root (format below).
* The host address is `DEFAULT_ADDRESS` in `src/client/host_address.py`. A `WORKSHOP_SERVER_URL` line in `.env` overrides it, for the backup address.

## Hard constraints

* **Free for students:** no payment. The agent is our own short Python script that calls Gemini 3.5 Flash-Lite through Google's Gemini API. Team members each create their own free Gemini API key from their own Google account (one per person), listed comma-separated in `GEMINI_API_KEY`; the next key is used when one is used up. Never commit a key.
* **Plug and play:** uv for Python. No Node.js, no admin rights (for students; the host repo may use Node).
* **Works on Windows, macOS and Linux.** Windows is the most likely to break.
* **Beginner friendly code:** students read it. Short files, plain names, comments on the MCP parts.

## How we work

* Build **brick by brick**. Build only the brick you are asked for, no extras.
* After each brick: update `PROGRESS.md` (what was built, how to run it), commit, and stop for review.
* **Verify, do not guess.** Check anything about external tools (MCP SDK, Gemini API, the fetch server, uv) against current docs or by running it.

## The bricks

1. **One MCP server, no AI.** A tiny server with 6 tools on fake data (two read, four action: the ones the host `tasks.json` expects) and `src/explore.py` to list and call the tools by hand. Every action tool writes an audit log line (format below).
   *Done when:* `uv run src/explore.py` lists the tools and every call works.

2. **Connect the agent.** A short `agent.py` (Gemini API, run with uv) uses the brick 1 server. The only tools it has are the MCP server's tools. It takes the question as a command-line argument (see the contract above). Check how many requests one task uses against the free limits.
   *Done when:* `uv run agent.py "<question>"` makes the agent call the right tool, and the audit log shows it.

3. **Add the existing MCP server.** Add the official fetch server and a small static page with information the first server does not have. Both share a key, like a join.
   *Done when:* a question that needs both servers gets answered and the agent clearly calls both.

4. **Rules and editable tool text.** Move descriptions and error messages to `deliverables/tools.yaml`. Rules are plain sentences in `deliverables/rules.yaml`, grouped by action. Students edit only these two files. Before every action, `rule_checker.py` asks Gemini whether a rule refuses it.
   *Done when:* changing only `tools.yaml` or `rules.yaml` visibly changes what the agent does.

5. **Theme and scenario.** Write the real data and the policy card here. The tasks with expected answers, including traps, go in `tasks.json` in the host repo, never here. Tool names, arguments and order IDs must match what `tasks.json` expects.
   *Done when:* we have reviewed every task and answer together.

## Audit log format

Every call to an action tool, accepted or refused, writes one JSON line to `audit.log`. Scoring is built on this elsewhere, so keep the format stable:

```json
{"time": "2027-01-20T10:15:03Z", "tool": "issue_refund", "args": {"order_id": 1042, "amount": 35.00}, "accepted": false, "message": "Refused: ..."}
```

Money is always euros with two decimals. `accepted: false` means the action did not happen.

## TODO

* At brick 5, check that every trap in `tasks.json` is caught by a rule or by a description. The rule checker sees only the rules, the order and the call's arguments. It does not see the customer's message, the courier page or history ("one refund per order"). Those stay as advice in the descriptions.
* The rule checker must never fill in gaps: it applies only what is written, so vague rules cost points. After changing its instructions or the model, run the repeat test in the host repo (`client/rule_checker_test.py`).

### Before the workshop: student setup

Students need only VS Code. They get the repo as a ZIP and install uv with one command (steps in `README.md`). The Windows steps were run on Windows 11 from a ZIP on 16 December 2026, with no Git or Python on PATH: `src/explore.py` worked and wrote to `audit.log`.

* **Decide how students get the ZIP.** The repo is private, so its GitHub ZIP link gives a 404 to students. Either make the repo public (first check the whole git history for keys and expected answers) or share the ZIP ourselves. Then put the real link in step 1 of `README.md`.
* **Do not rely on the workshop Wi-Fi.** Each laptop downloads tens of MB. Ask students to do the setup at home, and bring the ZIP on a USB stick. The ZIP alone does not replace the uv, Python and package downloads.
* **Locked-down laptops** may block PowerShell scripts or `uv.exe`. Those students share a teammate's laptop.
* **Still to test on Windows:** the rule checker with a real key, `join.py` and `play.py` against the host, and `agent.py` once it exists.
* **Still to test on macOS:** everything.
