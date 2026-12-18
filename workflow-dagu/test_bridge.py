import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("bridge", Path(__file__).with_name("bridge.py"))
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "fixture.sqlite"
        self.db = bridge.connect(self.path)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def start(self, scenario):
        bridge.advance(self.db, "claim", scenario=scenario)
        bridge.advance(self.db, "implement", scenario=scenario)
        return bridge.advance(self.db, "review", scenario=scenario)

    def test_direct_and_next(self):
        self.assertEqual(self.start("pass"), "reviewed")
        for action in ("merge", "handoff", "next"):
            bridge.advance(self.db, action, scenario="pass")
        self.assertEqual(bridge.advance(self.db, "claim", task=2, scenario="pass"), "claimed")
        self.assertEqual(bridge.advance(self.db, "merge", scenario="pass"), "merged")

    def test_repair_and_recheck(self):
        self.assertEqual(self.start("repair"), "changes_requested")
        bridge.advance(self.db, "repair")
        self.assertEqual(bridge.advance(self.db, "final_review"), "reviewed")
        bridge.advance(self.db, "merge")
        self.assertEqual(self.db.execute("SELECT head FROM tasks WHERE id=1").fetchone()[0], bridge.B)

    def test_second_failure_stops(self):
        self.start("fail")
        bridge.advance(self.db, "repair", scenario="fail")
        self.assertEqual(bridge.advance(self.db, "final_review", scenario="fail"), "blocked")
        with self.assertRaises(ValueError):
            bridge.advance(self.db, "merge", scenario="fail")

    def test_security_acceptance_and_head_required(self):
        self.start("pass")
        with self.db:
            self.db.execute("UPDATE reviews SET actor='03-fixture' WHERE role='security'")
        with self.assertRaises(ValueError):
            bridge.advance(self.db, "merge", scenario="pass")
        with self.db:
            self.db.execute("UPDATE reviews SET actor='10-fixture',head=? WHERE role='security'", (bridge.B,))
        with self.assertRaises(ValueError):
            bridge.advance(self.db, "merge", scenario="pass")

    def test_old_head_reviews_cannot_merge_repaired_head(self):
        self.start("pass")
        # Simulate a new candidate while retaining only the old reviews.
        with self.db:
            self.db.execute("UPDATE tasks SET head=? WHERE id=1", (bridge.B,))
        with self.assertRaisesRegex(ValueError, "both same-head reviews required"):
            bridge.advance(self.db, "merge")

    def test_crash_reconcile_and_resume(self):
        with self.assertRaises(RuntimeError):
            bridge.advance(self.db, "claim", crash=True)
        self.db.close()
        self.db = bridge.connect(self.path)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            bridge.advance(self.db, "claim")
        self.assertEqual(bridge.reconcile(self.db, 1), "safe_to_retry_fixture")
        self.assertEqual(bridge.advance(self.db, "claim"), "claimed")

    def test_unknown_outcome_stays_blocked(self):
        with self.assertRaises(RuntimeError):
            bridge.advance(self.db, "claim", crash=True)
        with self.db:
            self.db.execute("UPDATE tasks SET head=? WHERE id=1", (bridge.B,))
        with self.assertRaisesRegex(ValueError, "unknown outcome"):
            bridge.reconcile(self.db, 1)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            bridge.advance(self.db, "claim")

    def test_cli_fixture_path_is_fixed(self):
        with self.assertRaises(ValueError):
            bridge.fixture_path("../real")
        self.assertEqual(bridge.fixture_path("pass").parent, bridge.ROOT / ".state")


if __name__ == "__main__":
    unittest.main()
