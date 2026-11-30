#!/usr/bin/env python3
"""Local preferences and project context for the Clone plugin."""
import argparse
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


def git(cwd, *args):
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args], capture_output=True, text=True,
            check=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


def project_scope(cwd):
    cwd = Path(cwd).resolve()
    origin = git(cwd, "remote", "get-url", "origin")
    if "://" in origin:
        remote = urlsplit(origin)
        host, path = remote.hostname, remote.path
        if host and remote.port:
            host += f":{remote.port}"
    else:
        ssh = re.fullmatch(r"(?:[^@/]+@)?([^:/]+):(.+)", origin)
        host, path = ssh.groups() if ssh else (None, "")
    if host and path.strip("/"):
        return f"project:{host.lower()}/{path.strip('/').removesuffix('.git')}"

    main_worktree = git(cwd, "worktree", "list", "--porcelain", "-z").split("\0", 1)[0]
    if main_worktree.startswith("worktree "):
        cwd = Path(main_worktree.removeprefix("worktree ")).resolve()
    return "path:" + str(cwd)


def project_brief(data_dir, project):
    header = f"<!-- clone-scope: {project} -->"
    matches = [
        path for path in sorted((data_dir / "projects").glob("*.md"))
        if header in path.read_text(encoding="utf-8").splitlines()
    ]
    if len(matches) > 1:
        raise ValueError("multiple project briefs match " + project)
    return str(matches[0]) if matches else None


def required_text(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be nonempty text")
    return value.strip()


def scope_for(value, project):
    if value == "project":
        return project
    if value == "global":
        return value
    raise ValueError("scope must be project or global")


def normalized(text):
    return " ".join(text.casefold().split())


class Profile:
    def __init__(self, data_dir):
        self.directory = Path(data_dir).expanduser().resolve()
        self.file = self.directory / "profile.json"

    def read(self):
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"version": 1, "preferences": []}
        if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("preferences"), list):
            raise ValueError("unsupported or invalid profile format")
        return data

    @contextlib.contextmanager
    def edit(self):
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (self.directory / ".profile.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            data = self.read()
            yield data["preferences"]
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", prefix=".profile-", dir=self.directory, delete=False
            ) as output:
                temporary = Path(output.name)
                try:
                    json.dump(data, output, indent=2, ensure_ascii=False)
                    output.write("\n")
                    output.close()
                    os.replace(temporary, self.file)
                finally:
                    temporary.unlink(missing_ok=True)

    def context(self, project):
        return {
            "project": project,
            "brief": project_brief(self.directory, project),
            "preferences": [
                {"text": item["text"], "scope": item["scope"]}
                for item in self.read()["preferences"]
                if item["status"] == "active" and item["scope"] in {"global", project}
            ],
        }

    def pending(self):
        return [item for item in self.read()["preferences"] if item["status"] == "pending"]

    def notice(self):
        if not self.file.exists():
            return {"waiting": 0}
        with self.edit() as records:
            pending = [item for item in records if item["status"] == "pending"]
            new = [item for item in pending if not item["reminded"]]
            for item in new:
                item["reminded"] = True
            return {"waiting": len(pending) if new else 0}

    def propose(self, proposals, project, session):
        if not isinstance(proposals, list):
            raise ValueError("the proposal input must be a JSON array")
        candidates = []
        for proposal in proposals:
            if not isinstance(proposal, dict):
                raise ValueError("each proposal must be an object")
            evidence = proposal.get("evidence")
            if not isinstance(evidence, list) or not evidence or not all(isinstance(item, dict) for item in evidence):
                raise ValueError("each proposal needs evidence from the human's choices")
            candidates.append({
                "text": required_text(proposal, "text"),
                "scope": scope_for(proposal.get("scope", "project"), project),
                "project": project,
                "why": required_text(proposal, "why"),
                "evidence": [
                    {"source": session, "question": required_text(item, "question"),
                     "answer": required_text(item, "answer")}
                    for item in evidence
                ],
            })

        added = []
        if not candidates:
            return {"new": added}
        with self.edit() as records:
            for candidate in candidates:
                text = normalized(candidate["text"])
                match = next((
                    item for item in records
                    if (item["scope"] == candidate["scope"] or item["scope"] == "global")
                    and text in {normalized(item["text"]), normalized(item["proposed_text"])}
                ), None)
                if match:
                    if match["status"] == "pending":
                        for evidence in candidate["evidence"]:
                            if evidence not in match["evidence"]:
                                match["evidence"].append(evidence)
                    continue
                item = {
                    **candidate, "id": f"p-{len(records) + 1}", "status": "pending", "reminded": False,
                    "proposed_text": candidate["text"],
                }
                records.append(item)
                added.append({"id": item["id"], "text": item["text"]})
        return {"new": added}

    def resolve(self, identifier, action, payload, session):
        if not isinstance(payload, dict):
            raise ValueError("the review input must be a JSON object")
        receipt = {"source": session, "quote": required_text(payload, "quote")}
        with self.edit() as records:
            item = next((entry for entry in records if entry["id"] == identifier), None)
            if item is None or item["status"] != "pending":
                raise ValueError(f"{identifier} is no longer a pending proposal")
            if action == "approve":
                if "text" in payload:
                    item["text"] = required_text(payload, "text")
                if "scope" in payload:
                    item["scope"] = scope_for(payload["scope"], item["project"])
                item["status"] = "active"
            elif action == "dismiss":
                item["status"] = "dismissed"
            else:
                raise ValueError("invalid review action")
            item["review"] = receipt
            return {"id": identifier, "status": item["status"], "text": item["text"], "scope": item["scope"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--session", help="source session for proposals and approvals")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("context", "pending", "notice"):
        commands.add_parser(name)
    proposal = commands.add_parser("propose")
    proposal.add_argument("--input", type=Path, required=True)
    review = commands.add_parser("resolve")
    review.add_argument("id")
    review.add_argument("--action", choices=("approve", "dismiss"), required=True)
    review.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()

    profile = Profile(args.data_dir)
    try:
        if args.command == "context":
            result = profile.context(project_scope(args.cwd))
        elif args.command == "pending":
            result = profile.pending()
        elif args.command == "notice":
            result = profile.notice()
        else:
            session = required_text(vars(args), "session")
            data = json.loads(args.input.read_text(encoding="utf-8"))
            if args.command == "propose":
                result = profile.propose(data, project_scope(args.cwd), session)
            else:
                result = profile.resolve(args.id, args.action, data, session)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"clone: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
