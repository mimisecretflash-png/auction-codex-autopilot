"""Offline fixtures only. No remote clients or credentials are used."""
import argparse
import json
import os
from pathlib import Path
import sqlite3

A, B, C = "a" * 40, "b" * 40, "c" * 40
ROOT = Path(__file__).resolve().parent
SCENARIOS = ("pass", "repair", "fail")
BEFORE = {"claim": "ready", "implement": "claimed", "review": "implemented",
          "repair": "changes_requested", "final_review": "reimplemented",
          "merge": "reviewed", "handoff": "merged", "next": "handed_off"}


def connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=15)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, phase TEXT, head TEXT,
      author TEXT, failures INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE IF NOT EXISTS reviews(task INTEGER, head TEXT, role TEXT, actor TEXT,
      verdict TEXT, PRIMARY KEY(task,head,role));
    CREATE TABLE IF NOT EXISTS events(task INTEGER, action TEXT, head TEXT, result TEXT,
      PRIMARY KEY(task,action));
    CREATE TABLE IF NOT EXISTS intents(task INTEGER PRIMARY KEY, action TEXT, head TEXT, phase TEXT);
    """)
    with db:
        db.execute("INSERT OR IGNORE INTO tasks VALUES(1,'ready',?,NULL,0)", (A,))
    return db


def reconcile(db, task):
    with db:
        db.execute("BEGIN IMMEDIATE")
        intent = db.execute("SELECT action,head,phase FROM intents WHERE task=?", (task,)).fetchone()
        if not intent:
            return "no_intent"
        action, head, phase = intent
        current = db.execute("SELECT phase,head FROM tasks WHERE id=?", (task,)).fetchone()
        event = db.execute("SELECT 1 FROM events WHERE task=? AND action=?", (task, action)).fetchone()
        # Fixture effects and events commit atomically. An unchanged state with no event
        # proves the fixture operation did not commit; any other outcome stays blocked.
        if current != (phase, head) or event:
            raise ValueError("unknown outcome; keep intent blocked")
        db.execute("DELETE FROM intents WHERE task=?", (task,))
        return "safe_to_retry_fixture"


def advance(db, action, task=1, scenario="repair", crash=False):
    if scenario not in SCENARIOS or action not in BEFORE:
        raise ValueError("invalid fixture operation")
    with db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT phase,head,author,failures FROM tasks WHERE id=?", (task,)).fetchone()
        if row is None:
            raise ValueError("unknown task")
        phase, head, author, failures = row
        if db.execute("SELECT 1 FROM intents WHERE task=?", (task,)).fetchone():
            raise ValueError("unresolved intent; reconcile first")
        old = db.execute("SELECT result FROM events WHERE task=? AND action=?", (task, action)).fetchone()
        if old:
            return old[0]
        if phase != BEFORE[action]:
            raise ValueError(f"{action} cannot run from {phase}")
        if action == "merge":
            reviews = db.execute("SELECT role,actor,verdict FROM reviews WHERE task=? AND head=?", (task, head)).fetchall()
            by_role = {role: (actor, verdict) for role, actor, verdict in reviews}
            if set(by_role) != {"security", "acceptance"}:
                raise ValueError("both same-head reviews required")
            actors = [by_role[r][0] for r in ("security", "acceptance")]
            if not author or author in actors or len(set(actors)) != 2 or any(v[1] != "PASS" for v in by_role.values()):
                raise ValueError("independent passing reviews required")
        db.execute("INSERT INTO intents VALUES(?,?,?,?)", (task, action, head, phase))
    if crash:
        raise RuntimeError("injected interruption after intent")
    with db:
        db.execute("BEGIN IMMEDIATE")
        result, new_head, new_author = "", head, author
        if action in ("review", "final_review"):
            # Synthetic records for the isolated fixture, never real approvals.
            verdict = "PASS" if scenario == "pass" or (action == "final_review" and scenario == "repair") else "CHANGES_REQUESTED"
            for role, actor, decision in (("security", "10-fixture", "PASS"),
                                          ("acceptance", "11-fixture", verdict)):
                if not author or actor == author:
                    raise ValueError("reviewer must differ from implementer")
                db.execute("INSERT OR REPLACE INTO reviews VALUES(?,?,?,?,?)", (task, head, role, actor, decision))
            if verdict == "PASS":
                result = "reviewed"
            else:
                failures += 1
                result = "blocked" if failures >= 2 else "changes_requested"
        else:
            result = {"claim": "claimed", "implement": "implemented", "repair": "reimplemented",
                      "merge": "merged", "handoff": "handed_off", "next": "done"}[action]
        if action in ("implement", "repair"):
            new_author = "03-fixture"
        if action == "repair":
            new_head = B
        db.execute("UPDATE tasks SET phase=?,head=?,author=?,failures=? WHERE id=?",
                   (result, new_head, new_author, failures, task))
        db.execute("INSERT INTO events VALUES(?,?,?,?)", (task, action, head, result))
        db.execute("DELETE FROM intents WHERE task=?", (task,))
        if action == "next":
            db.execute("INSERT OR IGNORE INTO tasks VALUES(?,'ready',?,NULL,0)", (task + 1, C))
    return result


def fixture_path(scenario):
    if scenario not in SCENARIOS:
        raise ValueError("unknown fixture")
    directory = ROOT / ".state"
    path = directory / (scenario + "-v3.sqlite")
    if directory.is_symlink() or path.is_symlink() or path.resolve().parent != directory.resolve():
        raise ValueError("unsafe fixture state path")
    return path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture", action="store_true", required=True)
    parser.add_argument("--scenario", choices=SCENARIOS, default=os.environ.get("FIXTURE_SCENARIO", "repair"))
    parser.add_argument("--task", type=int, choices=(1, 2), default=1)
    parser.add_argument("action", choices=[*BEFORE, "reconcile", "check"])
    args = parser.parse_args()
    db = connect(fixture_path(args.scenario))
    try:
        if args.task == 2 and args.action != "claim":
            raise ValueError("only next fixture claim is allowed")
        if args.action == "reconcile":
            result = reconcile(db, 1)
        elif args.action == "check":
            phase = db.execute("SELECT phase FROM tasks WHERE id=1").fetchone()[0]
            if phase not in ("reviewed", "merged", "handed_off", "done"):
                raise ValueError("not reviewed")
            result = phase
        else:
            result = advance(db, args.action, task=args.task, scenario=args.scenario)
        if args.action == "review" and os.environ.get("DAGU_OUTPUT_FILE"):
            with open(os.environ["DAGU_OUTPUT_FILE"], "a", encoding="utf-8") as out:
                out.write("verdict=" + result + "\n")
        print(json.dumps({"fixture": True, "result": result}))
        if result == "blocked":
            raise SystemExit(2)
    finally:
        db.close()


if __name__ == "__main__":
    main()
