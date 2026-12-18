"""Real Dagu routing checks for the offline fixture. Set DAGU_BIN to run."""
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
DAGU = os.environ.get("DAGU_BIN") or shutil.which("dagu")


class DaguRoutingTests(unittest.TestCase):
    def test_routes(self):
        self.assertTrue(DAGU, "Dagu executable is required for routing acceptance")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = root / "workflow-dagu"
            fixture.mkdir()
            for name in ("pipeline.yaml", "bridge.py"):
                shutil.copy2(ROOT / name, fixture / name)
            env = dict(os.environ, DAGU_HOME=str(root / "dagu-home"))
            for scenario, expected_exit in (("pass", 0), ("repair", 0), ("fail", 1)):
                with self.subTest(scenario=scenario):
                    run = subprocess.run([DAGU, "start", str(fixture / "pipeline.yaml"),
                                          "--", "SCENARIO=" + scenario],
                                         cwd=root, env=env, capture_output=True, timeout=120)
                    output = (run.stdout + run.stderr).decode("utf-8", errors="replace")
                    self.assertEqual(run.returncode == 0, expected_exit == 0, output)
                    with closing(sqlite3.connect(fixture / ".state" / (scenario + "-v3.sqlite"))) as db:
                        events = {r[0] for r in db.execute("SELECT action FROM events WHERE task=1")}
                        phase = db.execute("SELECT phase FROM tasks WHERE id=1").fetchone()[0]
                        next_task = db.execute("SELECT phase FROM tasks WHERE id=2").fetchone()
                    self.assertEqual("repair" in events, scenario != "pass", output)
                    self.assertEqual("merge" in events, scenario != "fail", output)
                    self.assertEqual(phase, "blocked" if scenario == "fail" else "done", output)
                    self.assertEqual(next_task, None if scenario == "fail" else ("claimed",), output)
                    print(f"Dagu scenario={scenario} exit={run.returncode} phase={phase} events={sorted(events)} next={next_task}")


if __name__ == "__main__":
    unittest.main()
