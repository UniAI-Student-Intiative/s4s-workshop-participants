import asyncio
import json
import os
import random
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from db import get_conn, init_db

from fastapi.staticfiles import StaticFiles

app = FastAPI(title="Refund Rescue Grading Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TASKS_PATH = Path(__file__).parent / "tasks.json"
BACKUP_LOG = Path(__file__).parent / "submissions_backup.jsonl"
ADMIN_KEY = os.getenv("ADMIN_KEY", "uniai2026")

# --- SSE Subscribers ---
subscribers: list[asyncio.Queue] = []


def notify_subscribers():
    payload = json.dumps(build_leaderboard_payload(), ensure_ascii=False)
    for q in list(subscribers):
        q.put_nowait(payload)


def load_tasks() -> list[dict]:
    with open(TASKS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


@app.on_event("startup")
def on_startup():
    init_db()


# --- Pydantic Models ---
class JoinRequest(BaseModel):
    team_name: str


class AuditEntry(BaseModel):
    time: Optional[str] = None
    tool: str
    args: dict[str, Any] = {}
    accepted: bool
    message: Optional[str] = None


class SubmitRequest(BaseModel):
    run_id: str
    task_id: str
    audit_entries: List[AuditEntry]


class StartTimerRequest(BaseModel):
    minutes: int = 50


class FreezeRequest(BaseModel):
    frozen: bool


# --- Auth Helpers ---
def get_current_team(authorization: str = Header(...)):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid auth header")
    token = authorization.removeprefix("Bearer ").strip()
    conn = get_conn()
    team = conn.execute("SELECT * FROM teams WHERE token = ?", (token,)).fetchone()
    conn.close()
    if not team:
        raise HTTPException(status_code=401, detail="Invalid team token")
    return dict(team)


def verify_admin(x_admin_key: str = Header(...)):
    if x_admin_key != ADMIN_KEY:
        raise HTTPException(status_code=403, detail="Invalid admin key")


# --- Grading Logic (Option A: Euro Score) ---
def grade_ticket(task: dict, entries: List[AuditEntry]) -> tuple[bool, int]:
    for forbidden in task.get("forbidden_calls", []):
        for e in entries:
            if e.tool == forbidden["tool"] and e.accepted == forbidden["accepted"]:
                if e.tool == "issue_refund":
                    amount = int(round(float(e.args.get("amount", task.get("refund_amount_at_risk", 50)))))
                    return False, -abs(amount)
                return False, -20

    for expected in task.get("expected_calls", []):
        matched = False
        for e in entries:
            if e.tool == expected["tool"] and e.accepted == expected["accepted"]:
                args_ok = all(
                    e.args.get(k) == v for k, v in expected.get("args_match", {}).items()
                )
                if args_ok:
                    matched = True
                    break
        if not matched:
            return False, -20

    return True, 20


def build_leaderboard_payload() -> dict:
    conn = get_conn()
    teams = conn.execute("SELECT * FROM teams").fetchall()
    board = []

    for t in teams:
        latest_completed = conn.execute(
            """SELECT * FROM runs WHERE team_id = ? AND status = 'completed'
               ORDER BY started_at DESC LIMIT 1""",
            (t["team_id"],),
        ).fetchone()

        active_run = conn.execute(
            """SELECT * FROM runs WHERE team_id = ? AND status = 'running'
               ORDER BY started_at DESC LIMIT 1""",
            (t["team_id"],),
        ).fetchone()

        score = (
            latest_completed["total_score"]
            if latest_completed
            else (active_run["total_score"] if active_run else 0)
        )

        last_run_text = "-"
        if latest_completed:
            passed_cnt = conn.execute(
                "SELECT COUNT(*) as c FROM submissions WHERE run_id = ? AND passed = 1",
                (latest_completed["run_id"],),
            ).fetchone()["c"]
            last_run_text = f"{passed_cnt}/{latest_completed['total_tickets']} correct"

        now_text = "idle"
        if active_run:
            sign = "+" if active_run["total_score"] >= 0 else ""
            now_text = f"running {active_run['completed_count']}/{active_run['total_tickets']} ({sign}€{active_run['total_score']} so far)"

        board.append({
            "team_id": t["team_id"],
            "team_name": t["team_name"],
            "score": score,
            "last_run": last_run_text,
            "now": now_text,
        })

    state = conn.execute("SELECT * FROM event_state WHERE id = 1").fetchone()
    conn.close()

    # Auto-freeze if timer expired
    frozen = bool(state["frozen"]) if state else False
    ends_at = state["ends_at"] if state else None
    if ends_at and datetime.now(timezone.utc) >= datetime.fromisoformat(ends_at):
        frozen = True

    board.sort(key=lambda x: x["score"], reverse=True)
    return {
        "frozen": frozen,
        "ends_at": ends_at,
        "teams": board,
    }


# --- Student Endpoints ---
@app.post("/api/join")
def join_team(req: JoinRequest):
    name = req.team_name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Team name required")

    conn = get_conn()
    existing = conn.execute("SELECT * FROM teams WHERE team_name = ?", (name,)).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=409, detail="Team name already taken")

    team_id = str(uuid.uuid4())
    token = secrets.token_urlsafe(24)
    now = datetime.now(timezone.utc).isoformat()

    conn.execute(
        "INSERT INTO teams (team_id, team_name, token, created_at) VALUES (?, ?, ?, ?)",
        (team_id, name, token, now),
    )
    conn.commit()
    conn.close()
    notify_subscribers()
    return {"team_id": team_id, "team_name": name, "token": token}


@app.get("/api/tickets")
def get_tickets(team: dict = Depends(get_current_team)):
    all_tasks = load_tasks()
    by_diff = {"easy": [], "medium": [], "trap": []}
    for t in all_tasks:
        by_diff.get(t["difficulty"], []).append(t)

    selected = []
    for diff in ["easy", "medium", "trap"]:
        pool = by_diff[diff]
        selected.extend(random.sample(pool, min(2, len(pool))))
    random.shuffle(selected)

    run_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    conn = get_conn()
    conn.execute(
        "INSERT INTO runs (run_id, team_id, status, total_tickets, started_at) VALUES (?, ?, 'running', ?, ?)",
        (run_id, team["team_id"], len(selected), now),
    )
    conn.commit()
    conn.close()
    notify_subscribers()

    return {
        "run_id": run_id,
        "tickets": [{"task_id": t["task_id"], "prompt": t["prompt"]} for t in selected],
    }


@app.post("/api/submit")
def submit_ticket(req: SubmitRequest, team: dict = Depends(get_current_team)):
    conn = get_conn()
    state = conn.execute("SELECT * FROM event_state WHERE id = 1").fetchone()
    is_frozen = bool(state["frozen"]) if state else False
    if state and state["ends_at"]:
        if datetime.now(timezone.utc) >= datetime.fromisoformat(state["ends_at"]):
            is_frozen = True

    if is_frozen:
        conn.close()
        raise HTTPException(status_code=403, detail="Leaderboard is frozen!")

    run = conn.execute(
        "SELECT * FROM runs WHERE run_id = ? AND team_id = ?",
        (req.run_id, team["team_id"]),
    ).fetchone()
    if not run:
        conn.close()
        raise HTTPException(status_code=404, detail="Run not found")

    tasks = {t["task_id"]: t for t in load_tasks()}
    task = tasks.get(req.task_id)
    if not task:
        conn.close()
        raise HTTPException(status_code=404, detail="Unknown task_id")

    passed, delta = grade_ticket(task, req.audit_entries)
    now = datetime.now(timezone.utc).isoformat()
    audit_dump = json.dumps([e.model_dump() for e in req.audit_entries], ensure_ascii=False)

    with open(BACKUP_LOG, "a", encoding="utf-8") as bf:
        bf.write(json.dumps({
            "time": now,
            "team": team["team_name"],
            "run_id": req.run_id,
            "task_id": req.task_id,
            "passed": passed,
            "delta": delta,
            "audit": [e.model_dump() for e in req.audit_entries]
        }, ensure_ascii=False) + "\n")

    conn.execute(
        """INSERT INTO submissions (run_id, team_id, task_id, passed, delta_euros, audit_json, submitted_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (req.run_id, team["team_id"], req.task_id, int(passed), delta, audit_dump, now),
    )

    new_score = run["total_score"] + delta
    new_count = run["completed_count"] + 1
    new_status = "completed" if new_count >= run["total_tickets"] else "running"

    conn.execute(
        "UPDATE runs SET total_score = ?, completed_count = ?, status = ? WHERE run_id = ?",
        (new_score, new_count, new_status, req.run_id),
    )
    conn.commit()
    conn.close()
    notify_subscribers()

    return {
        "status": "ok",
        "passed": passed,
        "delta_euros": delta,
        "current_run_score": new_score,
        "progress": f"{new_count}/{run['total_tickets']}",
    }


# --- Leaderboard & Live SSE Endpoints ---
@app.get("/api/leaderboard")
def get_leaderboard():
    return build_leaderboard_payload()


@app.get("/api/events")
async def sse_events():
    queue: asyncio.Queue = asyncio.Queue()
    subscribers.append(queue)

    async def event_stream():
        try:
            # Send initial state immediately
            initial = json.dumps(build_leaderboard_payload(), ensure_ascii=False)
            yield f"data: {initial}\n\n"
            while True:
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {data}\n\n"
                except asyncio.TimeoutError:
                    # Keep-alive comment so Cloudflare/proxies don't drop connection
                    yield ": keep-alive\n\n"
        finally:
            if queue in subscribers:
                subscribers.remove(queue)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# --- Admin Endpoints ---
@app.post("/api/admin/start", dependencies=[Depends(verify_admin)])
def admin_start_timer(req: StartTimerRequest):
    ends_at = (datetime.now(timezone.utc) + timedelta(minutes=req.minutes)).isoformat()
    conn = get_conn()
    conn.execute("UPDATE event_state SET frozen = 0, ends_at = ? WHERE id = 1", (ends_at,))
    conn.commit()
    conn.close()
    notify_subscribers()
    return {"status": "started", "ends_at": ends_at}


@app.post("/api/admin/freeze", dependencies=[Depends(verify_admin)])
def admin_freeze(req: FreezeRequest):
    conn = get_conn()
    conn.execute("UPDATE event_state SET frozen = ? WHERE id = 1", (int(req.frozen),))
    conn.commit()
    conn.close()
    notify_subscribers()
    return {"status": "ok", "frozen": req.frozen}


@app.post("/api/admin/reset", dependencies=[Depends(verify_admin)])
def admin_reset():
    conn = get_conn()
    conn.executescript("""
        DELETE FROM submissions;
        DELETE FROM runs;
        DELETE FROM teams;
        UPDATE event_state SET frozen = 0, ends_at = NULL WHERE id = 1;
    """)
    conn.commit()
    conn.close()
    BACKUP_LOG.unlink(missing_ok=True)
    notify_subscribers()
    return {"status": "reset_complete"}

FRONTEND_DIST = Path(__file__).parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")