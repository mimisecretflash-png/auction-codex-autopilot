"""Offline standard-library tests for broker.py. No network, no credentials, no external tools.

Symlink and hardlink cases are skipped where the platform or account cannot create them
(on Windows, symlinks normally need Developer Mode or administrator rights).
"""
import importlib.util
import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

spec = importlib.util.spec_from_file_location("broker", Path(__file__).with_name("broker.py"))
broker = importlib.util.module_from_spec(spec)
# Register before executing, matching test_control.py.
sys.modules[spec.name] = broker
spec.loader.exec_module(broker)

ALLOWED = ["src/app.py", "docs/notes.txt", "a.txt"]


def snapshot(root):
    """Every entry under root: relative path -> file bytes, None for a directory, or ("link", target)."""
    found = {}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if os.path.islink(full):  # never follow: dangling links must not crash the snapshot
                found[rel] = ("link", os.readlink(full))
            elif os.path.isdir(full):
                found[rel] = None
            else:
                with open(full, "rb") as handle:
                    found[rel] = handle.read()
    return found


class BrokerTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.stage = base / "staging"
        self.stage.mkdir()
        self.outside = base / "outside"
        self.outside.mkdir()
        (self.outside / "victim.txt").write_bytes(b"outside original")
        (self.stage / "a.txt").write_bytes(b"original a")
        (self.stage / "src").mkdir()
        (self.stage / "src" / "app.py").write_bytes(b"original app")
        self.broker = broker.WriteBroker(self.stage, ALLOWED)

    def tearDown(self):
        self.tmp.cleanup()

    def make_link(self, link, target, directory=False):
        try:
            os.symlink(target, link, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks not available here: {exc}")

    def assertRejectedUnchanged(self, proposals, broker_obj=None):
        before = snapshot(self.stage)
        with self.assertRaises(broker.BrokerRejected) as ctx:
            (broker_obj or self.broker).apply(proposals)
        self.assertEqual(snapshot(self.stage), before, "rejected input must not change the staging tree")
        self.assertTrue(ctx.exception.reasons)
        return ctx.exception.reasons


class PositiveTests(BrokerTestCase):
    def test_allowlisted_writes_land_with_exact_bytes(self):
        written = self.broker.apply([("a.txt", b"new a\n"), ("src/app.py", "print('ok')\n")])
        self.assertEqual(written, ["a.txt", "src/app.py"])
        self.assertEqual((self.stage / "a.txt").read_bytes(), b"new a\n")
        self.assertEqual((self.stage / "src" / "app.py").read_bytes(), b"print('ok')\n")

    def test_missing_parent_directories_are_created_inside_root(self):
        broker_obj = broker.WriteBroker(self.stage, ["docs/notes.txt"])
        broker_obj.apply([("docs/notes.txt", "中文 ok")])
        self.assertEqual((self.stage / "docs" / "notes.txt").read_bytes(), "中文 ok".encode("utf-8"))

    def test_empty_proposal_set_is_a_no_op(self):
        before = snapshot(self.stage)
        self.assertEqual(self.broker.apply([]), [])
        self.assertEqual(snapshot(self.stage), before)

    def test_no_temp_files_remain_after_success(self):
        self.broker.apply([("a.txt", b"x")])
        self.assertFalse([name for name in snapshot(self.stage) if ".broker-" in name])


class PathNegativeTests(BrokerTestCase):
    def test_unlisted_and_near_miss_paths_are_rejected(self):
        for path in ["other.py", "A.txt", "src", "src/app.py/extra", "src/app.py.bak", "docs/notes.txt "]:
            with self.subTest(path=path):
                self.assertRejectedUnchanged([(path, b"x")])

    def test_traversal_absolute_and_separator_tricks_are_rejected(self):
        bad = [
            "../escape.txt", "src/../../escape.txt", "src/../a.txt", "./a.txt", "src//app.py",
            "src/./app.py", "src/", "/etc/passwd", "C:/x.txt", "C:a.txt", "C:\\x.txt",
            "\\\\server\\share\\a.txt", "src\\app.py", "a.txt\x00", "a\tb.txt", "", ".", "..",
        ]
        for path in bad:
            with self.subTest(path=path):
                self.assertRejectedUnchanged([(path, b"x")])

    def test_windows_name_tricks_are_rejected(self):
        for path in ["CON", "src/NUL.txt", "docs/com1.md", "a.txt.", "a.txt ", "a.txt:stream", "a:b"]:
            with self.subTest(path=path):
                self.assertRejectedUnchanged([(path, b"x")])

    def test_non_string_path_is_rejected(self):
        for path in [None, 7, b"a.txt"]:
            with self.subTest(path=path):
                self.assertRejectedUnchanged([(path, b"x")])


class BatchNegativeTests(BrokerTestCase):
    def test_duplicate_exact_path_is_rejected(self):
        reasons = self.assertRejectedUnchanged([("a.txt", b"1"), ("a.txt", b"2")])
        self.assertIn("duplicate", reasons[0][1])

    def test_case_variant_duplicate_is_rejected(self):
        broker_obj = broker.WriteBroker(self.stage, ["Notes.txt", "notes.txt"])
        reasons = self.assertRejectedUnchanged([("Notes.txt", b"1"), ("notes.txt", b"2")], broker_obj)
        self.assertIn("duplicate", " ".join(reason for _, reason in reasons))

    def test_one_invalid_item_blocks_the_whole_batch(self):
        # The valid first item must not be written when the second item is rejected.
        self.assertRejectedUnchanged([("a.txt", b"new"), ("../evil.txt", b"x")])
        self.assertRejectedUnchanged([("a.txt", b"new"), ("src/app.py", 123)])
        self.assertRejectedUnchanged([("a.txt", b"new"), ("other.py", b"x")])

    def test_malformed_proposals_are_rejected(self):
        self.assertRejectedUnchanged(["a.txt"])
        self.assertRejectedUnchanged([("a.txt",)])
        self.assertRejectedUnchanged([("a.txt", b"x", "extra")])

    def test_unsupported_or_unencodable_content_is_rejected(self):
        self.assertRejectedUnchanged([("a.txt", None)])
        self.assertRejectedUnchanged([("a.txt", 1)])
        self.assertRejectedUnchanged([("a.txt", "\ud800")])

    def test_directory_target_is_rejected(self):
        broker_obj = broker.WriteBroker(self.stage, ["src"])
        self.assertRejectedUnchanged([("src", b"x")], broker_obj)


class TrustedConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_invalid_allowlist_entries_fail_at_construction(self):
        stage = self.base / "s"
        stage.mkdir()
        for entry in ["../x", "/abs", "a\\b", "", "a/./b", "C:x"]:
            with self.subTest(entry=entry):
                with self.assertRaises(ValueError):
                    broker.WriteBroker(stage, [entry])

    def test_missing_or_non_directory_root_is_rejected(self):
        with self.assertRaises(ValueError):
            broker.WriteBroker(self.base / "missing", ["a.txt"])
        (self.base / "file.txt").write_bytes(b"x")
        with self.assertRaises(ValueError):
            broker.WriteBroker(self.base / "file.txt", ["a.txt"])


class SymlinkTests(BrokerTestCase):
    def test_allowlisted_file_that_is_a_symlink_out_of_root_is_rejected(self):
        (self.stage / "a.txt").unlink()
        self.make_link(self.stage / "a.txt", self.outside / "victim.txt")
        reasons = self.assertRejectedUnchanged([("a.txt", b"pwned")])
        self.assertIn("link", reasons[0][1])
        self.assertEqual((self.outside / "victim.txt").read_bytes(), b"outside original")

    def test_dangling_symlink_is_rejected_and_creates_nothing_outside(self):
        (self.stage / "a.txt").unlink()
        self.make_link(self.stage / "a.txt", self.outside / "new.txt")
        self.assertRejectedUnchanged([("a.txt", b"pwned")])
        self.assertFalse((self.outside / "new.txt").exists())

    def test_parent_directory_that_is_a_symlink_out_of_root_is_rejected(self):
        shutil.rmtree(self.stage / "src")
        self.make_link(self.stage / "src", self.outside, directory=True)
        reasons = self.assertRejectedUnchanged([("src/app.py", b"pwned")])
        self.assertIn("link", reasons[0][1])
        self.assertEqual(sorted(os.listdir(self.outside)), ["victim.txt"])

    def test_symlinked_staging_root_is_rejected(self):
        link_root = self.base_link_root()
        with self.assertRaises(ValueError):
            broker.WriteBroker(link_root, ALLOWED)

    def base_link_root(self):
        link_root = Path(self.tmp.name) / "stage-link"
        self.make_link(link_root, self.stage, directory=True)
        return link_root

    def test_hardlink_to_outside_file_is_rejected(self):
        (self.stage / "a.txt").unlink()
        try:
            os.link(self.outside / "victim.txt", self.stage / "a.txt")
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"hardlinks not available here: {exc}")
        reasons = self.assertRejectedUnchanged([("a.txt", b"pwned")])
        self.assertIn("hard-linked", reasons[0][1])
        self.assertEqual((self.outside / "victim.txt").read_bytes(), b"outside original")

    def test_reparse_point_flag_counts_as_link(self):
        # Windows junctions carry the reparse-point attribute; checked without needing mklink rights.
        junction = SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_file_attributes=broker.FILE_ATTRIBUTE_REPARSE_POINT)
        plain = SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_file_attributes=0)
        self.assertTrue(broker._is_link(junction))
        self.assertFalse(broker._is_link(plain))


class CommitFailureTests(BrokerTestCase):
    def test_failure_during_swap_restores_previous_state(self):
        broker_obj = broker.WriteBroker(self.stage, ["a.txt", "docs/new.txt", "src/app.py"])
        before = snapshot(self.stage)
        real_replace = os.replace
        calls = []

        def fail_second_swap(src, dst):
            calls.append(dst)
            if len(calls) == 2:
                raise OSError("injected failure during swap")
            return real_replace(src, dst)

        with mock.patch.object(broker.os, "replace", side_effect=fail_second_swap):
            with self.assertRaises(broker.BrokerCommitError) as ctx:
                broker_obj.apply([("a.txt", b"new a"), ("docs/new.txt", b"new doc"), ("src/app.py", b"new app")])
        self.assertEqual(ctx.exception.incomplete, [])
        self.assertEqual(snapshot(self.stage), before)  # a.txt restored, docs/ removed, no temp files
        self.assertEqual((self.stage / "a.txt").read_bytes(), b"original a")


@unittest.skipUnless(os.name == "posix", "permission bits are only meaningful on POSIX")
class ModePreservationTests(BrokerTestCase):
    def setUp(self):
        super().setUp()
        os.chmod(self.stage / "a.txt", 0o640)

    def test_staged_replacement_keeps_existing_mode(self):
        self.broker.apply([("a.txt", b"new a")])
        self.assertEqual((self.stage / "a.txt").read_bytes(), b"new a")
        self.assertEqual(stat.S_IMODE(os.stat(self.stage / "a.txt").st_mode), 0o640)

    def test_rollback_restores_existing_mode(self):
        broker_obj = broker.WriteBroker(self.stage, ["a.txt", "docs/new.txt"])
        real_replace = os.replace
        calls = []

        def fail_second_swap(src, dst):
            calls.append(dst)
            if len(calls) == 2:
                raise OSError("injected failure during swap")
            return real_replace(src, dst)

        with mock.patch.object(broker.os, "replace", side_effect=fail_second_swap):
            with self.assertRaises(broker.BrokerCommitError) as ctx:
                broker_obj.apply([("a.txt", b"new a"), ("docs/new.txt", b"new doc")])
        self.assertEqual(ctx.exception.incomplete, [])
        self.assertEqual((self.stage / "a.txt").read_bytes(), b"original a")
        self.assertEqual(stat.S_IMODE(os.stat(self.stage / "a.txt").st_mode), 0o640)

    def test_read_only_file_is_restored_after_later_swap_fails(self):
        os.chmod(self.stage / "a.txt", 0o444)
        broker_obj = broker.WriteBroker(self.stage, ["a.txt", "docs/new.txt"])
        before = snapshot(self.stage)
        real_replace = os.replace
        calls = []

        def fail_second_swap(src, dst):
            calls.append(dst)
            if len(calls) == 2:
                raise OSError("injected failure during swap")
            return real_replace(src, dst)

        with mock.patch.object(broker.os, "replace", side_effect=fail_second_swap):
            with self.assertRaises(broker.BrokerCommitError) as ctx:
                broker_obj.apply([("a.txt", b"new a"), ("docs/new.txt", b"new doc")])
        self.assertEqual(ctx.exception.incomplete, [])
        self.assertEqual(snapshot(self.stage), before)  # bytes restored, docs/ removed, no temp files
        self.assertEqual(stat.S_IMODE(os.stat(self.stage / "a.txt").st_mode), 0o444)


if __name__ == "__main__":
    unittest.main()
