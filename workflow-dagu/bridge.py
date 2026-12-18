"""Offline contract fixture only. No GitHub, Slack or agent execution."""
import argparse
import json
import pathlib
import sqlite3

A, B, C = "a" * 40, "b" * 40, "c" * 40


def connect(path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS tasks (
      id INTEGER PRIMARY KEY, phase TEXT NOT NULL, head TEXT NOT NULL,
      attempts INTEGER NOT NULL, reviewer TEXT, reviewed_head TEXT);
    CREATE TABLE IF NOT EXISTS events (
      task INTEGER, action TEXT, head TEXT, PRIMARY KEY(task, action));
    CREATE TABLE IF NOT EXISTS intents (
      task INTEGER, action TEXT, head TEXT, PRIMARY KEY(task, action));
    """)
    with db:
        db.execute("INSERT OR IGNORE INTO tasks VALUES (1,'ready',?,0,NULL,NULL)", (A,))
    return db


def advance(db, action, task=1, evidence=None, crash=False):
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT phase,head,attempts,reviewer,reviewed_head FROM tasks WHERE id=?", (task,)).fetchone()
        if row is None:
            raise ValueError("unknown task")
        phase, head, attempts, reviewer, reviewed_head = row
        if db.execute("SELECT 1 FROM intents WHERE task=?", (task,)).fetchone():
            raise ValueError("unresolved intent requires reconciliation")
        if db.execute("SELECT 1 FROM events WHERE task=? AND action=?", (task, action)).fetchone():
            return "already_recorded"
        required = {
            "claim": "ready", "implement": "claimed", "review": "implemented",
            "repair": "changes_requested", "final_review": "reimplemented",
            "merge": "reviewed", "handoff": "merged", "next": "handed_off",
        }
        if action not in required or phase != required[action]:
            raise ValueError(f"{action} cannot run from {phase}")
        if action in ("review", "final_review"):
            if not evidence or evidence.get("head") != head or evidence.get("reviewer") in (None, "", "03-fixture"):
                raise ValueError("independent same-head evidence required")
            if evidence.get("verdict") not in ("PASS", "CHANGES_REQUESTED"):
                raise ValueError("invalid verdict")
        if action == "repair" and attempts >= 2:
            raise ValueError("repair limit")
        if action == "merge" and (reviewed_head != head or not reviewer):
            raise ValueError("same-head review required")
        db.execute("INSERT INTO intents VALUES (?,?,?)", (task, action, head))
    # A committed intent survives interruption; a subsequent run must reconcile it.
    if crash:
        raise RuntimeError("injected interruption after durable intent")
    with db:
        db.execute("BEGIN IMMEDIATE")
        new_head = head
        if action in ("review", "final_review"):
            reviewer = evidence["reviewer"]
            if evidence["verdict"] == "PASS":
                new_phase, reviewed_head = "reviewed", head
            else:
                new_phase = "blocked" if attempts >= 2 else "changes_requested"
                reviewed_head = None
        else:
            new_phase = {"claim": "claimed", "implement": "implemented", "repair": "reimplemented",
                         "merge": "merged", "handoff": "handed_off", "next": "done"}[action]
        if action == "implement":
            attempts = 1
        if action == "repair":
            new_head, attempts, reviewer, reviewed_head = B, attempts + 1, None, None
        db.execute("UPDATE tasks SET phase=?,head=?,attempts=?,reviewer=?,reviewed_head=? WHERE id=?",
                   (new_phase, new_head, attempts, reviewer, reviewed_head, task))
        db.execute("INSERT INTO events VALUES (?,?,?)", (task, action, head))
        db.execute("DELETE FROM intents WHERE task=? AND action=? AND head=?", (task, action, head))
        if action == "next":
            db.execute("INSERT OR IGNORE INTO tasks VALUES (?, 'ready', ?, 0, NULL, NULL)", (task + 1, C))
    return new_phase


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["claim", "implement", "review", "repair", "final_review", "merge", "handoff", "next"])
    p.add_argument("--state", default="workflow-dagu/.state/fixture-v2.sqlite")
    p.add_argument("--task", type=int, default=1)
    p.add_argument("--evidence")
    a = p.parse_args()
    evidence = json.loads(pathlib.Path(a.evidence).read_text(encoding="utf-8")) if a.evidence else None
    db = connect(a.state)
    try:
        result = advance(db, a.action, a.task, evidence)
        print(json.dumps({"fixture": True, "result": result}))
        if result in ("blocked", "changes_requested") and a.action == "final_review":
            raise SystemExit(2)
    finally:
        db.close()


if __name__ == "__main__":
    main()
