from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals"
FIXTURE = ROOT / "tests/fixtures/uploads-app"
DECISIONS = ROOT / "references/decisions.md"


def cases():
    return sorted(path.parent for path in EVALS.glob("*/case.yaml"))


class EvalSuiteTests(unittest.TestCase):
    def test_every_case_is_named_after_its_directory(self):
        self.assertTrue(cases())
        for case in cases():
            with self.subTest(case=case.name):
                name = re.search(r"^name: (.+)$", (case / "case.yaml").read_text(encoding="utf-8"), re.M)
                self.assertEqual(name.group(1).strip(), case.name)

    def test_every_case_copies_the_shared_fixture_with_the_same_script(self):
        scripts = {case.name: (case / "setup.sh").read_text(encoding="utf-8") for case in cases()}
        self.assertEqual(len(set(scripts.values())), 1, "setup.sh differs between cases")
        source = re.search(r'"\$\(dirname "\$0"\)/(.+?)" && pwd', next(iter(scripts.values()))).group(1)
        self.assertEqual((EVALS / "any-case" / source).resolve(), FIXTURE.resolve())
        self.assertTrue((FIXTURE / "AGENTS.md").exists())

    def test_every_case_passes_briefs_the_way_the_decision_protocol_does(self):
        # The advisor brief template in references/decisions.md, for example "Project briefs: <…>".
        label = re.search(r"^ +(Project briefs?):", DECISIONS.read_text(encoding="utf-8"), re.M).group(1)
        for case in cases():
            with self.subTest(case=case.name):
                prompt = (case / "case.yaml").read_text(encoding="utf-8")
                self.assertEqual(re.findall(r"^ +(Project briefs?):", prompt, re.M), [label])

    def test_every_brief_a_case_passes_is_in_its_scaffold(self):
        for case in cases():
            with self.subTest(case=case.name):
                prompt = (case / "case.yaml").read_text(encoding="utf-8")
                briefs = re.search(r"^ +Project briefs: (.+)$", prompt, re.M).group(1)
                if briefs == "none":
                    continue
                for entry in briefs.split(", "):
                    source, path = entry.split(": ", 1)
                    self.assertIn(source, ("personal", "repo"))
                    # setup.sh copies the fixture, then the case's own files/ folder over it.
                    relative = path.removeprefix("<REPO>/")
                    self.assertTrue((case / "files" / relative).is_file() or (FIXTURE / relative).is_file(), path)


if __name__ == "__main__":
    unittest.main()
