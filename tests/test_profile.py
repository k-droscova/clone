import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/profile.py"


class ProfileTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.data = self.base / "plugin data"
        self.repo = self.base / "shop"
        self.repo.mkdir()
        self.other = self.base / "other"
        self.other.mkdir()

    def call(self, *args, repo=None, ok=True):
        command = self.command(*args, repo=repo)
        result = subprocess.run(command, capture_output=True, text=True)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0)
        return result.stderr

    def command(self, *args, repo=None):
        return [
            sys.executable, str(SCRIPT), "--data-dir", str(self.data), "--cwd", str(repo or self.repo),
            "--session", "fixture-session", *args,
        ]

    def payload(self, value, name="payload.json"):
        path = self.base / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return str(path)

    def proposal(self, text="Prefer existing test tools for small fixes.", scope="project"):
        return {
            "text": text, "scope": scope, "why": "Reuse mattered to the developer.",
            "evidence": [{
                "question": "Which harness should cover a timeout?",
                "answer": "Use the existing fake. I prefer reuse for a small fix.",
            }],
        }

    def propose(self, **kwargs):
        return self.call("propose", "--input", self.payload([self.proposal(**kwargs)]))["new"][0]["id"]

    def git(self, *args, repo=None):
        subprocess.run(["git", "-C", str(repo or self.repo), *args], check=True, capture_output=True)

    def test_fresh_profile_is_empty_and_reads_create_no_state(self):
        self.assertEqual(self.call("context")["preferences"], [])
        self.assertEqual(self.call("pending"), [])
        self.assertEqual(self.call("notice"), {"waiting": 0})
        self.assertFalse(self.data.exists())

    def test_review_later_leaves_one_pending_item_and_reminds_once(self):
        first = self.propose()
        self.assertEqual(self.call("context")["preferences"], [])
        self.assertEqual(self.call("pending")[0]["id"], first)
        self.assertEqual(self.call("notice"), {"waiting": 1})
        self.assertEqual(self.call("notice"), {"waiting": 0})
        self.propose(text="Prefer deterministic timeout tests.")
        self.assertEqual(self.call("notice"), {"waiting": 2})
        self.assertEqual(self.call("notice"), {"waiting": 0})
        self.assertEqual(len(self.call("pending")), 2)

    def test_review_can_edit_and_approve_without_leaking_scope(self):
        identifier = self.propose()
        revised = "Use the existing harness when it covers a local regression."
        args = ("resolve", identifier, "--action", "approve", "--input", self.payload({
            "quote": "Yes, save the edited rule for this repo.", "text": revised, "scope": "project",
        }))
        self.assertEqual(self.call(*args, repo=self.other)["status"], "active")
        self.assertEqual(self.call("pending"), [])
        self.assertEqual(self.call("context")["preferences"][0]["text"], revised)
        self.assertEqual(self.call("context", repo=self.other)["preferences"], [])
        stored = json.loads((self.data / "profile.json").read_text(encoding="utf-8"))
        self.assertEqual(stored["preferences"][0]["review"]["quote"], "Yes, save the edited rule for this repo.")
        self.assertEqual(stored["preferences"][0]["evidence"][0]["answer"], self.proposal()["evidence"][0]["answer"])

    def test_approved_global_preference_is_available_in_each_repo(self):
        identifier = self.propose(scope="global")
        self.call("resolve", identifier, "--action", "approve", "--input", self.payload({"quote": "Approve globally."}))
        self.assertEqual(self.call("context")["preferences"], self.call("context", repo=self.other)["preferences"])

    def test_dismissal_suppresses_exact_repeat_and_unread_reminder(self):
        identifier = self.propose()
        self.call("resolve", identifier, "--action", "dismiss", "--input", self.payload({"quote": "Dismiss this."}))
        duplicate = self.proposal(text="  Prefer  existing TEST tools for small fixes.  ")
        self.assertEqual(self.call("propose", "--input", self.payload([duplicate])), {"new": []})
        self.assertEqual(self.call("pending"), [])
        self.assertEqual(self.call("notice"), {"waiting": 0})

    def test_approval_requires_a_reply_and_cannot_resolve_twice(self):
        identifier = self.propose()
        self.assertIn("quote must be nonempty", self.call(
            "resolve", identifier, "--action", "approve", "--input", self.payload({}), ok=False
        ))
        self.assertEqual(self.call("pending")[0]["id"], identifier)
        args = ("resolve", identifier, "--action", "approve", "--input", self.payload({"quote": "Approve."}))
        self.call(*args)
        self.assertIn("no longer a pending proposal", self.call(*args, ok=False))

    def test_invalid_batch_writes_no_partial_suggestions(self):
        invalid = self.proposal(text="Invalid")
        invalid["evidence"] = []
        self.assertIn("needs evidence", self.call(
            "propose", "--input", self.payload([self.proposal(), invalid]), ok=False
        ))
        self.assertEqual(self.call("pending"), [])

    def test_duplicate_proposals_keep_one_review_item_and_both_answers(self):
        identifier = self.propose()
        revised_evidence = self.proposal()
        revised_evidence["evidence"][0]["answer"] = "Use the existing fake for this one as well."
        self.assertEqual(self.call("propose", "--input", self.payload([revised_evidence])), {"new": []})
        pending = self.call("pending")
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["id"], identifier)
        self.assertEqual(len(pending[0]["evidence"]), 2)

    def test_git_origins_match_without_exposing_credentials(self):
        for repo, origin in (
            (self.repo, "https://user:fake-password@EXAMPLE.com/team/shop.git"),
            (self.other, "git@example.com:team/shop.git"),
        ):
            self.git("init", "-q", repo=repo)
            self.git("remote", "add", "origin", origin, repo=repo)
        self.assertEqual(self.call("context")["project"], "project:example.com/team/shop")
        self.assertEqual(self.call("context")["project"], self.call("context", repo=self.other)["project"])
        identifier = self.propose()
        self.call("resolve", identifier, "--action", "approve", "--input", self.payload({"quote": "Approve."}))
        self.assertEqual(self.call("context")["preferences"], self.call("context", repo=self.other)["preferences"])

    def test_optional_brief_matches_the_current_project(self):
        project = self.call("context")["project"]
        brief = self.data / "projects/shop.md"
        brief.parent.mkdir(parents=True)
        brief.write_text(f"<!-- clone-scope: {project} -->\n# Shop facts\n", encoding="utf-8")
        self.assertEqual(self.call("context")["brief"], str(brief))
        self.assertIsNone(self.call("context", repo=self.other)["brief"])

    def test_concurrent_grills_keep_both_proposals(self):
        commands = []
        for number in range(2):
            payload = self.payload([self.proposal(text=f"Prefer helper {number}.")], f"{number}.json")
            commands.append(self.command("propose", "--input", payload))
        with subprocess.Popen(commands[0], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as first:
            second = subprocess.run(commands[1], capture_output=True, text=True)
            _, errors = first.communicate(timeout=10)
            self.assertEqual(first.returncode, 0, errors.decode())
            self.assertEqual(second.returncode, 0, second.stderr)
        items = self.call("pending")
        self.assertEqual({item["text"] for item in items}, {"Prefer helper 0.", "Prefer helper 1."})
        self.assertEqual(len({item["id"] for item in items}), 2)


if __name__ == "__main__":
    unittest.main()
