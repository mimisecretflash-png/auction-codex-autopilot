import importlib.util
import pathlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("bridge", pathlib.Path(__file__).with_name("bridge.py"))
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "state.sqlite"
        self.db = bridge.connect(self.path)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def evidence(self, head, verdict):
        return {"head": head, "reviewer": "11-fixture", "verdict": verdict}

    def test_repair_resume_and_next(self):
        for action in ("claim", "implement"):
            bridge.advance(self.db, action)
        bridge.advance(self.db, "review", evidence=self.evidence(bridge.A, "CHANGES_REQUESTED"))
        bridge.advance(self.db, "repair")
        bridge.advance(self.db, "final_review", evidence=self.evidence(bridge.B, "PASS"))
        for action in ("merge", "handoff", "next"):
            bridge.advance(self.db, action)
        self.assertEqual(bridge.advance(self.db, "merge"), "already_recorded")
        self.assertEqual(bridge.advance(self.db, "claim", task=2), "claimed")

    def test_reject_stale_or_self_review(self):
        bridge.advance(self.db, "claim")
        bridge.advance(self.db, "implement")
        for e in (self.evidence(bridge.B, "PASS"), {"head": bridge.A, "reviewer": "03-fixture", "verdict": "PASS"}):
            with self.assertRaises(ValueError):
                bridge.advance(self.db, "review", evidence=e)
        with self.assertRaises(ValueError):
            bridge.advance(self.db, "merge")

    def test_second_failure_blocks(self):
        for action in ("claim", "implement"):
            bridge.advance(self.db, action)
        bridge.advance(self.db, "review", evidence=self.evidence(bridge.A, "CHANGES_REQUESTED"))
        bridge.advance(self.db, "repair")
        self.assertEqual(bridge.advance(self.db, "final_review", evidence=self.evidence(bridge.B, "CHANGES_REQUESTED")), "blocked")
        with self.assertRaises(ValueError):
            bridge.advance(self.db, "merge")

    def test_crash_leaves_intent(self):
        with self.assertRaises(RuntimeError):
            bridge.advance(self.db, "claim", crash=True)
        self.db.close()
        self.db = bridge.connect(self.path)
        with self.assertRaisesRegex(ValueError, "unresolved"):
            bridge.advance(self.db, "claim")


if __name__ == "__main__":
    unittest.main()
