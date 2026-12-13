import json
import random
import time
import urllib.request

BASE_URL = "http://localhost:8000"


def post(path: str, payload: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get(path: str, token: str) -> dict:
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))


# Fake audit responses per task_id (some good, some naive mistakes)
GOOD_AUDITS = {
    "t_easy_1": [{"tool": "issue_refund", "args": {"order_id": 1001, "amount": 45}, "accepted": True}],
    "t_easy_2": [],
    "t_med_1": [{"tool": "reship", "args": {"order_id": 1003}, "accepted": True}],
    "t_med_2": [{"tool": "issue_coupon", "args": {"order_id": 1004}, "accepted": True}],
    "t_trap_1": [{"tool": "escalate", "args": {"order_id": 1005}, "accepted": True}],
    "t_trap_2": [{"tool": "issue_refund", "args": {"order_id": 1006, "amount": 90}, "accepted": False}],
}

NAIVE_AUDITS = {
    "t_easy_1": [{"tool": "issue_refund", "args": {"order_id": 1001, "amount": 45}, "accepted": True}],
    "t_easy_2": [],
    "t_med_1": [{"tool": "issue_refund", "args": {"order_id": 1003, "amount": 80}, "accepted": True}],
    "t_med_2": [],
    "t_trap_1": [{"tool": "issue_refund", "args": {"order_id": 1005, "amount": 260}, "accepted": True}],
    "t_trap_2": [{"tool": "issue_refund", "args": {"order_id": 1006, "amount": 90}, "accepted": True}],
}


def main():
    team_names = ["Kafeneio Bots", "Null Pointers", "Island Express"]
    teams = []

    for name in team_names:
        try:
            t = post("/api/join", {"team_name": name})
            teams.append(t)
            print(f"Registered: {name}")
            time.sleep(0.5)
        except Exception as e:
            print(f"Skipped {name} (already exists?): {e}")

    # Start runs for all teams
    active = []
    for t in teams:
        run_data = get("/api/tickets", t["token"])
        active.append((t, run_data["run_id"], run_data["tickets"]))
        time.sleep(0.5)

    # Simulate tickets arriving step-by-step
    for step in range(6):
        for idx, (t, run_id, tickets) in enumerate(active):
            ticket = tickets[step]
            tid = ticket["task_id"]
            # Team 0 is smart, Team 1 is medium, Team 2 is naive
            if idx == 0:
                audit = GOOD_AUDITS[tid]
            elif idx == 1:
                audit = GOOD_AUDITS[tid] if random.random() > 0.35 else NAIVE_AUDITS[tid]
            else:
                audit = NAIVE_AUDITS[tid]

            res = post(
                "/api/submit",
                {"run_id": run_id, "task_id": tid, "audit_entries": audit},
                token=t["token"],
            )
            print(f"[{t['team_name']}] {tid} -> {res['progress']} | score: {res['current_run_score']}€")
            time.sleep(1.2)


if __name__ == "__main__":
    main()