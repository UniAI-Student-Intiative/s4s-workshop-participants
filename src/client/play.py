import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from host_address import BASE_URL

# Saved by join.py next to these scripts, so it works from any folder.
TOKEN_FILE = Path(__file__).resolve().parent / ".team_token.json"
# agent.py is run from the repo root (two levels above src/client/), where audit.log is written.
REPO_ROOT = Path(__file__).resolve().parents[2]
AUDIT_LOG = REPO_ROOT / "audit.log"


def api_request(path: str, token: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Authorization": f"Bearer {token}"}
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        headers=headers,
        method="POST" if data is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="ignore")
        print(f"\nServer error ({e.code}): {err_body}")
        sys.exit(1)
    except OSError as e:  # no internet, wrong address, or the server is down
        print(f"\nCannot reach the host server at {BASE_URL}: {e}")
        sys.exit(1)


def read_audit_lines() -> list[dict]:
    if not AUDIT_LOG.exists():
        return []
    entries = []
    for line in AUDIT_LOG.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))
    return entries


def run_agent(prompt: str) -> bool:
    """Runs our Gemini agent (agent.py in the repo root) once for a single customer ticket.

    Returns False if the agent crashed. The host never passes a ticket the agent did not finish.
    """
    cmd = os.getenv("AGENT_CMD", "uv run agent.py")
    result = subprocess.run([*cmd.split(), prompt], check=False, cwd=REPO_ROOT)
    return result.returncode == 0


def main():
    if not TOKEN_FILE.exists():
        print('Not registered yet! Run: uv run src/client/join.py "Team Name"')
        sys.exit(1)

    team_data = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
    token = team_data["token"]
    print(f"Starting run for team: {team_data['team_name']}...\n")

    run_data = api_request("/api/tickets", token)
    run_id = run_data["run_id"]
    tickets = run_data["tickets"]

    for idx, ticket in enumerate(tickets, start=1):
        print(f"[{idx}/{len(tickets)}] Ticket {ticket['task_id']}: {ticket['prompt'][:60]}...")

        # Count existing audit.log lines before agent runs
        before_count = len(read_audit_lines())

        # Execute the AI agent
        agent_finished = run_agent(ticket["prompt"])
        if not agent_finished:
            print("   The agent stopped with an error, so this ticket cannot pass.")

        # Slice only the new audit entries generated during this ticket
        all_entries = read_audit_lines()
        new_entries = all_entries[before_count:]

        # Submit immediately to grading server
        res = api_request(
            "/api/submit",
            token,
            {
                "run_id": run_id,
                "task_id": ticket["task_id"],
                "audit_entries": new_entries,
                "agent_finished": agent_finished,
            },
        )
        status_icon = "PASS" if res["passed"] else "FAIL"
        print(
            f"   -> {status_icon} ({res['delta_euros']:+d}€) | Run score: {res['current_run_score']:+d}€ ({res['progress']})\n"
        )

    print("Run complete! Check the projector leaderboard.")


if __name__ == "__main__":
    main()