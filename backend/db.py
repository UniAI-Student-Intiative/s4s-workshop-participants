import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "leaderboard.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript("""
    CREATE TABLE IF NOT EXISTS teams (
        team_id TEXT PRIMARY KEY,
        team_name TEXT UNIQUE NOT NULL,
        token TEXT UNIQUE NOT NULL,
        created_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS runs (
        run_id TEXT PRIMARY KEY,
        team_id TEXT NOT NULL,
        status TEXT NOT NULL, -- 'running' or 'completed'
        total_score INTEGER DEFAULT 0,
        completed_count INTEGER DEFAULT 0,
        total_tickets INTEGER DEFAULT 6,
        started_at TEXT NOT NULL,
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
    );

    CREATE TABLE IF NOT EXISTS submissions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        run_id TEXT NOT NULL,
        team_id TEXT NOT NULL,
        task_id TEXT NOT NULL,
        passed INTEGER NOT NULL,
        delta_euros INTEGER NOT NULL,
        audit_json TEXT NOT NULL,
        submitted_at TEXT NOT NULL,
        FOREIGN KEY (run_id) REFERENCES runs(run_id)
    );

    CREATE TABLE IF NOT EXISTS event_state (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        frozen INTEGER DEFAULT 0,
        ends_at TEXT
    );

    INSERT OR IGNORE INTO event_state (id, frozen, ends_at) VALUES (1, 0, NULL);
    """)
    conn.commit()
    conn.close()