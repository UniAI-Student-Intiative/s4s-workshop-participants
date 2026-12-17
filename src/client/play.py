import http.client
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from host_address import BASE_URL

# Saved by join.py next to these scripts, so it works from any folder.
TOKEN_FILE = Path(__file__).resolve().parent / ".team_token.json"
# agent.py is run from the repo root (two levels above src/client/), where audit.log is written.
REPO_ROOT = Path(__file__).resolve().parents[2]
AUDIT_LOG = REPO_ROOT / "audit.log"
MAX_TRIES = 5  # per request to the host server, waiting 2, 4, 8 and 16 seconds in between
MAX_MESSAGE_LENGTH = 5000  # the host server refuses longer audit messages


def api_request(path: str, token: str, payload: dict | None = None) -> dict | None:
    """Send one request to the host server, and try again if the network or the server fails for a moment.

    Returns None if a repeated submission finds that an earlier try had already arrived.
    """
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
    for attempt in range(1, MAX_TRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            # 409: the host already has this ticket. After a failed try, that means the try got through.
            if e.code == 409 and attempt > 1:
                return None
            if e.code not in (502, 503, 504) or attempt == MAX_TRIES:
                err_body = e.read().decode("utf-8", errors="ignore")
                print(f"\nServer error ({e.code}): {err_body}")
                sys.exit(1)
            problem = f"server error {e.code}"
        # No internet, a wrong address, a dropped connection, or an answer that is not from our server.
        except (OSError, http.client.HTTPException, ValueError) as e:
            if attempt == MAX_TRIES:
                print(f"\nCannot reach the host server at {BASE_URL}: {e}")
                sys.exit(1)
            problem = str(e)
        wait = 2 ** attempt
        print(f"   Cannot reach the host server ({problem}). Trying again in {wait} s...")
        time.sleep(wait)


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
        for entry in new_entries:
            entry["message"] = entry["message"][:MAX_MESSAGE_LENGTH]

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
        if res is None:
            print("   -> The host already has this ticket. See the leaderboard for the score.\n")
            continue
        status_icon = "PASS" if res["passed"] else "FAIL"
        print(
            f"   -> {status_icon} ({res['delta_euros']:+d}€) | Run score: {res['current_run_score']:+d}€ ({res['progress']})\n"
        )

    print("Run complete! Check the projector leaderboard.")


if __name__ == "__main__":
    main()