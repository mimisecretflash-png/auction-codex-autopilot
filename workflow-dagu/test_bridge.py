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
        self.db = bridge.connect(pathlib.Path(self.tmp.name) / "state.sqlite")

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_resume_and_dedup(self):
        for action in ("claim", "implement", "review"):
            bridge.advance(self.db, action)
        self.assertEqual(bridge.advance(self.db, "implement"), "already_recorded")
        bridge.advance(self.db, "merge", reviewed_head="a" * 40)
        bridge.advance(self.db, "handoff")
        bridge.advance(self.db, "next")
        self.assertEqual(self.db.execute("SELECT phase FROM state WHERE id=2").fetchone()[0], "ready")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM events").fetchone()[0], 6)

    def test_gate_and_unknown_intent(self):
        with self.assertRaises(ValueError):
            bridge.advance(self.db, "merge")
        bridge.advance(self.db, "claim")
        with self.db:
            self.db.execute("INSERT INTO intents VALUES (1, 'implement', ?)", ("a" * 40,))
        with self.assertRaisesRegex(ValueError, "unresolved"):
            bridge.advance(self.db, "implement")

    def test_head_binding(self):
        for action in ("claim", "implement", "review"):
            bridge.advance(self.db, action)
        with self.assertRaises(ValueError):
            bridge.advance(self.db, "merge", reviewed_head="b" * 40)
        self.assertEqual(self.db.execute("SELECT phase FROM state WHERE id=1").fetchone()[0], "reviewed")


if __name__ == "__main__":
    unittest.main()
