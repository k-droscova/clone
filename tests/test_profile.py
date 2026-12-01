from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/profile.py"
STAMP = "2026-01-05T09:00:00+00:00"
P1, P2, P3, P4 = (f"p-00000000000000a{number}" for number in range(1, 5))
D1 = "d-00000000000000b1"
Q1, Q2 = (f"q-00000000000000c{number}" for number in range(1, 3))
RECEIPT = {"source": "fixture-review", "quote": "Not for me.", "at": STAMP}
QUESTION = "Where should the cancel regression test go?\nA) Next to the queue tests\nB) In a new file\nC) Skip it"


def isolated_git(environ):
    """environ without the machine's Git settings: no global or system config, no global ignore file and no GIT_*
    variables from a calling hook, so a rule such as a global ignore for .claude/ can't change what Git does here."""
    return {
        **{key: value for key, value in environ.items() if not key.startswith("GIT_")},
        "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
        # Git reads ~/.config/git/ignore even without a global config, unless core.excludesFile says otherwise.
        "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.excludesFile", "GIT_CONFIG_VALUE_0": os.devnull,
    }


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
        self.config = self.base / "claude config"
        self.env = dict(isolated_git(os.environ), CLAUDE_CONFIG_DIR=str(self.config))

    def call(self, *args, repo=None, data=None, ok=True, env=None):
        command = self.command(*args, repo=repo, data=data)
        result = subprocess.run(command, capture_output=True, text=True, env=env or self.env)
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0)
        return result.stderr

    def command(self, *args, repo=None, data=None):
        return [
            sys.executable, str(SCRIPT), "--data-dir", str(data or self.data), "--cwd", str(repo or self.repo),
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

    def propose(self, repo=None, **kwargs):
        return self.call("propose", "--input", self.payload([self.proposal(**kwargs)]), repo=repo)["new"][0]["id"]

    def git(self, *args, repo=None):
        subprocess.run(["git", "-C", str(repo or self.repo), *args], check=True, capture_output=True, env=self.env)

    def personal_brief(self, block, repo=None, name="shop.md"):
        project = self.call("context", repo=repo)["project"]
        path = self.data / "projects" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"<!-- clone-scope: {project} -->\n# Shop\n\n<!-- clone-advisors\n{block}\n-->\n", encoding="utf-8")
        return path

    def repo_brief(self, block, top=None):
        """.claude/clone.md at the top of a checkout, or of a folder outside Git. It needs no clone-scope header."""
        path = (top or self.repo) / ".claude" / "clone.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# Shop\n\n<!-- clone-advisors\n{block}\n-->\n", encoding="utf-8")
        return path

    def commit(self, repo=None):
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "-c", "commit.gpgsign=false",
                 "commit", "-q", "--allow-empty", "--no-verify", "-m", "Change", repo=repo)

    def checkout_with_worktree(self):
        """A Git repo that ignores .claude/*, as many repos do, and a linked worktree on a feature branch."""
        self.git("init", "-q")
        (self.repo / ".gitignore").write_text(".claude/*\n", encoding="utf-8")
        self.git("add", ".gitignore")
        self.commit()
        worktree = self.base / "shop-feature"
        self.git("worktree", "add", "-q", "-b", "feature", str(worktree))
        return worktree

    def shared(self, block):
        self.data.mkdir(parents=True, exist_ok=True)
        path = self.data / "advisors.md"
        path.write_text(f"# Advisors for every repo\n\n<!-- clone-advisors\n{block}\n-->\n", encoding="utf-8")
        return path

    def agent(self, folder, file_name, name):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / file_name).write_text(f"---\nname: {name}\ndescription: Fixture advisor.\ntools: Read\n---\nAdvise.\n",
                                        encoding="utf-8")

    def advisors(self, repo=None):
        context = self.call("context", repo=repo)
        return {entry["role"]: (entry["agent"], entry["source"]) for entry in context["advisors"]}, context

    def permission(self):
        return dict(
            self.proposal(text="Choose regression test names and locations without asking."), type="permission",
            kind="tests", conditions="The test uses the existing tools and covers the planned change.",
            exclusions="New test libraries, CI changes, or anything users see.",
        )

    def approve(self, identifier, **payload):
        return self.call("resolve", identifier, "--action", "approve", "--input", self.payload({"quote": "Approve.", **payload}))

    def stored(self, name="profile.json"):
        return json.loads((self.data / name).read_text(encoding="utf-8"))

    def rule(self, identifier, **changes):
        return {
            "id": identifier, "text": "Keep tests next to the tests for the same module.", "scope": "global",
            "project": None, "kind": "tests", "origin": "explicit", "status": "active",
            "why": "The developer asked for it in an earlier review.", "conditions": None, "exclusions": None,
            "evidence": [], "approval": {"source": "fixture-review", "quote": "Yes, keep that.", "at": STAMP},
            "dismissal": None, "revocation": None, "withdrawal_reason": None, "supersedes": [], "created": STAMP, "updated": None,
            **changes,
        }

    def prediction(self, identifier, days_old=0, **changes):
        predicted = datetime.now(timezone.utc) - timedelta(days=days_old)
        return {
            "id": identifier, "session": "fixture-session", "question": QUESTION, "lean": "A",
            "why": "Tests sit next to the module they cover.", "kind": "tests", "scope": "global",
            "recommendation": None, "departed": None, "shown_before_answer": None, "source": "import",
            "predicted_at": predicted.isoformat(), "status": "waiting", "reply": None, "verdict": None,
            "answered_at": None, **changes,
        }

    def load(self, preferences=(), permissions=(), predictions=(), flags=(), ok=True):
        batch = {
            "version": 2, "preferences": list(preferences), "permissions": list(permissions),
            "predictions": list(predictions),
        }
        return self.call("load", "--input", self.payload(batch, "load.json"), *flags, ok=ok)

    def predict(self, lean="B"):
        payload = {
            "question": QUESTION, "lean": lean, "why": "The repo keeps one test file per module.",
            "kind": "tests", "recommendation": "B",
        }
        return self.call("predict", "--input", self.payload(payload, "predict.json"))["id"]

    def score(self, identifier, reply, ok=True, **payload):
        return self.call("score", identifier, "--input", self.payload({"reply": reply, **payload}, "score.json"), ok=ok)

    def test_fresh_profile_is_empty_and_reads_create_no_state(self):
        self.assertEqual(self.call("context")["preferences"], [])
        self.assertEqual(self.call("pending"), [])
        self.assertEqual(self.call("notice"), {"waiting": 0})
        self.assertEqual(self.call("stats")["grill"]["waiting"], 0)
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
        self.assertEqual(stored["preferences"][0]["approval"]["quote"], "Yes, save the edited rule for this repo.")
        self.assertEqual(stored["preferences"][0]["evidence"][0]["answer"], self.proposal()["evidence"][0]["answer"])

    def test_edited_approval_keeps_the_original_wording_blocked(self):
        identifier = self.propose()
        self.approve(identifier, text="Reuse the existing fake when it covers the regression.")
        self.assertEqual(self.call("propose", "--input", self.payload([self.proposal()])), {"new": []})
        self.assertEqual(self.call("pending"), [])

    def test_approved_global_preference_is_available_in_each_repo(self):
        identifier = self.propose(scope="global")
        self.call("resolve", identifier, "--action", "approve", "--input", self.payload({"quote": "Approve globally."}))
        self.assertEqual(self.call("context")["preferences"], self.call("context", repo=self.other)["preferences"])

    def test_dismissal_records_its_own_receipt_and_leaves_approval_empty(self):
        identifier = self.propose()
        self.assertEqual(self.call("resolve", identifier, "--action", "dismiss", "--input", self.payload({
            "quote": "Dismiss this.",
        }))["status"], "dismissed")
        stored = self.stored()["preferences"][0]
        self.assertIsNone(stored["approval"])
        self.assertEqual((stored["dismissal"]["source"], stored["dismissal"]["quote"]), ("fixture-session", "Dismiss this."))
        self.assertEqual(stored["dismissal"]["at"], stored["updated"])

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

    def test_the_tests_run_git_without_the_machine_s_settings(self):
        machine = self.base / "machine"
        (machine / "git").mkdir(parents=True)
        (machine / "git" / "ignore").write_text(".claude/\n", encoding="utf-8")
        (machine / "gitconfig").write_text(f"[core]\n\texcludesFile = {machine / 'git' / 'ignore'}\n", encoding="utf-8")
        for number, (name, setting) in enumerate((
            ("a global ignore rule", {"GIT_CONFIG_GLOBAL": str(machine / "gitconfig")}),
            ("Git's default ignore file", {"XDG_CONFIG_HOME": str(machine)}),
            ("a calling hook's GIT_DIR", {"GIT_DIR": str(machine / "elsewhere.git")}),
        )):
            with self.subTest(name):
                env = isolated_git(dict(os.environ, **setting))
                repo = self.base / f"machine repo {number}"
                (repo / ".claude").mkdir(parents=True)
                (repo / ".gitignore").write_text(".claude/*\n!.claude/clone.md\n", encoding="utf-8")
                (repo / ".claude" / "clone.md").write_text("# Shop\n", encoding="utf-8")
                for args in (("init", "-q"), ("add", ".gitignore", ".claude/clone.md")):
                    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env)
                    self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((repo / ".git").is_dir())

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
        self.assertEqual(self.call("context")["briefs"], [{"path": str(brief), "source": "personal"}])
        self.assertEqual(self.call("context", repo=self.other)["briefs"], [])

    def test_concurrent_grills_keep_both_proposals(self):
        commands = []
        for number in range(2):
            payload = self.payload([self.proposal(text=f"Prefer helper {number}.")], f"{number}.json")
            commands.append(self.command("propose", "--input", payload))
        with subprocess.Popen(commands[0], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=self.env) as first:
            second = subprocess.run(commands[1], capture_output=True, text=True, env=self.env)
            _, errors = first.communicate(timeout=10)
            self.assertEqual(first.returncode, 0, errors.decode())
            self.assertEqual(second.returncode, 0, second.stderr)
        items = self.call("pending")
        self.assertEqual({item["text"] for item in items}, {"Prefer helper 0.", "Prefer helper 1."})
        self.assertEqual(len({item["id"] for item in items}), 2)

    def test_a_0_1_store_says_how_to_upgrade_and_takes_no_predictions(self):
        self.data.mkdir()
        (self.data / "profile.json").write_text(json.dumps({"version": 1, "preferences": []}), encoding="utf-8")
        for command in (("context",), ("pending",), ("notice",)):
            with self.subTest(command=command[0]):
                self.assertIn("is a Clone 0.1 store: move it aside", self.call(*command, ok=False))
        payload = {"question": QUESTION, "lean": "A", "why": "Habit.", "kind": "tests"}
        self.assertIn("Clone 0.1 store", self.call("predict", "--input", self.payload(payload), ok=False))
        self.assertFalse((self.data / "predictions.json").exists())
        (self.data / "profile.json").rename(self.data / "profile-0.1.json")
        self.assertEqual(self.load([self.rule(P1)])["counts"]["preferences"], {"total": 1, "active": 1})

    def test_new_ids_are_random_hex(self):
        first, second = self.propose(), self.propose(text="Prefer deterministic timeout tests.")
        permission = self.call("propose", "--input", self.payload([self.permission()]))["new"][0]["id"]
        for identifier, prefix in ((first, "p-"), (second, "p-"), (permission, "d-"), (self.predict(), "q-")):
            self.assertRegex(identifier, rf"^{prefix}[0-9a-f]{{16}}$")
        elsewhere = self.call("propose", "--input", self.payload([self.proposal()]), data=self.base / "other data")
        self.assertEqual(len({first, second, elsewhere["new"][0]["id"]}), 3)

    def test_notice_without_new_items_leaves_the_file_alone(self):
        self.propose()
        self.assertEqual(self.call("notice"), {"waiting": 1})
        before = (self.data / "profile.json").stat()
        self.assertEqual(self.call("notice"), {"waiting": 0})
        after = (self.data / "profile.json").stat()
        self.assertEqual((after.st_ino, after.st_mtime_ns), (before.st_ino, before.st_mtime_ns))

    def test_permission_stays_pending_until_approved_and_never_appears_among_preferences(self):
        incomplete = self.permission()
        incomplete.pop("exclusions")
        self.assertIn("a standing permission needs exclusions", self.call(
            "propose", "--input", self.payload([incomplete]), ok=False
        ))
        identifier = self.call("propose", "--input", self.payload([self.permission()]))["new"][0]["id"]
        context = self.call("context")
        self.assertEqual((context["preferences"], context["permissions"]), ([], []))
        self.assertEqual([(item["type"], item["id"]) for item in self.call("pending")], [("permission", identifier)])
        self.approve(identifier)
        context = self.call("context")
        self.assertEqual(context["preferences"], [])
        self.assertEqual(context["permissions"], [{
            "id": identifier, "text": self.permission()["text"], "kind": "tests", "scope": context["project"],
            "conditions": self.permission()["conditions"], "exclusions": self.permission()["exclusions"],
        }])

    def test_revoked_rule_never_returns(self):
        identifier = self.propose()
        self.approve(identifier)
        revoke = ("resolve", identifier, "--action", "revoke", "--input")
        self.assertIn("reason must be nonempty", self.call(*revoke, self.payload({"quote": "Drop it."}), ok=False))
        self.assertEqual(self.call("context")["preferences"][0]["id"], identifier)
        reason = "The team moved to a shared fake."
        self.assertEqual(self.call(*revoke, self.payload({"quote": "Drop it.", "reason": reason}))["status"], "revoked")
        self.assertEqual(self.call("context")["preferences"], [])
        for action in ("approve", "dismiss", "revoke"):
            payload = self.payload({"quote": "Yes, bring it back.", "reason": "Changed my mind."})
            self.assertIn(identifier, self.call("resolve", identifier, "--action", action, "--input", payload, ok=False))
        self.assertEqual(self.call("propose", "--input", self.payload([self.proposal()])), {"new": []})
        self.assertEqual((self.call("pending"), self.call("context")["preferences"]), ([], []))
        stored = self.stored()["preferences"][0]
        self.assertEqual(stored["approval"]["quote"], "Approve.")
        self.assertEqual((stored["revocation"]["quote"], stored["revocation"]["reason"]), ("Drop it.", reason))

    def test_a_replacement_must_be_the_same_type(self):
        preference = self.propose()
        self.approve(preference)
        permission = self.call("propose", "--input", self.payload([self.permission()]))["new"][0]["id"]
        self.assertIn(f"{preference} is a preference; a replacement must be the same type", self.call(
            "resolve", permission, "--action", "approve", "--input",
            self.payload({"quote": "Yes.", "supersedes": [preference]}), ok=False
        ))
        self.assertEqual([item["id"] for item in self.call("context")["preferences"]], [preference])

    def test_each_review_action_refuses_the_wrong_status(self):
        pending, active = self.propose(), self.propose(text="Prefer deterministic timeout tests.")
        self.approve(active)
        payload = self.payload({"quote": "Yes.", "reason": "Changed my mind."})
        self.assertIn(f"{pending} is not an active rule", self.call(
            "resolve", pending, "--action", "revoke", "--input", payload, ok=False
        ))
        for action in ("approve", "dismiss"):
            with self.subTest(action=action):
                self.assertIn(f"{active} is no longer a pending proposal", self.call(
                    "resolve", active, "--action", action, "--input", payload, ok=False
                ))
        self.assertEqual([item["id"] for item in self.call("pending")], [pending])
        self.assertEqual([item["id"] for item in self.call("context")["preferences"]], [active])

    def test_revoked_wording_stays_revoked_in_every_overlapping_scope(self):
        identifier = self.propose()
        self.approve(identifier)
        self.call("resolve", identifier, "--action", "revoke", "--input", self.payload({"quote": "No.", "reason": "Old."}))
        wording = self.proposal()["text"]
        self.assertEqual(self.call("propose", "--input", self.payload([self.proposal(scope="global")]), repo=self.other),
                         {"new": []})
        unrelated = self.propose(text="Something unrelated.")
        self.assertIn(f"revoked as {identifier}", self.call("resolve", unrelated, "--action", "approve", "--input",
                                                           self.payload({"quote": "Yes.", "text": wording}), ok=False))
        global_twin = self.propose(text="Another unrelated rule.", scope="global")
        self.assertIn(f"revoked as {identifier}", self.call("resolve", global_twin, "--action", "approve", "--input",
                                                           self.payload({"quote": "Yes.", "text": wording}),
                                                           repo=self.other, ok=False))
        self.assertEqual(self.call("context")["preferences"], [])
        self.assertEqual({item["id"] for item in self.call("pending")}, {unrelated, global_twin})
        other = self.propose(repo=self.other)
        self.assertRegex(other, r"^p-")

    def test_approval_can_replace_active_rules_in_the_same_scope(self):
        old, unrelated = self.propose(), self.propose(text="Prefer one assertion per test.", scope="global")
        self.approve(old)
        self.approve(unrelated)
        new = self.propose(text="Prefer the shared fake for timeout tests.")
        self.assertIn(f"supersedes {unrelated}, which has another scope", self.call("resolve", new, "--action", "approve", "--input", self.payload({
            "quote": "Replace both.", "supersedes": [old, unrelated],
        }), ok=False))
        self.assertEqual(self.approve(new, supersedes=[old])["revoked"], [old])
        self.assertEqual({item["id"] for item in self.call("context")["preferences"]}, {new, unrelated})
        stored = {item["id"]: item for item in self.stored()["preferences"]}
        self.assertEqual(stored[old]["revocation"]["reason"], f"replaced by {new}")
        self.assertEqual(stored[new]["supersedes"], [old])

    def test_load_fills_an_empty_store_and_keeps_ids(self):
        permission = self.rule(
            D1, text="Choose test names without asking.", origin="inferred", status="pending", approval=None,
            conditions="The name follows the module's existing tests.", exclusions="New test files.",
            evidence=[{"source": "earlier-session", "ref": "e-1", "question": "Name it?", "answer": "Any clear name."}],
        )
        result = self.load([self.rule(P1)], [permission], [self.prediction(Q1)])
        self.assertEqual(result["counts"], {
            "preferences": {"total": 1, "active": 1}, "permissions": {"total": 1, "pending": 1},
            "predictions": {"total": 1, "waiting": 1},
        })
        self.assertEqual(([item["id"] for item in self.call("context")["preferences"]]), [P1])
        self.assertEqual([(item["type"], item["id"]) for item in self.call("pending")], [("permission", D1)])
        self.assertEqual(self.call("stats")["import"]["waiting"], 1)
        self.assertEqual(self.call("notice"), {"waiting": 1})

    def test_load_refuses_a_store_that_has_records(self):
        self.propose()
        for flags in ((), ("--dry-run",)):
            self.assertIn("load needs an empty store, but profile.json", self.load([self.rule(P1)], flags=flags, ok=False))
        self.assertEqual(len(self.stored()["preferences"]), 1)

    def test_every_record_the_cli_writes_can_be_loaded(self):
        dismissed, revoked, replaced = self.propose(), self.propose(text="Prefer fakes."), self.propose(text="Prefer mocks.")
        self.call("resolve", dismissed, "--action", "dismiss", "--input", self.payload({"quote": "No."}))
        for identifier in (revoked, replaced):
            self.approve(identifier)
        self.call("resolve", revoked, "--action", "revoke", "--input", self.payload({"quote": "Drop it.", "reason": "Old."}))
        self.approve(self.propose(text="Prefer stubs."), text="Prefer simple stubs.", supersedes=[replaced])
        self.propose(text="Prefer one assertion per test.")
        self.approve(self.call("propose", "--input", self.payload([self.permission()]))["new"][0]["id"])
        self.score(self.predict(), "B")
        self.predict()
        rules, predictions = self.stored(), self.stored("predictions.json")
        internal = ("reminded", "proposed_text")
        batch = {
            "version": 2, "predictions": predictions["predictions"],
            **{table: [{key: value for key, value in row.items() if key not in internal} for row in rules[table]]
               for table in ("preferences", "permissions")},
        }
        result = self.call("load", "--input", self.payload(batch, "export.json"), "--dry-run", data=self.base / "fresh")
        self.assertEqual(result["counts"]["preferences"], {
            "total": 5, "dismissed": 1, "revoked": 2, "active": 1, "pending": 1,
        })
        self.assertEqual((result["counts"]["permissions"], result["counts"]["predictions"]), (
            {"total": 1, "active": 1}, {"total": 2, "hit": 1, "waiting": 1},
        ))

    def test_refused_write_leaves_the_file_unchanged(self):
        identifier = self.call("propose", "--input", self.payload([self.permission()]))["new"][0]["id"]
        before = (self.data / "profile.json").read_bytes()
        self.assertIn("a standing permission needs exclusions", self.call(
            "resolve", identifier, "--action", "approve", "--input", self.payload({"quote": "Yes.", "exclusions": None}), ok=False
        ))
        self.assertEqual((self.data / "profile.json").read_bytes(), before)
        self.assertEqual([item["id"] for item in self.call("pending")], [identifier])

    def test_load_refuses_a_permission_without_bounds(self):
        bounds = {"conditions": "The test uses existing tools.", "exclusions": "New libraries."}
        for missing in bounds:
            with self.subTest(missing=missing):
                permission = self.rule(D1, **dict(bounds, **{missing: None}))
                self.assertIn(f"permissions[0] {D1}: a standing permission needs {missing}",
                              self.load([], [permission], ok=False))
                self.assertFalse(self.data.exists())

    def test_load_refuses_duplicate_ids_and_bad_supersedes_links(self):
        revocation = {"source": "fixture-review", "quote": "Drop it.", "at": STAMP, "reason": "Replaced."}
        old = self.rule(P2, status="revoked", revocation=revocation)
        cases = (
            ([self.rule(P1), self.rule(P1, text="Another rule.")], "duplicate id"),
            ([self.rule(P1, supersedes=[P2]), self.rule(P2)], f"supersedes {P2}, which must be revoked"),
            ([self.rule(P1, supersedes=[P2]), dict(old, scope="project:example.com/team/shop")],
             f"supersedes {P2}, which has another scope"),
            ([self.rule(P1, supersedes=[P1])], f"supersedes {P1}, which is not another record in this table"),
            ([self.rule(P1, supersedes=[P3])], f"supersedes {P3}, which is not another record in this table"),
        )
        for preferences, problem in cases:
            with self.subTest(problem=problem):
                self.assertIn(problem, self.load(preferences, ok=False))
        permission = self.rule(D1, conditions="Always.", exclusions="Never.", status="revoked", revocation=revocation)
        self.assertIn(f"supersedes {D1}, which is not another record in this table",
                      self.load([self.rule(P1, supersedes=[D1])], [permission], ok=False))
        self.assertFalse(self.data.exists())

    def test_grill_predictions_need_lettered_options_but_imported_ones_do_not(self):
        payload = {"question": "Where should the test go?", "lean": "A", "why": "Habit.", "kind": "tests"}
        self.assertIn("lettered options", self.call("predict", "--input", self.payload(payload), ok=False))
        self.load(predictions=[self.prediction(Q1, question="Where should the test go?")])
        self.assertRegex(self.predict(), r"^q-[0-9a-f]{16}$")
        self.assertEqual(self.call("stats")["grill"]["waiting"], 1)
        bad = self.prediction(Q2, source="grill", question="Where should the test go?")
        self.assertIn("lettered options", self.call("load", "--input", self.payload({"version": 2, "predictions": [bad]}),
                                                     "--dry-run", data=self.base / "fresh", ok=False))

    def test_load_accepts_z_times_and_stores_them_with_an_offset(self):
        zulu = (datetime.now(timezone.utc) - timedelta(days=1)).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        receipt = {"source": "fixture-review", "quote": "Yes.", "at": "2026-01-05T09:00:00.123Z"}
        self.load([self.rule(P1, created="2026-01-05T09:00:00Z", approval=receipt)],
                  predictions=[self.prediction(Q1, predicted_at=zulu)])
        stored = self.stored()["preferences"][0]
        self.assertEqual((stored["created"], stored["approval"]["at"]),
                         ("2026-01-05T09:00:00+00:00", "2026-01-05T09:00:00.123+00:00"))
        self.assertEqual(self.stored("predictions.json")["predictions"][0]["predicted_at"], zulu[:-1] + "+00:00")
        self.assertEqual(self.call("stats")["import"]["waiting"], 1)
        self.assertEqual(self.score(Q1, "A")["verdict"], "hit")

    def test_load_rejects_other_time_shapes_and_names_the_accepted_one(self):
        for value in ("2026-01-05T09:00:00z", "2026-01-05T09:00Z", "2026-01-05T09:00:00.12+00:00", "2026-01-05 09:00:00Z"):
            with self.subTest(value=value):
                self.assertIn(f"preferences[0] {P1}: created must be an ISO 8601 time like 2026-01-05T09:00:00Z",
                              self.load([self.rule(P1, created=value)], flags=("--dry-run",), ok=False))

    def test_load_refuses_a_store_that_holds_only_grill_predictions(self):
        self.predict()
        for flags in ((), ("--dry-run",)):
            with self.subTest(flags=flags):
                self.assertIn("load needs an empty store, but predictions.json", self.load([self.rule(P1)], flags=flags, ok=False))
        self.assertEqual(self.call("stats")["grill"]["waiting"], 1)
        self.assertFalse((self.data / "profile.json").exists())

    def interrupted_load(self, predictions):
        """The state a load killed between its two file replaces leaves behind, with a stray temporary file."""
        self.data.mkdir()
        (self.data / "predictions.json").write_text(json.dumps({"version": 2, "predictions": predictions}), encoding="utf-8")
        (self.data / ".profile-interrupted").write_text("{", encoding="utf-8")

    def test_loading_the_same_batch_again_finishes_an_interrupted_load(self):
        prediction = self.prediction(Q1)
        self.interrupted_load([prediction])
        before = (self.data / "predictions.json").read_bytes()
        self.assertEqual(self.load([self.rule(P1)], predictions=[prediction], flags=("--dry-run",))["dry_run"], True)
        self.assertEqual(((self.data / "predictions.json").read_bytes(), (self.data / "profile.json").exists()), (before, False))
        self.load([self.rule(P1)], predictions=[prediction])
        self.assertEqual([item["id"] for item in self.call("context")["preferences"]], [P1])
        self.assertEqual(self.call("stats")["import"]["waiting"], 1)

    def test_an_interrupted_load_accepts_only_its_own_batch(self):
        self.interrupted_load([self.prediction(Q1)])
        self.assertIn("but predictions.json", self.load([self.rule(P1)], predictions=[self.prediction(Q2)], ok=False))
        self.assertIn("but predictions.json", self.load([self.rule(P1)], ok=False))
        self.assertFalse((self.data / "profile.json").exists())

    def test_load_writes_nothing_when_the_last_record_is_invalid(self):
        invalid = self.prediction(Q2, status="answered")
        error = self.load([self.rule(P1)], [], [self.prediction(Q1), invalid], ok=False)
        self.assertIn(f"predictions[1] {Q2}: an answered prediction needs the reply", error)
        self.assertFalse(self.data.exists())

    def test_load_requires_a_dismissal_and_no_approval_on_dismissed_records(self):
        for changes, problem in (
            ({"approval": None}, "a dismissed record needs its dismissal"),
            ({"dismissal": RECEIPT}, "a dismissed record has no approval"),
        ):
            with self.subTest(problem=problem):
                error = self.load([self.rule(P1, status="dismissed", **changes)], ok=False)
                self.assertIn(f"preferences[0] {P1}: {problem}", error)
        error = self.load([self.rule(P1, dismissal=RECEIPT)], ok=False)
        self.assertIn("only a dismissed record has a dismissal", error)
        self.assertFalse(self.data.exists())

    def test_dry_run_only_counts_and_warns_about_folder_scopes_that_never_apply(self):
        self.git("init", "-q")
        (self.repo / "tools").mkdir()
        rules = [
            self.rule(P1, scope=f"path:{self.repo}"),
            self.rule(P2, scope=f"path:{self.repo / 'tools'}"),
            self.rule(P3, scope=f"path:{self.base / 'missing'}"),
            self.rule(P4, scope=f"path:{self.repo / 'tools'}", status="dismissed", approval=None, dismissal=RECEIPT),
        ]
        result = self.load(rules, flags=("--dry-run",))
        self.assertEqual((result["dry_run"], result["counts"]["preferences"]["total"]), (True, 4))
        self.assertEqual([warning.split(":", 1)[0] for warning in result["warnings"]], [P2, P3])
        self.assertIn(f"Clone reads that folder as path:{self.repo}", result["warnings"][0])
        self.assertFalse(self.data.exists())

    def test_dry_run_warns_about_project_scopes_that_never_apply(self):
        rules = [
            self.rule(P1, scope="project:GitHub.com/team/shop"),
            self.rule(P2, scope="project:github.com/team/shop.git"),
            self.rule(P3, scope="project:https://github.com/team/shop/"),
            self.rule(P4, scope="project:github.com/team/shop"),
        ]
        warnings = self.load(rules, flags=("--dry-run",))["warnings"]
        self.assertEqual(warnings, [
            f"{P1}: project scope project:GitHub.com/team/shop would never apply: Clone lowercases the host",
            f"{P2}: project scope project:github.com/team/shop.git would never apply: Clone drops the .git suffix",
            f"{P3}: project scope project:https://github.com/team/shop/ would never apply: "
            "Clone writes host/path, not a URL; Clone drops the trailing slash",
        ])

    def test_dry_run_counts_predictions_the_way_stats_reads_them(self):
        predictions = [self.prediction(Q1, days_old=45), self.prediction(Q2, days_old=1)]
        self.assertEqual(self.load(predictions=predictions, flags=("--dry-run",))["counts"]["predictions"],
                         {"total": 2, "expired": 1, "waiting": 1})
        self.load(predictions=predictions)
        stats = self.call("stats")["import"]
        self.assertEqual((stats["expired"], stats["waiting"]), (1, 1))

    def test_worktree_uses_its_main_checkout_scope(self):
        self.git("init", "-q")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "-c", "commit.gpgsign=false",
                 "commit", "-q", "--allow-empty", "--no-verify", "-m", "Start")
        worktree = self.base / "shop-feature"
        self.git("worktree", "add", "-q", "-b", "feature", str(worktree))
        scope = f"path:{self.repo}"
        self.assertEqual(self.call("context", repo=worktree)["project"], scope)
        self.load([self.rule(P1, scope=scope)])
        self.assertEqual([item["id"] for item in self.call("context", repo=worktree)["preferences"]], [P1])

    def test_predict_reads_common_option_layouts_and_skips_prose(self):
        for question, lettered in (
            ("Keep it?\n**A** — yes\n**B** — no", True),
            ("Keep it?\n**Option A** — yes\n**Option B** — no", True),
            ("Keep it?\n1. A) yes\n2. B) no", True),
            ("Keep it?\n- A: yes\n- B. no", True),
            ("Keep it?\nA-B testing is fine\nB-tree indexes are faster", False),
        ):
            with self.subTest(question=question):
                payload = {"question": question, "lean": "A", "why": "Habit.", "kind": "tests"}
                result = self.call("predict", "--input", self.payload(payload), ok=lettered)
                if not lettered:
                    self.assertIn("lettered options", result)

    def test_verdict_compares_plain_option_letters(self):
        for lean, reply, verdict in (
            ("B", "B", "hit"), ("B", "b", "hit"), ("C, A", "A,C", "hit"),
            ("B", "a", "miss"), ("A, C", "A", "miss"), ("A", "A, B", "miss"),
            ("B", "B, but keep the cache", "needs-review"), ("Next to the queue tests", "A", "needs-review"),
            ("A", "y", "needs-review"), ("A", "D", "needs-review"), ("A", "k", "needs-review"),
        ):
            with self.subTest(lean=lean, reply=reply):
                self.assertEqual(self.score(self.predict(lean), reply)["verdict"], verdict)

    def test_a_prediction_is_scored_once(self):
        identifier = self.predict()
        self.score(identifier, "B")
        self.assertIn("scored once", self.score(identifier, "A", ok=False))
        self.assertEqual(self.stored("predictions.json")["predictions"][0]["verdict"], "hit")

    def test_score_keeps_the_reply_and_stats_count_each_verdict(self):
        for lean, reply in (("B", "B"), ("C", "B"), ("B", "Go with B, but keep the cache")):
            self.score(self.predict(lean), reply)
        self.predict()
        self.assertEqual(self.call("stats")["grill"], {
            "hit": 1, "miss": 1, "needs-review": 1, "waiting": 1, "expired": 0,
        })
        stored = self.stored("predictions.json")["predictions"]
        self.assertEqual([item["departed"] for item in stored], [False, True, False, False])
        self.assertEqual(stored[2]["reply"], "Go with B, but keep the cache")

    def test_expiry_is_derived_on_read_without_a_write(self):
        self.load(predictions=[self.prediction(Q1, days_old=29), self.prediction(Q2, days_old=31)])
        path = self.data / "predictions.json"
        before, content = path.stat(), path.read_bytes()
        self.assertEqual(self.call("stats")["import"], {
            "hit": 0, "miss": 0, "needs-review": 0, "waiting": 1, "expired": 1,
        })
        self.assertIn("expired", self.score(Q2, "A", ok=False))
        after = path.stat()
        self.assertEqual((after.st_ino, after.st_mtime_ns, path.read_bytes()), (before.st_ino, before.st_mtime_ns, content))

    def test_prediction_shown_before_the_answer_is_left_out_of_stats(self):
        self.assertTrue(self.score(self.predict(), "B", shown_before_answer=True)["shown_before_answer"])
        self.score(self.predict(), "A")
        stats = self.call("stats")
        self.assertEqual((stats["grill"]["hit"], stats["grill"]["miss"], stats["shown_before_answer"]), (0, 1, 1))


    def test_without_a_brief_or_shared_file_clone_uses_the_built_in_advisors(self):
        context = self.call("context")
        self.assertEqual([(entry["role"], entry["agent"], entry["source"]) for entry in context["advisors"]], [
            (role, f"clone:{role}", "built-in") for role in ("engineering", "qa", "ux", "product", "scope", "risk")
        ])
        self.assertEqual((context["advisors_off"], context["advisor_warnings"], context["advisor_errors"]), ([], [], []))
        self.assertFalse(self.data.exists())

    def test_built_in_advisors_match_the_documented_tables(self):
        built_ins = [(entry["role"], entry["agent"], entry["when"]) for entry in self.call("context")["advisors"]]
        decisions = re.findall(r"^\| (.+?) \| `clone:(\w+)` \|$", (ROOT / "references/decisions.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual(built_ins, [(role, f"clone:{role}", when) for when, role in decisions])
        docs = re.findall(r"^\| `([\w-]+)` \| `(clone:[\w-]+)` \| (.+?) \|$", (ROOT / "docs/advisors.md").read_text(encoding="utf-8"), re.M)
        self.assertEqual(built_ins, docs)

    def test_a_brief_replaces_adds_and_switches_off_advisors(self):
        self.personal_brief("product: advisor-pm-shop\n\nanalytics: advisor-analytics-x | when a change touches tracking events\nux: off")
        advisors, context = self.advisors()
        self.assertEqual(context["advisor_errors"], [])
        self.assertEqual(advisors["product"], ("advisor-pm-shop", "personal"))
        self.assertNotIn("ux", advisors)
        self.assertEqual(context["advisors_off"], [{"role": "ux", "source": "personal"}])
        self.assertEqual(context["advisors"][-1], {
            "role": "analytics", "agent": "advisor-analytics-x", "when": "a change touches tracking events", "source": "personal",
        })
        product = next(entry for entry in context["advisors"] if entry["role"] == "product")
        self.assertEqual(product["when"], "What users should see or be able to do")

    def test_a_repo_on_overrides_a_shared_off(self):
        self.shared("ux: off")
        self.repo_brief("ux: on")
        advisors, context = self.advisors()
        self.assertEqual((advisors["ux"], context["advisors_off"], context["advisor_warnings"]), (("clone:ux", "built-in"), [], []))
        advisors, context = self.advisors(repo=self.other)
        self.assertNotIn("ux", advisors)
        self.assertEqual(context["advisors_off"], [{"role": "ux", "source": "shared"}])

    def test_a_repo_replacement_beats_a_shared_one(self):
        self.shared("product: advisor-pm-company")
        self.repo_brief("product: advisor-pm-shop")
        self.assertEqual(self.advisors()[0]["product"], ("advisor-pm-shop", "repo"))
        self.assertEqual(self.advisors(repo=self.other)[0]["product"], ("advisor-pm-company", "shared"))

    def when_of(self, role, repo=None):
        return next(entry for entry in self.call("context", repo=repo)["advisors"] if entry["role"] == role)

    def test_a_repo_replaces_a_role_only_the_shared_file_adds(self):
        self.shared("analytics: advisor-analytics-company | when a change touches tracking events")
        self.repo_brief("analytics: advisor-analytics-shop\nproduct: advisor-pm-shop")
        self.assertEqual(self.when_of("analytics"), {
            "role": "analytics", "agent": "advisor-analytics-shop", "when": "a change touches tracking events", "source": "repo",
        })
        self.assertEqual(self.call("context")["advisor_errors"], [])

    def test_a_replacement_keeps_the_description_of_the_layer_below_unless_it_has_its_own(self):
        self.shared("product: advisor-pm-company | when a change touches what shoppers pay")
        self.personal_brief("product: advisor-pm-shop\nqa: advisor-qa-shop | when a change touches checkout tests")
        self.assertEqual(self.when_of("product")["when"], "a change touches what shoppers pay")
        self.assertEqual(self.when_of("qa")["when"], "a change touches checkout tests")
        self.assertEqual(self.when_of("product", repo=self.other)["agent"], "advisor-pm-company")

    def test_on_or_off_with_nothing_below_warns_and_keeps_the_rest(self):
        self.agent(self.config / "agents", "pm.md", "advisor-pm-shop")
        self.shared("analytics: advisor-analytics-company | when a change touches tracking events\ndesign: on")
        shared = self.data / "advisors.md"
        for line, value in (("analytics: off", "off"), ("analytics: on", "on"), ("analitics: on", "on")):
            with self.subTest(line=line):
                path = self.personal_brief(f"{line}\nproduct: advisor-pm-shop")
                role = line.split(":")[0]
                shared.write_text("<!-- clone-advisors\ndesign: on\n-->\n", encoding="utf-8")
                advisors, context = self.advisors()
                self.assertEqual((advisors["product"], context["advisor_errors"]), (("advisor-pm-shop", "personal"), []))
                self.assertEqual(context["advisor_warnings"], [
                    f"{shared}:2: design: nothing to switch on, because no layer below this one defines design",
                    f"{path}:5: {role}: nothing to switch {value}, because no layer below this one defines {role}",
                ])

    def test_removing_a_shared_role_keeps_the_briefs_that_switched_it_off(self):
        self.agent(self.config / "agents", "pm.md", "advisor-pm-shop")
        shared = self.shared("analytics: advisor-analytics-company | when a change touches tracking events")
        self.personal_brief("analytics: off\nproduct: advisor-pm-shop")
        self.assertEqual(self.call("context")["advisors_off"], [{"role": "analytics", "source": "personal"}])
        shared.write_text("# Analytics moved into each repo's brief.\n", encoding="utf-8")
        advisors, context = self.advisors()
        self.assertEqual((advisors["product"], context["advisors_off"], context["advisor_errors"]),
                         (("advisor-pm-shop", "personal"), [], []))
        self.assertEqual(len(context["advisor_warnings"]), 1)
        self.assertIn("analytics: nothing to switch off", context["advisor_warnings"][0])

    def test_on_with_nothing_to_cancel_keeps_the_lower_advisor_and_warns(self):
        self.agent(self.config / "agents", "pm.md", "advisor-pm-company")
        self.shared("product: advisor-pm-company")
        path = self.personal_brief("product: on")
        advisors, context = self.advisors()
        self.assertEqual(advisors["product"], ("advisor-pm-company", "shared"))
        self.assertEqual(context["advisor_warnings"], [f"{path}:5: product: on cancels nothing; using shared advisor-pm-company"])

    def test_one_repos_brief_never_affects_another_repo(self):
        self.personal_brief("analytics: advisor-analytics-x | when a change touches tracking events\nux: off\nproduct: advisor-pm-shop")
        context = self.call("context", repo=self.other)
        self.assertEqual(context["briefs"], [])
        self.assertEqual([(entry["agent"], entry["source"]) for entry in context["advisors"]],
                         [(f"clone:{role}", "built-in") for role in ("engineering", "qa", "ux", "product", "scope", "risk")])
        self.assertEqual((context["advisors_off"], context["advisor_warnings"]), ([], []))

    BUILT_INS = [(role, f"clone:{role}", "built-in") for role in ("engineering", "qa", "ux", "product", "scope", "risk")]

    def assert_built_ins_only(self, context, errors):
        """A malformed block leaves both advisor files unapplied, while the rest of context loads as usual."""
        self.assertEqual([(entry["role"], entry["agent"], entry["source"]) for entry in context["advisors"]], self.BUILT_INS)
        self.assertEqual((context["advisors_off"], context["advisor_warnings"]), ([], []))
        self.assertEqual(sorted(context["advisor_errors"]), sorted(errors))

    def approve_rules(self):
        """An active global preference and an active permission for this repo."""
        preference = self.propose(scope="global")
        self.approve(preference)
        permission = self.call("propose", "--input", self.payload([self.permission()]))["new"][0]["id"]
        self.approve(permission)
        return preference, permission

    def test_a_malformed_repo_brief_keeps_preferences_permissions_and_briefs_and_uses_built_ins(self):
        self.git("init", "-q")
        preference, permission = self.approve_rules()
        personal = self.personal_brief("product: advisor-pm-mine")
        path = self.repo_brief("\n".join((
            "# Lines 5 to 10, 12 and 13 are each wrong in one way; lines 11 and 14 are valid but unused.",
            "UX: off",
            "qa",
            "ux: off | when never",
            "product: advisor-pm-shop | why not",
            "analytics: advisor-analytics-x",
            "scope: two words",
            "risk: off",
            "risk: on",
            "ux: Off",
            "engineering: advisor-eng-shop",
        )))
        self.shared("product: advisor-pm-company")
        context = self.call("context")
        self.assertEqual(([item["id"] for item in context["preferences"]], [item["id"] for item in context["permissions"]]),
                         ([preference], [permission]))
        self.assertEqual(context["briefs"], [{"path": str(personal), "source": "personal"}, {"path": str(path), "source": "repo"}])
        self.assert_built_ins_only(context, [
            f"{path}:5: expected 'role: agent', 'role: off' or 'role: on', with a lowercase role name",
            f"{path}:6: expected 'role: agent', 'role: off' or 'role: on', with a lowercase role name",
            f"{path}:7: ux: off takes no '| when'",
            f"{path}:8: product: after '|' write 'when <what this advisor covers>'",
            f"{path}:9: analytics is a new role, so it needs '| when <what this advisor covers>'",
            f"{path}:10: scope: 'two words' is not on, off or an agent name",
            f"{path}:12: risk is listed twice in this block",
            f"{path}:13: ux: write off in lowercase",
        ])

    def test_on_and_off_must_be_lowercase(self):
        path = self.personal_brief("ux: Off\nqa: OFF | when never\nproduct: On")
        self.assert_built_ins_only(self.call("context"), [
            f"{path}:5: ux: write off in lowercase",
            f"{path}:6: qa: write off in lowercase",
            f"{path}:7: product: write on in lowercase",
        ])

    def test_a_malformed_shared_file_leaves_every_repo_on_built_ins(self):
        preference, permission = self.approve_rules()
        # Both files also hold lines that warn when applied, and the fallback must not pass those warnings on.
        self.personal_brief("qa: off\nanalytics: advisor-analytics-x | when a change touches tracking events\nproduct: on")
        self.personal_brief("ux: off", repo=self.other, name="other.md")
        shared = self.shared("product: advisor-pm-company\nux: of f\ndesign: on")
        problem = f"{shared}:5: ux: 'of f' is not on, off or an agent name"
        context = self.call("context")
        self.assertEqual(([item["id"] for item in context["preferences"]], [item["id"] for item in context["permissions"]]),
                         ([preference], [permission]))
        self.assert_built_ins_only(context, [problem])
        other = self.call("context", repo=self.other)
        self.assertEqual([item["id"] for item in other["preferences"]], [preference])
        self.assert_built_ins_only(other, [problem])

    def test_a_malformed_block_shape_is_listed_and_unapplied(self):
        project = self.call("context")["project"]
        path = self.data / "projects" / "shop.md"
        path.parent.mkdir(parents=True)
        header = f"<!-- clone-scope: {project} -->\n"
        for body, problems in (
            ("<!-- clone-advisors ux: off -->\n", [
                f"{path}:2: the opening line must be exactly <!-- clone-advisors",
                f"{path}:2: the clone-advisors block has no closing --> line",
            ]),
            ("<!-- clone-advisors\nux: off\n", [f"{path}:2: the clone-advisors block has no closing --> line"]),
            ("<!-- clone-advisors\nux: off\n-->\n<!-- clone-advisors\nqa: off\n-->\n",
             [f"{path}:5: a second clone-advisors block; keep one per file"]),
            ("<!-- clone-advisors\nux: off -->\n", [
                f"{path}:2: the clone-advisors block has no closing --> line",
                f"{path}:3: ux: 'off -->' is not on, off or an agent name",
            ]),
        ):
            with self.subTest(problems=problems):
                path.write_text(header + body, encoding="utf-8")
                self.assert_built_ins_only(self.call("context"), problems)

    def test_repo_agents_are_found_at_the_top_of_the_repo(self):
        self.git("init", "-q")
        (self.repo / "app").mkdir()
        self.agent(self.repo / ".claude" / "agents", "analytics.md", "advisor-analytics-x")
        self.personal_brief("analytics: advisor-analytics-x | when a change touches tracking events")
        context = self.call("context", repo=self.repo / "app")
        self.assertEqual((context["advisors"][-1]["agent"], context["advisor_warnings"]), ("advisor-analytics-x", []))

    def test_without_claude_config_dir_agents_come_from_the_home_folder(self):
        home = self.base / "home"
        env = {key: value for key, value in self.env.items() if key != "CLAUDE_CONFIG_DIR"}
        env["HOME"] = str(home)
        self.personal_brief("product: advisor-pm-shop")
        self.assertIn(f"in {home / '.claude' / 'agents'} or", self.call("context", env=env)["advisor_warnings"][0])
        self.agent(home / ".claude" / "agents", "pm.md", "advisor-pm-shop")
        self.assertEqual(self.call("context", env=env)["advisor_warnings"], [])

    def test_the_docs_brief_and_advisor_examples_load(self):
        pages = "".join((ROOT / "docs" / page).read_text(encoding="utf-8") for page in ("briefs.md", "advisors.md"))
        loaded = []
        for heading, body in re.findall(r"^#{2,3} ([^\n]+)\n(.*?)(?=^#{2,3} |\Z)", pages, re.S | re.M):
            for example in re.findall(r"```markdown\n(.*?)```", body, re.S):
                if example.startswith("---"):
                    continue  # An agent file, not a brief.
                number = len(loaded)
                with self.subTest(heading=heading, example=number):
                    repo, data = self.base / f"docs repo {number}", self.base / f"docs data {number}"
                    repo.mkdir()
                    if heading == "Shared defaults":
                        path, source = data / "advisors.md", "shared"
                    elif "<!-- clone-scope:" in example:
                        # Point the brief at the test folder, or Clone would never load it.
                        path, source = data / "projects" / "shop.md", "personal"
                        project = self.call("context", repo=repo, data=data)["project"]
                        example = re.sub(r"<!-- clone-scope: .*? -->", f"<!-- clone-scope: {project} -->", example)
                    else:
                        path, source = repo / ".claude" / "clone.md", "repo"
                    path.parent.mkdir(parents=True)
                    path.write_text(example, encoding="utf-8")
                    context = self.call("context", repo=repo, data=data)
                    self.assertEqual(context["advisor_errors"], [])
                    if source != "shared":
                        self.assertEqual(context["briefs"], [{"path": str(path), "source": source}])
                    settings = "<!-- clone-advisors" in example
                    if settings:
                        self.assertIn(source, {entry["source"] for entry in context["advisors"] + context["advisors_off"]})
                    # A typo such as "ux: offf" reads as an agent name and switches nothing off, so check what each example turns off.
                    off = sorted(entry["role"] for entry in context["advisors_off"] if entry["source"] == source)
                    loaded.append((source, settings, off))
        self.assertEqual(sorted(loaded), [
            ("personal", False, []), ("repo", False, []), ("repo", True, ["ux"]), ("shared", True, ["ux"]),
        ])

    def test_fenced_examples_are_not_settings(self):
        example = "<!-- clone-advisors\nux: off\n-->"
        self.shared(f"qa: off\n-->\n\nFor example:\n\n```markdown\n{example}\n```\n\n~~~\n{example}\n~~~\n<!-- unused")
        project = self.call("context")["project"]
        brief = self.data / "projects" / "shop.md"
        brief.parent.mkdir(parents=True)
        brief.write_text(f"<!-- clone-scope: {project} -->\nAn idea for later:\n\n```\n{example}\n```\n", encoding="utf-8")
        context = self.call("context")
        self.assertEqual((context["advisors_off"], context["advisor_errors"]), ([{"role": "qa", "source": "shared"}], []))

    def test_a_near_miss_opening_line_is_reported(self):
        project = self.call("context")["project"]
        path = self.data / "projects" / "shop.md"
        path.parent.mkdir(parents=True)
        for opening in ("<!--clone-advisors", "<!-- Clone-advisors", "<!-- clone-advisor"):
            with self.subTest(opening=opening):
                path.write_text(f"<!-- clone-scope: {project} -->\n{opening}\nux: off\n-->\n", encoding="utf-8")
                self.assert_built_ins_only(self.call("context"), [
                    f"{path}:2: the opening line must be exactly <!-- clone-advisors",
                ])

    def assert_unreadable_is_an_advisor_error(self, culprit, repo=None):
        context = self.call("context", repo=repo)
        self.assertEqual((len(context["preferences"]), len(context["permissions"])), (1, 1))
        self.assertTrue(context["briefs"])
        self.assertEqual([(entry["role"], entry["agent"], entry["source"]) for entry in context["advisors"]], self.BUILT_INS)
        self.assertEqual(len(context["advisor_errors"]), 1)
        self.assertTrue(context["advisor_errors"][0].startswith(f"{culprit}: can't read it: "), context["advisor_errors"])

    def test_an_unreadable_shared_file_is_an_advisor_error(self):
        self.approve_rules()
        self.personal_brief("ux: off")
        shared = self.data / "advisors.md"
        for name, make in (("not UTF-8", lambda: shared.write_bytes("# Caf\xe9 notes\n".encode("latin-1"))),
                           ("a folder", shared.mkdir)):
            with self.subTest(name):
                make()
                self.assert_unreadable_is_an_advisor_error(shared)
                if shared.is_dir():
                    shared.rmdir()
                else:
                    shared.unlink()

    def test_an_unreadable_agent_file_or_folder_is_an_advisor_error(self):
        self.approve_rules()
        self.personal_brief("analytics: advisor-analytics-x | when a change touches tracking events")
        broken = self.config / "agents" / "broken.md"
        broken.parent.mkdir(parents=True)
        broken.write_bytes("---\nname: caf\xe9\n---\n".encode("latin-1"))
        self.assert_unreadable_is_an_advisor_error(broken)
        broken.unlink()
        if os.geteuid() == 0:
            self.skipTest("root can read a folder without permissions")
        # Only the agents folder: an unreadable .claude folder hides the repo brief, which is reported first.
        folder = self.repo / ".claude" / "agents"
        folder.mkdir(parents=True)
        folder.chmod(0)
        self.addCleanup(folder.chmod, 0o755)
        self.assert_unreadable_is_an_advisor_error(folder)

    def test_missing_agents_are_warnings_matched_by_frontmatter_name(self):
        self.agent(self.config / "agents", "pm.md", "advisor-pm-shop")
        self.agent(self.repo / ".claude" / "agents", "analytics.md", "advisor-analytics-x")
        self.agent(self.config / "agents", "advisor-qa-shop.md", "a-different-name")
        path = self.personal_brief("\n".join((
            "product: advisor-pm-shop",
            "analytics: advisor-analytics-x | when a change touches tracking events",
            "qa: advisor-qa-shop",
            "scope: clone:scope",
        )))
        advisors, context = self.advisors()
        self.assertEqual(advisors["qa"], ("advisor-qa-shop", "personal"))
        self.assertEqual(context["advisor_warnings"], [
            f"{path}:7: qa: no agent named advisor-qa-shop in {self.config / 'agents'} or {self.repo / '.claude' / 'agents'};"
            " it may still come from --agents or managed settings",
        ])
        self.assertEqual(self.advisors(repo=self.other)[1]["advisor_warnings"], [])

    def test_the_current_checkout_s_repo_brief_applies_from_any_folder_in_it(self):
        self.git("init", "-q")
        self.git("remote", "add", "origin", "git@example.com:team/shop.git")
        (self.repo / "app").mkdir()
        path = self.repo / ".claude" / "clone.md"
        path.parent.mkdir()
        # Its place ties the file to the repo, so a clone-scope header naming another project changes nothing.
        path.write_text("<!-- clone-scope: project:example.com/someone/else -->\n<!-- clone-advisors\nux: off\n-->\n",
                        encoding="utf-8")
        context = self.call("context", repo=self.repo / "app")
        self.assertEqual(context["briefs"], [{"path": str(path), "source": "repo"}])
        self.assertEqual((context["advisors_off"], context["advisor_errors"]), ([{"role": "ux", "source": "repo"}], []))

    def test_a_worktree_without_its_own_brief_reads_the_main_checkout_s(self):
        worktree = self.checkout_with_worktree()
        path = self.repo_brief("ux: off")
        # Ignored, so the linked worktree has no copy of it.
        self.assertFalse((worktree / ".claude" / "clone.md").exists())
        context = self.call("context", repo=worktree)
        self.assertEqual(context["briefs"], [{"path": str(path), "source": "repo"}])
        self.assertEqual(context["advisors_off"], [{"role": "ux", "source": "repo"}])

    def test_a_worktree_with_its_own_claude_folder_but_no_brief_reads_the_main_checkout_s(self):
        self.git("init", "-q")
        # The repo shares one file under .claude/, so every worktree gets a .claude folder without a brief.
        (self.repo / ".gitignore").write_text(".claude/*\n!.claude/settings.json\n", encoding="utf-8")
        (self.repo / ".claude").mkdir()
        (self.repo / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")
        self.git("add", ".gitignore", ".claude/settings.json")
        self.commit()
        worktree = self.base / "shop-feature"
        self.git("worktree", "add", "-q", "-b", "feature", str(worktree))
        path = self.repo_brief("ux: off")
        self.assertEqual(((worktree / ".claude").is_dir(), (worktree / ".claude" / "clone.md").exists()), (True, False))
        context = self.call("context", repo=worktree)
        self.assertEqual(context["briefs"], [{"path": str(path), "source": "repo"}])
        self.assertEqual(context["advisors_off"], [{"role": "ux", "source": "repo"}])

    def test_in_a_bare_repo_the_worktrees_share_the_brief_in_the_bare_folder(self):
        self.git("init", "-q")
        self.commit()
        bare, worktree = self.base / "shop.git", self.base / "shop-feature"
        self.git("clone", "-q", "--bare", str(self.repo), str(bare))
        self.git("worktree", "add", "-q", "-b", "feature", str(worktree), repo=bare)
        path = self.repo_brief("ux: off", top=bare)
        context = self.call("context", repo=worktree)
        self.assertEqual(context["briefs"], [{"path": str(path), "source": "repo"}])
        self.assertEqual(context["advisors_off"], [{"role": "ux", "source": "repo"}])

    def test_a_brief_in_the_current_checkout_beats_the_main_checkout_s(self):
        worktree = self.checkout_with_worktree()
        self.repo_brief("ux: off")
        # The feature branch commits its own brief, with the exception a team adds to share it.
        (worktree / ".gitignore").write_text(".claude/*\n!.claude/clone.md\n", encoding="utf-8")
        own = self.repo_brief("qa: off", top=worktree)
        self.git("add", ".gitignore", ".claude/clone.md", repo=worktree)
        self.commit(repo=worktree)
        context = self.call("context", repo=worktree)
        self.assertEqual(context["briefs"], [{"path": str(own), "source": "repo"}])
        self.assertEqual(context["advisors_off"], [{"role": "qa", "source": "repo"}])
        self.assertEqual(self.call("context")["advisors_off"], [{"role": "ux", "source": "repo"}])

    def test_a_personal_brief_layers_on_top_of_the_repo_brief(self):
        worktree = self.checkout_with_worktree()
        for name in ("advisor-pm-team", "advisor-pm-mine"):
            self.agent(self.config / "agents", f"{name}.md", name)
        repo = self.repo_brief("product: advisor-pm-team\nqa: off\nux: off")
        personal = self.personal_brief("product: advisor-pm-mine\nux: on")
        for checkout in (self.repo, worktree):
            with self.subTest(checkout=checkout.name):
                advisors, context = self.advisors(repo=checkout)
                self.assertEqual(context["briefs"], [
                    {"path": str(personal), "source": "personal"}, {"path": str(repo), "source": "repo"},
                ])
                self.assertEqual((advisors["product"], advisors["ux"]), (("advisor-pm-mine", "personal"), ("clone:ux", "built-in")))
                self.assertEqual(context["advisors_off"], [{"role": "qa", "source": "repo"}])
                self.assertEqual((context["advisor_warnings"], context["advisor_errors"]), ([], []))

    def test_without_a_repo_brief_the_personal_brief_resolves_as_before(self):
        worktree = self.checkout_with_worktree()
        self.agent(self.config / "agents", "pm.md", "advisor-pm-shop")
        # A .claude folder with other things in it, as many repos have, is not a brief.
        (self.repo / ".claude" / "skills").mkdir(parents=True)
        path = self.personal_brief("product: advisor-pm-shop\nux: off")
        expected = [(role, f"clone:{role}", when, "built-in") for role, when in (
            ("engineering", "Code structure, boundaries, dependencies, state, concurrency, failure paths"),
            ("qa", "Test strategy, test levels, determinism, edge cases, manual QA"),
            ("product", "What users should see or be able to do"),
            ("scope", "Fix now, own commit, split or defer"),
            ("risk", "What could break: dependents, contracts, data, security, privacy, rollout"),
        )]
        expected[2] = ("product", "advisor-pm-shop", "What users should see or be able to do", "personal")
        for checkout in (self.repo, worktree):
            with self.subTest(checkout=checkout.name):
                context = self.call("context", repo=checkout)
                self.assertEqual(context["briefs"], [{"path": str(path), "source": "personal"}])
                self.assertEqual([(entry["role"], entry["agent"], entry["when"], entry["source"])
                                  for entry in context["advisors"]], expected)
                self.assertEqual(context["advisors_off"], [{"role": "ux", "source": "personal"}])
                self.assertEqual((context["advisor_warnings"], context["advisor_errors"]), ([], []))

    def test_advisor_settings_merge_personal_then_repo_then_shared_then_built_in(self):
        self.git("init", "-q")
        for name in ("advisor-pm-company", "advisor-pm-team", "advisor-pm-mine", "advisor-qa-company", "advisor-qa-team",
                     "advisor-eng-company"):
            self.agent(self.config / "agents", f"{name}.md", name)
        self.shared("product: advisor-pm-company | when a change touches what shoppers pay\nqa: advisor-qa-company\n"
                    "engineering: advisor-eng-company\nrisk: off")
        self.repo_brief("product: advisor-pm-team\nqa: advisor-qa-team\nrisk: on\nscope: off")
        self.personal_brief("product: advisor-pm-mine\nscope: on\nux: off")
        advisors, context = self.advisors()
        self.assertEqual(advisors, {
            "product": ("advisor-pm-mine", "personal"),
            "qa": ("advisor-qa-team", "repo"),
            "engineering": ("advisor-eng-company", "shared"),
            # The repo brief's on cancels the shared off, and the personal on cancels the repo brief's off.
            "risk": ("clone:risk", "built-in"),
            "scope": ("clone:scope", "built-in"),
        })
        self.assertEqual(self.when_of("product")["when"], "a change touches what shoppers pay")
        self.assertEqual(context["advisors_off"], [{"role": "ux", "source": "personal"}])
        self.assertEqual((context["advisor_warnings"], context["advisor_errors"]), ([], []))

    def test_an_on_or_off_that_changes_nothing_in_either_brief_warns_with_its_file_and_line(self):
        self.git("init", "-q")
        repo = self.repo_brief("design: on\nqa: off")
        personal = self.personal_brief("ux: on")
        context = self.call("context")
        self.assertEqual(context["advisor_warnings"], [
            f"{repo}:4: design: nothing to switch on, because no layer below this one defines design",
            f"{personal}:5: ux: on cancels nothing; using built-in clone:ux",
        ])
        self.assertEqual((context["advisors_off"], context["advisor_errors"]), ([{"role": "qa", "source": "repo"}], []))

    def test_an_unreadable_repo_brief_is_an_advisor_error_with_no_fallback(self):
        if os.geteuid() == 0:
            self.skipTest("root can read a folder without permissions")
        worktree = self.checkout_with_worktree()
        self.approve_rules()
        self.repo_brief("ux: off")
        folder = worktree / ".claude"
        folder.mkdir()
        folder.chmod(0)
        self.addCleanup(folder.chmod, 0o755)
        # Clone can't tell whether the worktree has its own brief, so it reports it instead of reading the main one.
        self.assert_unreadable_is_an_advisor_error(folder / "clone.md", repo=worktree)

    def test_an_unreadable_file_among_the_personal_briefs_is_an_advisor_error_not_a_failure(self):
        self.git("init", "-q")
        self.approve_rules()
        personal = self.personal_brief("product: advisor-pm-mine")
        repo = self.repo_brief("ux: off")
        # Another project's brief: Clone can't read its header, so it can't rule out that it is this repo's.
        other = self.data / "projects" / "other.md"
        cases = [
            ("not UTF-8", lambda: other.write_bytes("<!-- clone-scope: project:example.com/team/other -->\n# Caf\xe9\n"
                                                    .encode("latin-1"))),
            ("a dangling symlink", lambda: other.symlink_to(self.base / "moved.md")),
            ("a folder", other.mkdir),
        ]
        if os.geteuid() != 0:
            cases.append(("permission denied", lambda: (other.write_text("# Other\n", encoding="utf-8"), other.chmod(0))))
        for name, make in cases:
            with self.subTest(name):
                make()
                self.assert_unreadable_is_an_advisor_error(other)
                self.assertEqual(self.call("context")["briefs"], [
                    {"path": str(personal), "source": "personal"}, {"path": str(repo), "source": "repo"},
                ])
                if other.is_dir() and not other.is_symlink():
                    other.rmdir()
                else:
                    other.unlink()

    def test_an_unreadable_personal_brief_for_this_repo_keeps_the_repo_brief(self):
        if os.geteuid() == 0:
            self.skipTest("root can read a file without permissions")
        self.git("init", "-q")
        self.approve_rules()
        personal = self.personal_brief("ux: on")
        repo = self.repo_brief("qa: off")
        personal.chmod(0)
        self.addCleanup(personal.chmod, 0o644)
        self.assert_unreadable_is_an_advisor_error(personal)
        self.assertEqual(self.call("context")["briefs"], [{"path": str(repo), "source": "repo"}])

    def test_an_unreadable_projects_folder_is_an_advisor_error(self):
        if os.geteuid() == 0:
            self.skipTest("root can read a folder without permissions")
        self.approve_rules()
        self.repo_brief("ux: off")
        folder = self.data / "projects"
        folder.mkdir()
        folder.chmod(0)
        self.addCleanup(folder.chmod, 0o755)
        self.assert_unreadable_is_an_advisor_error(folder)

    def test_hidden_files_among_the_personal_briefs_are_skipped(self):
        path = self.personal_brief("ux: off")
        # An editor's lock symlink while the brief has unsaved changes, and a hidden backup with the same header.
        (path.parent / ".#shop.md").symlink_to(self.base / "editor@host.12345")
        (path.parent / ".shop.md").write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
        context = self.call("context")
        self.assertEqual(context["briefs"], [{"path": str(path), "source": "personal"}])
        self.assertEqual((context["advisors_off"], context["advisor_errors"]), ([{"role": "ux", "source": "personal"}], []))

    def test_two_personal_briefs_for_one_repo_are_reported_and_neither_is_read(self):
        self.git("init", "-q")
        preference, permission = self.approve_rules()
        original = self.personal_brief("qa: off", name="shop.md")
        copy = self.personal_brief("ux: off", name="shop copy.md")
        context = self.call("context")
        self.assertEqual(context["advisor_errors"], [
            f"{copy}, {original}: each has the clone-scope header for {context['project']};"
            " Clone reads neither until you keep one",
        ])
        self.assertEqual(context["briefs"], [])
        self.assertEqual([(entry["role"], entry["agent"], entry["source"]) for entry in context["advisors"]], self.BUILT_INS)
        self.assertEqual((context["advisors_off"], context["advisor_warnings"]), ([], []))
        self.assertEqual(([item["id"] for item in context["preferences"]], [item["id"] for item in context["permissions"]]),
                         ([preference], [permission]))

    def test_three_personal_briefs_for_one_repo_are_all_named(self):
        paths = [self.personal_brief("ux: off", name=name) for name in ("a.md", "b.md", "c.md")]
        context = self.call("context")
        self.assertEqual(context["advisor_errors"], [
            f"{paths[0]}, {paths[1]}, {paths[2]}: each has the clone-scope header for {context['project']};"
            " Clone reads none of them until you keep one",
        ])
        self.assertEqual((context["briefs"], context["advisors_off"]), ([], []))

    def test_duplicate_personal_briefs_leave_the_repo_brief_and_shared_settings_applied(self):
        self.git("init", "-q")
        self.approve_rules()
        for name in ("advisor-pm-team", "advisor-pm-mine"):
            self.agent(self.config / "agents", f"{name}.md", name)
        self.shared("qa: off")
        repo = self.repo_brief("product: advisor-pm-team\nux: off")
        original = self.personal_brief("product: advisor-pm-mine\nux: on", name="shop.md")
        copy = self.personal_brief("product: advisor-pm-mine\nux: on", name="shop-draft.md")
        advisors, context = self.advisors()
        self.assertEqual(context["briefs"], [{"path": str(repo), "source": "repo"}])
        self.assertEqual(advisors["product"], ("advisor-pm-team", "repo"))
        self.assertEqual(context["advisors_off"], [{"role": "qa", "source": "shared"}, {"role": "ux", "source": "repo"}])
        self.assertEqual(context["advisor_errors"], [
            f"{copy}, {original}: each has the clone-scope header for {context['project']};"
            " Clone reads neither until you keep one",
        ])
        self.assertEqual((len(context["preferences"]), len(context["permissions"]), context["advisor_warnings"]), (1, 1, []))

    def test_a_worktree_whose_claude_is_a_file_reads_the_main_checkout_s_brief(self):
        worktree = self.checkout_with_worktree()
        path = self.repo_brief("ux: off")
        (worktree / ".claude").write_text("not a folder\n", encoding="utf-8")
        context = self.call("context", repo=worktree)
        self.assertEqual(context["briefs"], [{"path": str(path), "source": "repo"}])
        self.assertEqual((context["advisors_off"], context["advisor_errors"]), ([{"role": "ux", "source": "repo"}], []))

    def test_a_repo_brief_never_affects_another_checkout(self):
        unrelated = self.base / "unrelated"
        unrelated.mkdir()
        for repo in (self.repo, self.other, unrelated):
            self.git("init", "-q", repo=repo)
        # A separate clone of the same project shares the personal brief and rules, but not this checkout's file.
        for repo in (self.repo, self.other):
            self.git("remote", "add", "origin", "git@example.com:team/shop.git", repo=repo)
        self.repo_brief("ux: off\nanalytics: advisor-analytics-x | when a change touches tracking events")
        for repo in (self.other, unrelated):
            with self.subTest(repo=repo.name):
                context = self.call("context", repo=repo)
                self.assertEqual(context["briefs"], [])
                self.assertEqual([(entry["role"], entry["agent"], entry["source"]) for entry in context["advisors"]],
                                 self.BUILT_INS)
                self.assertEqual((context["advisors_off"], context["advisor_warnings"]), ([], []))

    def test_outside_git_the_folder_itself_is_the_top(self):
        path = self.repo_brief("ux: off")
        (self.repo / "notes").mkdir()
        self.assertEqual(self.call("context")["briefs"], [{"path": str(path), "source": "repo"}])
        for folder in (self.repo / "notes", self.other):
            with self.subTest(folder=folder.name):
                context = self.call("context", repo=folder)
                self.assertEqual((context["briefs"], context["advisors_off"]), ([], []))


if __name__ == "__main__":
    unittest.main()
