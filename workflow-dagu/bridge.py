"""Isolated scheduler contract fixture. This program cannot access GitHub or Slack."""
import argparse
import json
import pathlib
import sqlite3


def connect(path):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, phase TEXT NOT NULL, head TEXT NOT NULL, attempts INTEGER NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS events (task INTEGER NOT NULL, action TEXT NOT NULL, head TEXT NOT NULL, PRIMARY KEY(task, action, head))")
    db.execute("CREATE TABLE IF NOT EXISTS intents (task INTEGER NOT NULL, action TEXT NOT NULL, head TEXT NOT NULL, PRIMARY KEY(task, action, head))")
    db.execute("INSERT OR IGNORE INTO state VALUES (1, 'ready', ?, 0)", ("a" * 40,))
    db.commit()
    return db


def advance(db, action, task=1, reviewed_head=None):
    # All effects here are local fixtures. No remote operation is performed.
    transitions = {
        "claim": ("ready", "claimed"),
        "implement": ("claimed", "implemented"),
        "review": ("implemented", "reviewed"),
        "merge": ("reviewed", "merged"),
        "handoff": ("merged", "handed_off"),
        "next": ("handed_off", "done"),
    }
    if action not in transitions:
        raise ValueError("unknown action")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT phase, head, attempts FROM state WHERE id=?", (task,)).fetchone()
        if row is None:
            raise ValueError("task not found")
        phase, head, attempts = row
        key = (task, action, head)
        if db.execute("SELECT 1 FROM events WHERE task=? AND action=? AND head=?", key).fetchone():
            return "already_recorded"
        if db.execute("SELECT 1 FROM intents WHERE task=? AND action=? AND head=?", key).fetchone():
            raise ValueError("unresolved intent requires reconciliation")
        before, after = transitions[action]
        if phase != before:
            raise ValueError(f"{action} requires {before}, got {phase}")
        if action == "merge" and reviewed_head != head:
            raise ValueError("review must match current head")
        db.execute("INSERT INTO intents VALUES (?, ?, ?)", key)
        db.execute("UPDATE state SET phase=?, attempts=? WHERE id=?", (after, attempts + int(action == "implement"), task))
        db.execute("INSERT INTO events VALUES (?, ?, ?)", key)
        db.execute("DELETE FROM intents WHERE task=? AND action=? AND head=?", key)
        if action == "next":
            db.execute("INSERT OR IGNORE INTO state VALUES (?, 'ready', ?, 0)", (task + 1, "b" * 40))
    return after


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["claim", "implement", "review", "merge", "handoff", "next"])
    parser.add_argument("--state", default="workflow-dagu/.state/fixture.sqlite")
    parser.add_argument("--task", type=int, default=1)
    args = parser.parse_args()
    db = connect(args.state)
    try:
        # Fixture review is a fixed test input, never a real approval.
        print(json.dumps({"fixture": True, "result": advance(db, args.action, args.task, "a" * 40)}))
    finally:
        db.close()


if __name__ == "__main__":
    main()
