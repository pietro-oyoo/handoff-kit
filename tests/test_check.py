import hashlib
import os
import unittest

from handoff_kit.check import MISSING, OBSERVED, REFERENCED, check_evidence, file_state, resolve
from handoff_kit.model import Evidence, FileItem, InputError, parse
from tests.helpers import TempDir


def ev(**kw):
    kw.setdefault("id", "E1")
    kw.setdefault("claim", "TEST_FITTIZIO_claim")
    return Evidence(**kw)


class EvidenceTest(unittest.TestCase):
    def test_file_with_matching_hash_is_observed(self):
        with TempDir() as d:
            (d / "a.txt").write_text("TEST_FITTIZIO_1\n")
            digest = hashlib.sha256(b"TEST_FITTIZIO_1\n").hexdigest()
            r = check_evidence(d, ev(kind="file", path="a.txt", sha256=digest))
        self.assertEqual((r.status, r.reason), (OBSERVED, "hash_matches"))

    def test_file_without_hash_is_observed_as_present_only(self):
        with TempDir() as d:
            (d / "a.txt").write_text("x")
            r = check_evidence(d, ev(kind="file", path="a.txt"))
        self.assertEqual((r.status, r.reason), (OBSERVED, "file_present"))

    def test_hash_mismatch_and_absent_file_are_missing(self):
        with TempDir() as d:
            (d / "a.txt").write_text("x")
            self.assertEqual(check_evidence(d, ev(kind="file", path="a.txt", sha256="0" * 64)).reason, "hash_differs")
            self.assertEqual(check_evidence(d, ev(kind="file", path="b.txt")).status, MISSING)
            os.mkdir(d / "dir")
            self.assertEqual(check_evidence(d, ev(kind="file", path="dir")).reason, "not_a_file")

    def test_output_needs_every_expected_text(self):
        with TempDir() as d:
            (d / "out.txt").write_text("TEST_FITTIZIO_OK 1\nTEST_FITTIZIO_OK 2\n")
            self.assertEqual(check_evidence(d, ev(kind="output", path="out.txt", expect=["TEST_FITTIZIO_OK 1", "TEST_FITTIZIO_OK 2"])).status, OBSERVED)
            r = check_evidence(d, ev(kind="output", path="out.txt", expect=["TEST_FITTIZIO_OK 1", "TEST_FITTIZIO_OK 3"]))
            self.assertEqual((r.status, r.detail), (MISSING, "TEST_FITTIZIO_OK 3"))

    def test_nothing_is_promoted_by_assumption(self):
        with TempDir() as d:
            (d / "out.txt").write_text("TEST_FITTIZIO\n")
            # an existing output with no expected text does not prove the claim
            r = check_evidence(d, ev(kind="output", path="out.txt", claimed="observed"))
            self.assertEqual((r.status, r.reason), (REFERENCED, "no_expected_text"))
            # an external reference stays referenced whatever the author says
            r = check_evidence(d, ev(kind="reference", source="TEST_FITTIZIO_fonte", claimed="observed"))
            self.assertEqual(r.status, REFERENCED)

    def test_outside_the_workspace_is_never_checked(self):
        with TempDir() as d:
            ws = d / "ws"
            ws.mkdir()
            (d / "secret.txt").write_text("TEST_FITTIZIO")
            os.symlink(d / "secret.txt", ws / "link.txt")
            for path in ("../secret.txt", str(d / "secret.txt"), "link.txt", "~/x", "C:\\x", "a\x00b"):
                with self.subTest(path=path):
                    r = check_evidence(ws, ev(kind="file", path=path))
                    self.assertEqual((r.status, r.reason), (REFERENCED, "outside_workspace"))
            self.assertIsNone(resolve(ws, "../secret.txt"))

    def test_file_states(self):
        with TempDir() as d:
            (d / "a.txt").write_bytes(b"abc")
            s = file_state(d, FileItem("a.txt"))
            self.assertEqual((s.state, s.size, s.sha256), ("present", 3, hashlib.sha256(b"abc").hexdigest()))
            self.assertEqual(file_state(d, FileItem("nope.txt")).state, "absent")
            self.assertEqual(file_state(d, FileItem("../x")).state, "outside")


class ModelTest(unittest.TestCase):
    BASE = {"id": "TEST_FITTIZIO-1", "revision": 1, "title": "TEST_FITTIZIO"}

    def test_minimal(self):
        h = parse(dict(self.BASE))
        self.assertEqual((h.id, h.revision, h.evidence), ("TEST_FITTIZIO-1", 1, []))

    def test_rejects_typos_and_bad_values(self):
        bad = [
            {"revison": 2},
            {"revision": 0},
            {"revision": True},
            {"id": "bad id"},
            {"evidence": [{"claim": "x", "kind": "proof"}]},
            {"evidence": [{"claim": "x", "kind": "file"}]},
            {"evidence": [{"claim": "x", "kind": "file", "path": "a", "sha265": "0"}]},
            {"evidence": [{"claim": "x", "kind": "file", "path": "a", "sha256": "abc"}]},
            {"evidence": [{"claim": "x", "kind": "reference", "path": "a"}]},
            {"evidence": [{"claim": "x", "kind": "file", "path": "a", "expect": "y"}]},
            {"evidence": [{"id": "E1", "claim": "x", "kind": "reference"}, {"id": "E1", "claim": "y", "kind": "reference"}]},
            {"decisions": [{"text": "x", "status": "maybe"}]},
            {"files": "a.txt"},
        ]
        for extra in bad:
            with self.subTest(extra=extra), self.assertRaises(InputError):
                parse({**self.BASE, **extra})

    def test_expect_accepts_text_or_list(self):
        h = parse({**self.BASE, "evidence": [{"claim": "x", "kind": "output", "path": "o", "expect": "TEST_FITTIZIO"}]})
        self.assertEqual(h.evidence[0].expect, ["TEST_FITTIZIO"])
        self.assertEqual(h.evidence[0].id, "E1")


if __name__ == "__main__":
    unittest.main()


class ReviewRegressionTest(unittest.TestCase):
    """Defects found by the independent review before v0.1 packaging."""

    def test_overlong_path_is_not_a_crash(self):
        with TempDir() as d:
            r = check_evidence(d, ev(kind="file", path="TEST_FITTIZIO_" + "x" * 300 + ".txt"))
            self.assertEqual(r.status, MISSING)
            self.assertIn(file_state(d, FileItem("TEST_FITTIZIO_" + "x" * 300 + ".txt")).state, ("absent", "unreadable"))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "needs FIFO support")
    def test_fifo_is_not_a_file_and_does_not_block(self):
        with TempDir() as d:
            os.mkfifo(d / "pipe.txt")
            self.assertEqual(check_evidence(d, ev(kind="output", path="pipe.txt", expect=["x"])).reason, "not_a_file")
            self.assertEqual(file_state(d, FileItem("pipe.txt")).state, "not_regular")

    def test_link_inside_workspace_still_works_and_link_outside_does_not(self):
        with TempDir() as d:
            (d / "sub").mkdir()
            (d / "sub" / "a.txt").write_text("TEST_FITTIZIO_1\n")
            os.symlink(d / "sub", d / "alias")
            self.assertEqual(check_evidence(d, ev(kind="file", path="alias/a.txt")).status, OBSERVED)
            (d.parent / "out").mkdir()
            (d.parent / "out" / "a.txt").write_text("TEST_FITTIZIO_1\n")
            os.symlink(d.parent / "out", d / "away")
            self.assertEqual(check_evidence(d, ev(kind="file", path="away/a.txt")).reason, "outside_workspace")
