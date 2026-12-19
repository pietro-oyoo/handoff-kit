import io
import json
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout

from handoff_kit.cli import TEMPLATE, main
from handoff_kit.model import parse
from tests.helpers import ROOT, TempDir

import tomllib


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main([str(a) for a in argv])
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def write(self, d, toml, files=()):
        (d / "handoff.toml").write_text(toml, encoding="utf-8")
        for name, text in files:
            (d / name).write_text(text, encoding="utf-8")

    def test_exit_codes(self):
        with TempDir() as d:
            base = 'id = "TEST_FITTIZIO-1"\nrevision = 1\ntitle = "TEST_FITTIZIO"\n'
            self.write(d, base + '[[evidence]]\nclaim = "c"\nkind = "file"\npath = "a.txt"\n', [("a.txt", "x")])
            self.assertEqual(run("card", d / "handoff.toml")[0], 0)
            (d / "a.txt").unlink()
            self.assertEqual(run("card", d / "handoff.toml")[0], 1)
            self.write(d, base + "unknown = 1\n")
            code, _, err = run("card", d / "handoff.toml")
            self.assertEqual(code, 2)
            self.assertIn("unknown key", err)
            self.assertEqual(run("card", d / "missing.toml")[0], 2)

    def test_output_never_overwrites_input(self):
        with TempDir() as d:
            self.write(d, 'id = "TEST_FITTIZIO-1"\nrevision = 1\ntitle = "TEST_FITTIZIO"\n')
            before = (d / "handoff.toml").read_bytes()
            self.assertEqual(run("card", d / "handoff.toml", "--out", d / "handoff.toml")[0], 2)
            self.assertEqual(run("card", d / "handoff.toml", "--out", d / "c.md", "--json", d / "c.md")[0], 2)
            self.assertEqual(run("card", d / "handoff.toml", "--out", d / "nofolder" / "c.md")[0], 2)
            self.assertEqual((d / "handoff.toml").read_bytes(), before)

    def test_same_input_same_bytes(self):
        with TempDir() as d:
            self.write(d, 'id = "TEST_FITTIZIO-1"\nrevision = 3\ntitle = "TEST_FITTIZIO"\n[[files]]\npath = "a.txt"\n', [("a.txt", "x")])
            run("card", d / "handoff.toml", "--out", d / "1.md", "--json", d / "1.json")
            run("card", d / "handoff.toml", "--out", d / "2.md", "--json", d / "2.json")
            self.assertEqual((d / "1.md").read_bytes(), (d / "2.md").read_bytes())
            self.assertEqual((d / "1.json").read_bytes(), (d / "2.json").read_bytes())
            self.assertEqual(json.loads((d / "1.json").read_text())["revision"], 3)

    def test_markdown_injection_is_neutralised(self):
        with TempDir() as d:
            self.write(d, 'id = "TEST_FITTIZIO-1"\nrevision = 1\ntitle = "TEST_FITTIZIO\\n# fake heading | <b>x</b>"\n'
                          '[[evidence]]\nclaim = "c"\nkind = "reference"\nsource = "\\u001b[31m TEST_FITTIZIO"\n')
            code, out, _ = run("card", d / "handoff.toml")
        self.assertEqual(code, 0)
        self.assertNotIn("\n# fake", out)
        self.assertIn("\\# fake heading \\| \\<b\\>", out)
        self.assertNotIn("\x1b", out)

    def test_templates_are_valid_and_artificial(self):
        for lang, text in TEMPLATE.items():
            with self.subTest(lang=lang):
                parse(tomllib.loads(text))
                active = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
                for value in re.findall(r'"([^"]*)"', active):
                    if value not in ("decided", "file", "output", "reference", "2026-01-15") and not re.fullmatch(r"TEST_FITTIZIO-HO-001", value):
                        self.assertIn("TEST_FITTIZIO", value)


class DemoTest(unittest.TestCase):
    def test_demo_reproduces_committed_samples(self):
        with TempDir() as d:
            out = d / "demo"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["demo", "--out", str(out)]), 1)
            produced = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
            committed = sorted(p.relative_to(ROOT / "samples").as_posix() for p in (ROOT / "samples").rglob("*") if p.is_file())
            self.assertEqual(produced, committed)
            for rel in produced:
                with self.subTest(file=rel):
                    self.assertEqual((out / rel).read_bytes(), (ROOT / "samples" / rel).read_bytes())

    def test_demo_outcomes(self):
        data = json.loads((ROOT / "samples" / "card.json").read_text(encoding="utf-8"))
        status = {e["id"]: (e["status"], e["reason"]) for e in data["evidence"]}
        self.assertEqual(status, {
            "E1": ("observed", "hash_matches"), "E2": ("observed", "expected_text_found"),
            "E3": ("referenced", "external_reference"), "E4": ("referenced", "no_expected_text"),
            "E5": ("referenced", "outside_workspace"), "E6": ("missing", "not_found"),
            "E7": ("missing", "hash_differs"), "E8": ("missing", "expected_text_absent"),
        })

    def test_demo_content_is_artificial(self):
        from handoff_kit import demo
        for text in (demo.DOC_01, demo.DOC_02, demo.OUTPUT, demo.LOG):
            for line in text.splitlines():
                self.assertTrue(line.startswith("TEST_FITTIZIO_"), line)
        for value in re.findall(r'= "([^"]*)"', demo.handoff_toml()):
            if not re.fullmatch(r"[0-9a-f]{64}|E\d|file|output|reference|decided|open|observed|2026-01-15", value):
                self.assertIn("TEST_FITTIZIO", value)

    def test_demo_refuses_non_empty_folder(self):
        with TempDir() as d:
            (d / "x").write_text("keep")
            self.assertEqual(run("demo", "--out", d)[0], 2)


class ManifestTest(unittest.TestCase):
    def test_manifest_matches_files(self):
        import hashlib
        path = ROOT / "MANIFEST.json"
        if not path.exists():
            self.skipTest("MANIFEST.json is written when the package is built")
        data = json.loads(path.read_text(encoding="utf-8"))
        for entry in data["files"]:
            with self.subTest(file=entry["path"]):
                self.assertEqual(hashlib.sha256((ROOT / entry["path"]).read_bytes()).hexdigest(), entry["sha256"])


if __name__ == "__main__":
    unittest.main()


class ReviewRegressionCliTest(unittest.TestCase):
    def test_pipe_in_path_cannot_forge_table_cells(self):
        with TempDir() as d:
            (d / "handoff.toml").write_text(
                'id = "TF-1"\nrevision = 1\ntitle = "TEST_FITTIZIO_t"\n\n[[files]]\npath = "x|present|1|deadbeef|ok|"\n',
                encoding="utf-8")
            code, out, err = run("card", str(d / "handoff.toml"), "--root", str(d), "--lang", "en")
            row = next(l for l in out.splitlines() if "deadbeef" in l)
            self.assertIn("\\|present\\|", row)
            cells = re.split(r"(?<!\\)\|", row.strip())[1:-1]
            self.assertEqual(cells[1].strip(), "not found")
