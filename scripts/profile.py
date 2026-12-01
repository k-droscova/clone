#!/usr/bin/env python3
"""Local preferences, standing permissions, predictions and project context for the Clone plugin."""
import argparse
import contextlib
import datetime
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit

VERSION = 2
KINDS = ("product", "architecture", "tests", "scope", "process", "learning", "other")
ORIGINS = ("explicit", "inferred")
RULE_STATUSES = ("pending", "active", "dismissed", "withdrawn", "revoked")
PREDICTION_STATUSES = ("waiting", "answered", "expired")
VERDICTS = ("hit", "miss", "needs-review")
SOURCES = ("grill", "import")
TABLES = {"preferences": "p-", "permissions": "d-"}
TYPES = {"preference": "preferences", "permission": "permissions"}
RULE_FIELDS = (
    "id", "text", "scope", "project", "kind", "origin", "status", "why", "conditions", "exclusions",
    "evidence", "approval", "dismissal", "revocation", "withdrawal_reason", "supersedes", "created", "updated",
)
PREDICTION_FIELDS = (
    "id", "session", "question", "lean", "why", "kind", "scope", "recommendation", "departed",
    "shown_before_answer", "source", "predicted_at", "status", "reply", "verdict", "answered_at",
)
# Each review action: the status it needs, the status it sets and the field that keeps the developer's reply.
TRANSITIONS = {
    "approve": ("pending", "active", "approval"),
    "dismiss": ("pending", "dismissed", "dismissal"),
    "revoke": ("active", "revoked", "revocation"),
}
REQUIRED_STATUS = {"pending": "is no longer a pending proposal", "active": "is not an active rule"}
# Stored beside the load format: the reminder flag and the wording a proposal had before an edited approval.
INTERNAL_FIELDS = ("reminded", "proposed_text")
EXPIRY = datetime.timedelta(days=30)
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3}|\.\d{6})?(?:[+-]\d{2}:\d{2}|Z)")
TIME_SHAPE = "an ISO 8601 time like 2026-01-05T09:00:00Z: seconds, an optional .fff or .ffffff, then Z or +HH:MM"
# A lettered option line: "A) …", "- **A** — …", "**Option B:** …" or "1. C) …"; not "A-B testing" or "B-tree".
OPTION = re.compile(r"(?m)^\W*(?:\d+[.)]\s*)?\W*(?:[Oo]ption\s+)?([A-Z])(?:\*\*)?\s*[).:\-–—](?=[\s*]|$)")
LETTERS = re.compile(r"[A-Za-z](?:\s*,\s*[A-Za-z])*")


def git(cwd, *args):
    try:
        result = subprocess.run(
            ["git", "-C", str(cwd), *args], capture_output=True, text=True,
            check=True, timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


# Nothing is at this path. Any other OSError means something is there that Clone can't read.
MISSING = (FileNotFoundError, NotADirectoryError)


def main_checkout(cwd):
    """The main checkout's folder: the first entry of git worktree list, or None outside Git."""
    first = git(cwd, "worktree", "list", "--porcelain", "-z").split("\0", 1)[0]
    return Path(first.removeprefix("worktree ")).resolve() if first.startswith("worktree ") else None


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
    return "path:" + str(main_checkout(cwd) or cwd)


REPO_BRIEF = Path(".claude", "clone.md")


def repo_brief(top, main_top):
    """The current checkout's .claude/clone.md, else the main checkout's, else None. A file Clone can't check
    counts as there, so the advisor settings report it instead of quietly reading the main checkout's."""
    for folder in filter(None, (top, main_top)):
        path = Path(folder) / REPO_BRIEF
        try:
            path.stat()
        except MISSING:
            continue
        except OSError:
            pass
        return path
    return None


def personal_brief(data_dir, project):
    """The data folder's brief for project, or None, then two lists of problems. The first has a problem for each
    file in projects/ that Clone can't read: any such file counts, because without its header Clone can't tell whose
    brief it is. The second names the files when two or more claim project: Clone reads none of them, and only that
    layer is left out. Hidden files, such as an editor's lock or backup files, are not briefs and are skipped."""
    folder, matches, problems = data_dir / "projects", [], []
    try:
        # listdir raises for a folder Clone can't read; glob hides that.
        names = sorted(os.listdir(folder))
    except MISSING:
        return None, problems, []
    except OSError as error:
        return None, [f"{folder}: can't read it: {error}"], []
    header = f"<!-- clone-scope: {project} -->"
    for name in names:
        path = folder / name
        if name.startswith(".") or not name.endswith(".md"):
            continue
        try:
            if header in path.read_text(encoding="utf-8").splitlines():
                matches.append(path)
        except (OSError, UnicodeDecodeError) as error:
            problems.append(f"{path}: can't read it: {error}")
    if len(matches) > 1:
        files = ", ".join(str(path) for path in matches)
        unread = "neither" if len(matches) == 2 else "none of them"
        return None, problems, [f"{files}: each has the clone-scope header for {project}; Clone reads {unread} until you keep one"]
    return (matches[0] if matches else None), problems, []


# Built-in advisors: role and when to ask it. The agent is clone:<role>. A test keeps this in step with the
# table in references/decisions.md.
BUILT_IN_ADVISORS = (
    ("engineering", "Code structure, boundaries, dependencies, state, concurrency, failure paths"),
    ("qa", "Test strategy, test levels, determinism, edge cases, manual QA"),
    ("ux", "Screens, states, copy, platform conventions, accessibility"),
    ("product", "What users should see or be able to do"),
    ("scope", "Fix now, own commit, split or defer"),
    ("risk", "What could break: dependents, contracts, data, security, privacy, rollout"),
)
SHARED_ADVISORS = "advisors.md"
ADVISORS_OPEN, ADVISORS_CLOSE = "<!-- clone-advisors", "-->"
# Any opening line that looks meant as a block, so a near miss is reported rather than ignored.
ADVISORS_NEAR = re.compile(r"<!--\s*clone-advisors?\b", re.I)
ROLE = re.compile(r"[a-z][a-z0-9-]*")
AGENT = re.compile(r"[A-Za-z0-9_.:-]+")


def advisor_lines(path):
    """The role lines of a file's one clone-advisors block as {role: line}, and every problem in it."""
    entries, problems = {}, []
    if path is None:
        return entries, problems
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except MISSING:
        return entries, problems
    except (OSError, UnicodeDecodeError) as error:
        return entries, [f"{path}: can't read it: {error}"]
    starts, fence = [], None
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            # Examples inside a fenced code block are documentation, not settings.
            fence = None if fence and stripped.startswith(fence) else (fence or stripped[:3])
        elif not fence and ADVISORS_NEAR.match(stripped):
            starts.append(number)
    if not starts:
        return entries, problems
    for extra in starts[1:]:
        problems.append(f"{path}:{extra}: a second clone-advisors block; keep one per file")
    first = starts[0]
    if lines[first - 1].strip() != ADVISORS_OPEN:
        problems.append(f"{path}:{first}: the opening line must be exactly {ADVISORS_OPEN}")
    end = next((number for number in range(first + 1, len(lines) + 1) if lines[number - 1].strip() == ADVISORS_CLOSE), None)
    if end is None:
        problems.append(f"{path}:{first}: the clone-advisors block has no closing {ADVISORS_CLOSE} line")
        end = len(lines) + 1
    for number in range(first + 1, end):
        line, where = lines[number - 1].strip(), f"{path}:{number}"
        if not line or line.startswith("#"):
            continue
        role, colon, rest = line.partition(":")
        role = role.strip()
        if not colon or not ROLE.fullmatch(role):
            problems.append(f"{where}: expected 'role: agent', 'role: off' or 'role: on', with a lowercase role name")
            continue
        value, bar, after = rest.partition("|")
        value, when = value.strip(), None
        if value.lower() in ("on", "off") and value not in ("on", "off"):
            problems.append(f"{where}: {role}: write {value.lower()} in lowercase")
            continue
        if bar:
            match = re.fullmatch(r"when\s+(\S.*)", after.strip())
            if not match:
                problems.append(f"{where}: {role}: after '|' write 'when <what this advisor covers>'")
                continue
            when = match.group(1).strip()
        if value in ("on", "off"):
            if bar:
                problems.append(f"{where}: {role}: {value} takes no '| when'")
                continue
        elif not AGENT.fullmatch(value):
            problems.append(f"{where}: {role}: '{value}' is not on, off or an agent name")
            continue
        if role in entries:
            problems.append(f"{where}: {role} is listed twice in this block")
            continue
        entries[role] = {"value": value, "when": when, "where": where}
    return entries, problems


def built_in_advisors():
    return [{"role": role, "agent": f"clone:{role}", "when": when, "source": "built-in"} for role, when in BUILT_IN_ADVISORS]


def advisor_summary(entry):
    return {key: entry[key] for key in ("role", "agent", "when", "source")}


def merge_advisors(layers):
    """Merge parsed (source, entries) layers, lowest first, over the built-ins, role by role. No file access.
    Returns the resolved entry per role, including switched-off ones, and the problems and warnings found."""
    history = {entry["role"]: [entry] for entry in built_in_advisors()}
    order, problems, warnings = list(history), [], []
    for source, entries in layers:
        for role, line in entries.items():
            stack, where, value = history.setdefault(role, []), line["where"], line["value"]
            if role not in order:
                order.append(role)
            below = next((entry for entry in reversed(stack) if not entry.get("off")), None)
            if value not in ("on", "off"):
                when = line["when"] or (below or {}).get("when")
                if when is None:
                    problems.append(f"{where}: {role} is a new role, so it needs '| when <what this advisor covers>'")
                else:
                    stack.append({"role": role, "agent": value, "when": when, "source": source, "where": where})
            elif below is None:
                # Like an on that cancels nothing: editing advisors.md must not break the briefs that mention a role.
                warnings.append(f"{where}: {role}: nothing to switch {value}, because no layer below this one defines {role}")
            elif value == "off":
                stack.append({"role": role, "off": True, "source": source})
            elif not stack[-1].get("off"):
                warnings.append(f"{where}: {role}: on cancels nothing; using {below['source']} {below['agent']}")
            else:
                stack.append(below)
    return [history[role][-1] for role in order if history[role]], problems, warnings


def agent_folders(repo_top):
    return (Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser() / "agents",
            Path(repo_top) / ".claude" / "agents")


def agent_names(folders):
    """The frontmatter names of the agent files in these folders (Claude Code finds agents by that name), and a
    problem for each folder or file that can't be read."""
    names, problems = set(), []
    for folder in folders:
        try:
            # stat and listdir raise for a folder Clone can't read; is_dir and glob hide that on newer Pythons.
            folder.stat()
            if not folder.is_dir():
                continue
            os.listdir(folder)
            paths = sorted(folder.rglob("*.md"))
        except MISSING:
            continue
        except OSError as error:
            problems.append(f"{folder}: can't read it: {error}")
            continue
        for path in paths:
            try:
                match = re.match(r"---\s*\n(.*?)\n---", path.read_text(encoding="utf-8"), re.S)
            except (OSError, UnicodeDecodeError) as error:
                problems.append(f"{path}: can't read it: {error}")
                continue
            for line in match.group(1).splitlines() if match else ():
                key, _, value = line.partition(":")
                if key.strip() == "name":
                    names.add(value.strip().strip("'\""))
    return names, problems


def unknown_agents(advisors, names, folders):
    """A warning for each advisor whose agent no agent file names. Plugin agents (with a ':') are skipped."""
    return [
        f"{entry['where']}: {entry['role']}: no agent named {entry['agent']} in {folders[0]} or {folders[1]};"
        " it may still come from --agents or managed settings"
        for entry in advisors
        if entry["source"] != "built-in" and ":" not in entry["agent"] and entry["agent"] not in names
    ]


def resolve_advisors(files, repo_top, problems=()):
    """The advisor blocks of files, given lowest first as (source, path), over the built-ins. A problem in any
    file, including one found before (problems), or in reading the agent folders, leaves every file's advisor
    settings unapplied: the built-ins stand, with every problem listed."""
    layers, problems = [], list(problems)
    for source, path in files:
        entries, found = advisor_lines(path)
        layers.append((source, entries))
        problems.extend(found)
    resolved, found, warnings = merge_advisors(layers)
    problems.extend(found)
    advisors = [entry for entry in resolved if not entry.get("off")]
    if not problems and any(entry["source"] != "built-in" and ":" not in entry["agent"] for entry in advisors):
        folders = agent_folders(repo_top)
        names, found = agent_names(folders)
        problems.extend(found)
        warnings.extend(unknown_agents(advisors, names, folders))
    if problems:
        # No partial merge: switched-off roles and warnings from settings that aren't applied would mislead.
        return {"advisors": built_in_advisors(), "advisors_off": [], "advisor_warnings": [], "advisor_errors": problems}
    return {
        "advisors": [advisor_summary(entry) for entry in advisors],
        "advisors_off": [{"role": entry["role"], "source": entry["source"]} for entry in resolved if entry.get("off")],
        "advisor_warnings": warnings,
        "advisor_errors": [],
    }


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def new_id(prefix):
    return prefix + secrets.token_hex(8)


def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def stored_time(value):
    """A valid time as Clone stores it: a trailing Z becomes +00:00, which Python 3.9 can read."""
    return value[:-1] + "+00:00" if isinstance(value, str) and value.endswith("Z") else value


def is_time(value):
    if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
        return False
    try:
        datetime.datetime.fromisoformat(stored_time(value))
    except ValueError:
        return False
    return True


def stored_times(rows):
    """Copies of validated records with every time in its stored form."""
    copies = []
    for row in rows:
        row = dict(row)
        for key in ("created", "updated", "predicted_at", "answered_at"):
            if key in row:
                row[key] = stored_time(row[key])
        for key in ("approval", "dismissal", "revocation"):
            if isinstance(row.get(key), dict):
                row[key] = dict(row[key], at=stored_time(row[key]["at"]))
        copies.append(row)
    return copies


def valid_scope(value):
    if value == "global":
        return True
    if not isinstance(value, str):
        return False
    if value.startswith("project:"):
        host, _, path = value[len("project:"):].partition("/")
        return bool(host and path.strip("/"))
    return value.startswith("path:") and Path(value[len("path:"):]).is_absolute()


def required_text(data, key):
    value = data.get(key)
    if not is_text(value):
        raise ValueError(f"{key} must be nonempty text")
    return value.strip()


def optional_text(data, key):
    value = data.get(key)
    if value is None:
        return None
    if not is_text(value):
        raise ValueError(f"{key} must be nonempty text when given")
    return value.strip()


def choice(data, key, allowed, default):
    value = data.get(key, default)
    if value not in allowed:
        raise ValueError(f"{key} must be one of: {', '.join(allowed)}")
    return value


def scope_for(value, project):
    if value == "project":
        if not project:
            raise ValueError("this record has no project; choose global scope")
        return project
    if value == "global":
        return value
    raise ValueError("scope must be project or global")


def normalized(text):
    return " ".join(text.casefold().split())


def revoked_twin(records, text, scope, item=None):
    """A revoked record with the same wording in an overlapping scope. A revoked rule never comes back."""
    wording = normalized(text)
    return next((
        old for old in records
        if old is not item and old["status"] == "revoked"
        and (old["scope"] == scope or "global" in (old["scope"], scope))
        and wording in {normalized(old["text"]), normalized(old.get("proposed_text") or old["text"])}
    ), None)


def letters(text):
    """The set of option letters in a plain reply such as "B" or "A, C", else None."""
    text = text.strip()
    return {letter.upper() for letter in re.findall(r"[A-Za-z]", text)} if LETTERS.fullmatch(text) else None


def verdict_for(lean, reply, options):
    """Plain option letters on both sides are a hit or a miss; a letter that isn't an option, or prose, needs review."""
    lean, reply = letters(lean), letters(reply)
    if lean is None or reply is None or not reply <= options:
        return "needs-review"
    return "hit" if lean == reply else "miss"


def status_of(prediction, moment):
    """Waiting predictions older than the expiry read as expired; nothing rewrites the file."""
    if prediction["status"] == "waiting":
        if moment - datetime.datetime.fromisoformat(prediction["predicted_at"]) > EXPIRY:
            return "expired"
    return prediction["status"]


def table_of(identifier):
    table = next((name for name, prefix in TABLES.items() if identifier.startswith(prefix)), None)
    if table is None:
        raise ValueError(f"{identifier} is not a preference or standing permission ID")
    return table


def public(item):
    return {key: value for key, value in item.items() if key not in INTERNAL_FIELDS}


def summary(item):
    return {
        key: item[key] for key in ("id", "text", "kind", "scope", "conditions", "exclusions")
        if item.get(key) is not None
    }


def check_fields(row, fields):
    missing = [field for field in fields if field not in row]
    unknown = sorted(set(row) - set(fields))
    if missing:
        yield "missing fields: " + ", ".join(missing)
    if unknown:
        yield "unknown fields: " + ", ".join(unknown)


def check_receipt(name, value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        yield f"{name} must be an object with exactly: {', '.join(keys)}"
        return
    for key in keys:
        if key == "at":
            if not is_time(value[key]):
                yield f"{name}.at must be {TIME_SHAPE}"
        elif not is_text(value[key]):
            yield f"{name}.{key} must be nonempty text"


def check_rule(table, row):
    yield from check_fields(row, RULE_FIELDS)
    if not is_text(row.get("text")):
        yield "text must be nonempty text"
    if not valid_scope(row.get("scope")):
        yield "scope must be global, project:<host>/<path> or path:<absolute folder>"
    project = row.get("project")
    if project is not None and (project == "global" or not valid_scope(project)):
        yield "project must be a project: or path: key, or null"
    if row.get("kind") not in KINDS:
        yield "kind must be one of: " + ", ".join(KINDS)
    if row.get("origin") not in ORIGINS:
        yield "origin must be explicit or inferred"
    status = row.get("status")
    if status not in RULE_STATUSES:
        yield "status must be one of: " + ", ".join(RULE_STATUSES)
    if not is_text(row.get("why")):
        yield "why must be nonempty text"
    for key in ("conditions", "exclusions"):
        value = row.get(key)
        if table == "permissions" and not is_text(value):
            yield f"a standing permission needs {key}"
        elif value is not None and not is_text(value):
            yield f"{key} must be nonempty text or null"
    evidence = row.get("evidence")
    if not isinstance(evidence, list):
        yield "evidence must be a list"
    else:
        for index, item in enumerate(evidence):
            if not isinstance(item, dict) or not {"source", "question", "answer"} <= set(item) <= {
                "source", "ref", "question", "answer"
            } or not all(is_text(value) for value in item.values()):
                yield f"evidence[{index}] needs source, question and answer text, and optionally ref"
        if row.get("origin") == "inferred" and not evidence:
            yield "an inferred record needs evidence"
    if row.get("approval") is not None:
        if status in ("pending", "dismissed"):
            yield f"a {status} record has no approval"
        yield from check_receipt("approval", row["approval"], ("source", "quote", "at"))
    elif status == "active":
        yield "an active record needs its approval"
    if row.get("dismissal") is not None:
        if status != "dismissed":
            yield "only a dismissed record has a dismissal"
        yield from check_receipt("dismissal", row["dismissal"], ("source", "quote", "at"))
    elif status == "dismissed":
        yield "a dismissed record needs its dismissal"
    if row.get("revocation") is not None:
        if status != "revoked":
            yield "only a revoked record has a revocation"
        yield from check_receipt("revocation", row["revocation"], ("source", "quote", "at", "reason"))
    elif status == "revoked":
        yield "a revoked record needs its revocation"
    if row.get("withdrawal_reason") is not None:
        if status != "withdrawn" or not is_text(row["withdrawal_reason"]):
            yield "withdrawal_reason is nonempty text on withdrawn records only"
    elif status == "withdrawn":
        yield "a withdrawn record needs its withdrawal_reason"
    supersedes = row.get("supersedes")
    if not isinstance(supersedes, list) or not all(isinstance(item, str) for item in supersedes):
        yield "supersedes must be a list of IDs"
    if not is_time(row.get("created")):
        yield f"created must be {TIME_SHAPE}"
    if row.get("updated") is not None and not is_time(row["updated"]):
        yield f"updated must be null or {TIME_SHAPE}"


def check_prediction(row):
    yield from check_fields(row, PREDICTION_FIELDS)
    for key in ("session", "question", "lean", "why"):
        if not is_text(row.get(key)):
            yield f"{key} must be nonempty text"
    if row.get("kind") not in KINDS:
        yield "kind must be one of: " + ", ".join(KINDS)
    if not valid_scope(row.get("scope")):
        yield "scope must be global, project:<host>/<path> or path:<absolute folder>"
    if row.get("recommendation") is not None and not is_text(row["recommendation"]):
        yield "recommendation must be nonempty text or null"
    for key in ("departed", "shown_before_answer"):
        if row.get(key) is not None and not isinstance(row[key], bool):
            yield f"{key} must be true, false or null"
    if row.get("source") not in SOURCES:
        yield "source must be grill or import"
    elif row["source"] == "grill" and is_text(row.get("question")) and not {"A", "B"} <= set(OPTION.findall(row["question"])):
        yield "a grill prediction's question needs its lettered options (A) …, B) …)"
    if not is_time(row.get("predicted_at")):
        yield f"predicted_at must be {TIME_SHAPE}"
    status = row.get("status")
    if status not in PREDICTION_STATUSES:
        yield "status must be one of: " + ", ".join(PREDICTION_STATUSES)
    elif status == "answered":
        if not is_text(row.get("reply")):
            yield "an answered prediction needs the reply"
        if row.get("verdict") not in VERDICTS:
            yield "an answered prediction needs a verdict: " + ", ".join(VERDICTS)
        if not is_time(row.get("answered_at")):
            yield f"an answered prediction needs answered_at, {TIME_SHAPE}"
    elif any(row.get(key) is not None for key in ("reply", "verdict", "answered_at")):
        yield f"a {status} prediction has no reply, verdict or answered_at"


def validate_batch(batch):
    """Every problem in a load file, so one run shows them all."""
    if not isinstance(batch, dict) or batch.get("version") != VERSION:
        return ['the load file must be a JSON object with "version": 2']
    unknown = sorted(set(batch) - {"version", "predictions", *TABLES})
    if unknown:
        return ["unknown tables: " + ", ".join(unknown)]
    problems, seen = [], set()
    for table in (*TABLES, "predictions"):
        rows = batch.get(table, [])
        if not isinstance(rows, list):
            problems.append(f"{table} must be a list")
            continue
        prefix = TABLES.get(table, "q-")
        for index, row in enumerate(rows):
            if not isinstance(row, dict):
                problems.append(f"{table}[{index}]: must be an object")
                continue
            identifier = row.get("id")
            where = f"{table}[{index}] {identifier}" if isinstance(identifier, str) else f"{table}[{index}]"
            found = list(check_prediction(row) if table == "predictions" else check_rule(table, row))
            if not isinstance(identifier, str) or not re.fullmatch(prefix + "[0-9a-f]{16}", identifier):
                found.insert(0, f"id must be {prefix} followed by 16 lowercase hex characters")
            elif identifier in seen:
                found.insert(0, "duplicate id")
            else:
                seen.add(identifier)
            problems.extend(f"{where}: {problem}" for problem in found)
    if problems:
        return problems
    for table in TABLES:
        records = {row["id"]: row for row in batch.get(table, [])}
        for row in batch.get(table, []):
            for old in row["supersedes"]:
                if old == row["id"] or old not in records:
                    problems.append(f"{table} {row['id']}: supersedes {old}, which is not another record in this table")
                elif records[old]["status"] != "revoked":
                    problems.append(f"{table} {row['id']}: supersedes {old}, which must be revoked")
                elif records[old]["scope"] != row["scope"]:
                    problems.append(f"{table} {row['id']}: supersedes {old}, which has another scope")
    return problems


def scope_warnings(batch):
    """Scopes of active or pending records that Clone would never match in any working directory."""
    warnings = []
    for table in TABLES:
        for row in batch.get(table, []):
            if row["status"] not in ("active", "pending"):
                continue
            scope = row["scope"]
            if scope.startswith("path:"):
                folder = Path(scope[len("path:"):])
                if not folder.is_dir():
                    reason = "the folder does not exist"
                else:
                    resolved = project_scope(folder)
                    reason = None if resolved == scope else f"Clone reads that folder as {resolved}"
                if reason:
                    warnings.append(f"{row['id']}: folder scope {scope} would never apply: {reason}")
            elif scope.startswith("project:"):
                key = scope[len("project:"):]
                host = key.split("/", 1)[0]
                reasons = [reason for broken, reason in (
                    (host != host.lower(), "Clone lowercases the host"),
                    ("://" in key, "Clone writes host/path, not a URL"),
                    (key.endswith(".git"), "Clone drops the .git suffix"),
                    (key.endswith("/"), "Clone drops the trailing slash"),
                ) if broken]
                if reasons:
                    warnings.append(f"{row['id']}: project scope {scope} would never apply: {'; '.join(reasons)}")
    return warnings


def tally(rows, key):
    counts = {"total": len(rows)}
    for row in rows:
        counts[key(row)] = counts.get(key(row), 0) + 1
    return counts


class Profile:
    def __init__(self, data_dir):
        self.directory = Path(data_dir).expanduser().resolve()
        self.rules_file = self.directory / "profile.json"
        self.predictions_file = self.directory / "predictions.json"

    def read(self, path, tables):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"version": VERSION, **{table: [] for table in tables}}
        if isinstance(data, dict) and data.get("version") == 1:
            raise ValueError(
                f"{path} is a Clone 0.1 store: move it aside, then start fresh or load your approved rules"
                " (see https://github.com/k-droscova/clone/blob/main/docs/upgrading.md)"
            )
        if not isinstance(data, dict) or data.get("version") != VERSION or not all(
            isinstance(data.get(table), list) for table in tables
        ):
            raise ValueError(f"unsupported or invalid {path.name} format")
        return data

    def rules(self):
        return self.read(self.rules_file, TABLES)

    def predictions(self):
        return self.read(self.predictions_file, ("predictions",))

    @contextlib.contextmanager
    def locked(self):
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (self.directory / ".profile.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def write(self, *files):
        """Replace each (path, data) file atomically; all files are complete before any replace."""
        temporaries = []
        try:
            for path, data in files:
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", prefix=f".{path.stem}-", dir=self.directory, delete=False
                ) as output:
                    temporaries.append((Path(output.name), path))
                    json.dump(data, output, indent=2, ensure_ascii=False)
                    output.write("\n")
            for temporary, path in temporaries:
                os.replace(temporary, path)
        finally:
            for temporary, _ in temporaries:
                temporary.unlink(missing_ok=True)

    @contextlib.contextmanager
    def edit(self, path, tables):
        """Change one file under the lock; the load rules check every record before anything is written."""
        with self.locked():
            data = self.read(path, tables)
            yield data
            problems = validate_batch({"version": VERSION, **{table: [public(row) for row in data[table]] for table in tables}})
            if problems:
                raise ValueError("refusing to write an invalid record: " + "; ".join(problems[:3]))
            self.write((path, data))

    def context(self, project, repo_top, main_top):
        data = self.rules()
        personal, problems, duplicates = personal_brief(self.directory, project)
        briefs = (("personal", personal), ("repo", repo_brief(repo_top, main_top)))
        advisors = resolve_advisors((("shared", self.directory / SHARED_ADVISORS), *reversed(briefs)), repo_top, problems)
        # Duplicate personal briefs leave out only that layer, so the other files' settings still apply.
        advisors["advisor_errors"] = duplicates + advisors["advisor_errors"]
        return {
            "project": project,
            # Highest precedence first, so a reader takes them in the order they win.
            "briefs": [{"path": str(path), "source": source} for source, path in briefs if path],
            **advisors,
            **{
                table: [
                    summary(item) for item in data[table]
                    if item["status"] == "active" and item["scope"] in {"global", project}
                ]
                for table in TABLES
            },
        }

    def pending(self):
        data = self.rules()
        return [
            {"type": kind, **public(item)}
            for kind, table in TYPES.items() for item in data[table] if item["status"] == "pending"
        ]

    @staticmethod
    def unreminded(data):
        return [
            item for table in TABLES for item in data[table]
            if item["status"] == "pending" and not item.get("reminded")
        ]

    def notice(self):
        if not self.unreminded(self.rules()):
            return {"waiting": 0}
        with self.locked():
            data = self.rules()
            new = self.unreminded(data)
            if not new:
                return {"waiting": 0}
            for item in new:
                item["reminded"] = True
            # Only the internal reminder flag changed, so the records stay as valid as they were.
            self.write((self.rules_file, data))
            return {"waiting": sum(item["status"] == "pending" for table in TABLES for item in data[table])}

    @staticmethod
    def candidate(proposal, project, session):
        if not isinstance(proposal, dict):
            raise ValueError("each proposal must be an object")
        table = TYPES.get(proposal.get("type", "preference"))
        if table is None:
            raise ValueError("type must be preference or permission")
        evidence = proposal.get("evidence")
        if not isinstance(evidence, list) or not evidence or not all(isinstance(item, dict) for item in evidence):
            raise ValueError("each proposal needs evidence from the human's choices")
        record = {
            "text": required_text(proposal, "text"),
            "scope": scope_for(proposal.get("scope", "project"), project),
            "project": project,
            "kind": choice(proposal, "kind", KINDS, "other"),
            "origin": choice(proposal, "origin", ORIGINS, "inferred"),
            "status": "pending",
            "why": required_text(proposal, "why"),
            "conditions": optional_text(proposal, "conditions"),
            "exclusions": optional_text(proposal, "exclusions"),
            "evidence": [
                {"source": session, **({"ref": required_text(item, "ref")} if "ref" in item else {}),
                 "question": required_text(item, "question"), "answer": required_text(item, "answer")}
                for item in evidence
            ],
            "approval": None, "dismissal": None, "revocation": None, "withdrawal_reason": None, "supersedes": [],
        }
        return table, record

    def propose(self, proposals, project, session):
        if not isinstance(proposals, list):
            raise ValueError("the proposal input must be a JSON array")
        candidates = [self.candidate(proposal, project, session) for proposal in proposals]
        added = []
        if not candidates:
            return {"new": added}
        with self.edit(self.rules_file, TABLES) as data:
            for table, candidate in candidates:
                records = data[table]
                if revoked_twin(records, candidate["text"], candidate["scope"]):
                    continue
                text = normalized(candidate["text"])
                match = next((
                    item for item in records
                    if item["scope"] in {candidate["scope"], "global"}
                    and text in {normalized(item["text"]), normalized(item.get("proposed_text") or item["text"])}
                ), None)
                if match:
                    if match["status"] == "pending":
                        for evidence in candidate["evidence"]:
                            if evidence not in match["evidence"]:
                                match["evidence"].append(evidence)
                    continue
                item = {
                    "id": new_id(TABLES[table]), **candidate, "created": now(), "updated": None, "reminded": False,
                }
                records.append(item)
                added.append({"id": item["id"], "type": "permission" if table == "permissions" else "preference",
                              "text": item["text"]})
        return {"new": added}

    @staticmethod
    def apply_approval(data, table, item, payload, receipt):
        """Approval's own steps: optional edits, then revoking the rules it supersedes. Returns their IDs."""
        records = data[table]
        if "text" in payload:
            text = required_text(payload, "text")
            if text != item["text"]:
                item["proposed_text"] = item.get("proposed_text") or item["text"]
                item["text"] = text
        if "scope" in payload:
            item["scope"] = scope_for(payload["scope"], item["project"])
        for key in ("conditions", "exclusions"):
            if key in payload:
                item[key] = optional_text(payload, key)
        twin = revoked_twin(records, item["text"], item["scope"], item)
        if twin:
            raise ValueError(f"this wording was revoked as {twin['id']}, and a revoked rule never comes back")
        supersedes = payload.get("supersedes", [])
        if not isinstance(supersedes, list) or not all(isinstance(entry, str) for entry in supersedes):
            raise ValueError("supersedes must be a list of IDs")
        for old_id in supersedes:
            old = next((entry for entry in records if entry["id"] == old_id), None)
            other = next((kind for kind, name in TYPES.items() if name != table
                          and any(entry["id"] == old_id for entry in data[name])), None)
            if other:
                raise ValueError(f"{old_id} is a {other}; a replacement must be the same type")
            if old is None or old is item or old["status"] != "active":
                raise ValueError(f"{old_id} is not another active rule")
            old["status"] = "revoked"
            old["revocation"] = {**receipt, "reason": f"replaced by {item['id']}"}
            old["updated"] = receipt["at"]
        item["supersedes"] = item["supersedes"] + supersedes
        return supersedes

    def resolve(self, identifier, action, payload, session):
        if action not in TRANSITIONS:
            raise ValueError("invalid review action")
        if not isinstance(payload, dict):
            raise ValueError("the review input must be a JSON object")
        table = table_of(identifier)
        needs, becomes, receipt_field = TRANSITIONS[action]
        receipt = {"source": session, "quote": required_text(payload, "quote"), "at": now()}
        if action == "revoke":
            receipt["reason"] = required_text(payload, "reason")
        with self.edit(self.rules_file, TABLES) as data:
            records = data[table]
            item = next((entry for entry in records if entry["id"] == identifier), None)
            if item is None or item["status"] != needs:
                raise ValueError(f"{identifier} {REQUIRED_STATUS[needs]}")
            revoked = self.apply_approval(data, table, item, payload, receipt) if action == "approve" else []
            item["status"] = becomes
            item[receipt_field] = receipt
            item["updated"] = receipt["at"]
            return {"id": identifier, "status": item["status"], "text": item["text"], "scope": item["scope"],
                    "revoked": revoked}

    def holders(self, predictions):
        """The files that already hold records. A predictions.json holding exactly this batch's predictions,
        with no rules yet, is what an interrupted load leaves behind, so loading the same batch may finish it."""
        held = [self.rules_file.name] if any(self.rules()[table] for table in TABLES) else []
        stored = self.predictions()["predictions"]
        if stored and (held or stored != predictions):
            held.append(self.predictions_file.name)
        return held

    def load(self, batch, dry_run):
        problems = validate_batch(batch)
        if problems:
            shown = problems[:40] + ([f"… and {len(problems) - 40} more"] if len(problems) > 40 else [])
            raise ValueError("the load file is invalid; nothing was written:\n" + "\n".join(shown))
        tables = {table: stored_times(batch.get(table, [])) for table in (*TABLES, "predictions")}
        moment = datetime.datetime.now(datetime.timezone.utc)
        result = {
            "dry_run": dry_run,
            "counts": {
                **{table: tally(tables[table], lambda row: row["status"]) for table in TABLES},
                # Counted the way stats reads them, so an old waiting prediction shows as expired.
                "predictions": tally(tables["predictions"], lambda row: row["verdict"] or status_of(row, moment)),
            },
            "warnings": scope_warnings(tables),
        }
        def refuse_unless_empty():
            held = self.holders(tables["predictions"])
            if held:
                verb = "hold" if len(held) > 1 else "holds"
                raise ValueError(f"load needs an empty store, but {' and '.join(held)} in {self.directory} already {verb} records")

        refuse_unless_empty()
        if dry_run:
            return result
        with self.locked():
            refuse_unless_empty()
            self.write(
                (self.predictions_file, {"version": VERSION, "predictions": tables["predictions"]}),
                (self.rules_file, {"version": VERSION, **{table: tables[table] for table in TABLES}}),
            )
        return result

    def predict(self, payload, project, session):
        if not isinstance(payload, dict):
            raise ValueError("the prediction input must be a JSON object")
        self.rules()  # A store Clone can't read gets no new predictions either.
        question = required_text(payload, "question")
        lean = required_text(payload, "lean")
        recommendation = optional_text(payload, "recommendation")
        departed = None
        if recommendation and letters(lean) is not None and letters(recommendation) is not None:
            departed = letters(lean) != letters(recommendation)
        record = {
            "id": new_id("q-"), "session": session, "question": question, "lean": lean,
            "why": required_text(payload, "why"), "kind": choice(payload, "kind", KINDS, None), "scope": project,
            "recommendation": recommendation, "departed": departed, "shown_before_answer": False,
            "source": "grill", "predicted_at": now(), "status": "waiting",
            "reply": None, "verdict": None, "answered_at": None,
        }
        with self.edit(self.predictions_file, ("predictions",)) as data:
            data["predictions"].append(record)
        return {"id": record["id"]}

    def score(self, identifier, payload):
        if not isinstance(payload, dict):
            raise ValueError("the score input must be a JSON object")
        reply = payload.get("reply")
        if not is_text(reply):
            raise ValueError("reply must be the developer's verbatim reply")
        shown = payload.get("shown_before_answer", False)
        if not isinstance(shown, bool):
            raise ValueError("shown_before_answer must be true or false")
        with self.edit(self.predictions_file, ("predictions",)) as data:
            item = next((entry for entry in data["predictions"] if entry["id"] == identifier), None)
            if item is None:
                raise ValueError(f"{identifier} is not a recorded prediction")
            status = status_of(item, datetime.datetime.now(datetime.timezone.utc))
            if status != "waiting":
                raise ValueError(f"{identifier} is {status}; a prediction is scored once, within 30 days")
            item.update(status="answered", reply=reply, verdict=verdict_for(item["lean"], reply, set(OPTION.findall(item["question"]))),
                        answered_at=now(), shown_before_answer=shown)
            return {"id": identifier, "lean": item["lean"], "verdict": item["verdict"],
                    "shown_before_answer": shown}

    def stats(self):
        moment = datetime.datetime.now(datetime.timezone.utc)
        result = {source: dict.fromkeys(("hit", "miss", "needs-review", "waiting", "expired"), 0) for source in SOURCES}
        left_out = 0
        for item in self.predictions()["predictions"]:
            if item["shown_before_answer"]:
                left_out += 1
                continue
            status = status_of(item, moment)
            result[item["source"]][item["verdict"] if status == "answered" else status] += 1
        return {**result, "shown_before_answer": left_out}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--cwd", type=Path, default=Path.cwd())
    parser.add_argument("--session", help="source session for proposals, reviews and predictions")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("context", "pending", "notice", "stats"):
        commands.add_parser(name)
    for name in ("propose", "predict"):
        commands.add_parser(name).add_argument("--input", type=Path, required=True)
    review = commands.add_parser("resolve")
    review.add_argument("id")
    review.add_argument("--action", choices=("approve", "dismiss", "revoke"), required=True)
    review.add_argument("--input", type=Path, required=True)
    load = commands.add_parser("load", help="fill an empty store from a version 2 load file")
    load.add_argument("--input", type=Path, required=True)
    load.add_argument("--dry-run", action="store_true", help="validate and count without writing")
    score = commands.add_parser("score")
    score.add_argument("id")
    score.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()

    profile = Profile(args.data_dir)
    try:
        if args.command == "context":
            top = git(args.cwd, "rev-parse", "--show-toplevel") or str(Path(args.cwd).resolve())
            result = profile.context(project_scope(args.cwd), top, main_checkout(args.cwd))
        elif args.command == "pending":
            result = profile.pending()
        elif args.command == "notice":
            result = profile.notice()
        elif args.command == "stats":
            result = profile.stats()
        else:
            data = json.loads(args.input.read_text(encoding="utf-8"))
            if args.command == "load":
                result = profile.load(data, args.dry_run)
            elif args.command == "score":
                result = profile.score(args.id, data)
            else:
                session = required_text(vars(args), "session")
                if args.command == "propose":
                    result = profile.propose(data, project_scope(args.cwd), session)
                elif args.command == "predict":
                    result = profile.predict(data, project_scope(args.cwd), session)
                else:
                    result = profile.resolve(args.id, args.action, data, session)
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"clone: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
