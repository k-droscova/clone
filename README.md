# Clone for Claude Code

Clone helps you work through software decisions one question at a time. It learns the preferences you approve and uses them alongside project rules, code, and advice from specialist agents.

## Try it on a real task

Run the assisted planning interview from Claude Code.

```text
/clone:grill Plan a fix for upload retries that continue after cancellation.
```

A first grill starts with your answers. Clone can consult engineering, QA, UX and accessibility, product, scope, or risk advisors before suggesting a choice. It checks the repo and earlier decisions so it can ask about the choices that are still open.

You can give Clone a narrow handoff for the current plan.

> Choose regression tests using the existing tools. Ask me if a test needs a new library.

Clone shows the choices it makes within that scope and the reasons for them. A new dependency or an open product question comes back to you with a recommendation. The handoff expires when the grill ends.

A standing permission is a handoff that lasts. It names what Clone may choose, when that applies and when Clone must ask instead. You approve each one in `/clone:review`, and you can revoke it there at any time. Each grill starts by listing the active permissions, and every choice Clone makes under one names it. At the end of a grill where you gave a handoff, Clone can offer to keep it as a standing permission. Clone saves it only if you agree, and it does nothing until you approve it in review. Handoffs and standing permissions cover planning decisions only, never running, posting or publishing anything.

## How learning works

When the plan is ready, Clone can suggest a preference based on what you said. For example, “Use the existing test harness for small regression fixes when it can cover the behavior.”

- **Review now** opens the suggestion with the evidence behind it. Approve it, edit it, or dismiss it.
- **Review later** leaves the same suggestion pending in `/clone:review`. Ending the session leaves it there too.
- An approved preference guides future advice. A handoff gives Clone permission to make a choice in the current grill, and a standing permission does the same in every grill until you revoke it.
- `/clone:review` can also revoke an approved preference or permission, or replace it with new wording. A revoked rule never comes back.

Clone starts with an empty profile and learns from new grills, unless you [kick-start it](#kick-start-a-learning-database) with rules you already have. It mentions new pending suggestions once at the start of a later grill.

Clone also checks its own guesses. Before each question you answer in a grill, it records what it predicts you will choose, and keeps that guess hidden. After you reply, it shows one line such as “Clone guessed B (keep the existing fake), from your rule ‘Prefer existing test tools for small fixes’: hit”. When both Clone's guess and your answer are plain option letters, such as `B` or `A, C`, the answer is scored as a hit or a miss. Anything else, including a letter that isn't one of the options, is marked for review. If you ask to see the guess before answering, Clone shows it and leaves that question out of its hit rate. `/clone:ask` still shows Clone's guess up front and records nothing.

## Install

Clone targets macOS and Linux. It uses Claude Code, Python 3.9 or newer, and Git to recognize the same project across checkouts. The tests run on Python 3.9, the oldest supported version, and on the newest Python release.

Add the GitHub repository as a plugin marketplace, then install Clone.

```sh
claude plugin marketplace add k-droscova/clone
claude plugin install clone@kdroscova-clone
```

If you have a local checkout of this repo, you can also load it for a single session. Run Claude from the project you want to discuss.

```sh
claude --plugin-dir /path/to/clone
```

## Commands

| Command | What it does |
| --- | --- |
| `/clone:grill` | Work through a plan with Clone's advice and optional handoffs for this grill. |
| `/clone:grill-me-humanly` | Run a planning interview where you answer each question. |
| `/clone:ask` | Get Clone's advice on one decision. |
| `/clone:review` | Review pending preferences and standing permissions, or revoke and replace approved ones. |

## Profile and project context

Claude Code gives Clone a local data directory. Clone stores pending and approved preferences and standing permissions in `profile.json`, with short excerpts of the human decisions that support them. Grills also store each question, Clone's prediction and your reply in `predictions.json` there, so Clone can score its guesses. A prediction left unanswered for 30 days counts as expired. Relevant preferences and excerpts enter the Claude session when it uses them for advice or review. Preferences can apply to one project or across your projects.

An optional [repo brief](#repo-brief) points Clone to product sources and people to ask, and can [set the repo's advisors](#advisors-per-repo). A repo, a task, and your answers are enough to start.

## Repo brief

A repo brief is a Markdown file at `.claude/clone.md` in the top folder of the repo. Use it as an index: where the product rules live, who decides open product questions, which rules files matter. It needs no header, because its place in the repo says which repo it belongs to.

```markdown
# Shop

- Order rules: see docs/orders.md.
- Unresolved checkout behavior: ask the product owner.
```

### Personal or shared with the team

Many repos ignore `.claude/*` in `.gitignore`. There the brief is yours and stays on your machine. To share it with your team, add an exception after that line and commit the file, the way some repos already share `.claude/skills/`:

```gitignore
.claude/*
!.claude/clone.md
```

The exception works only after `.claude/*`. A repo that ignores the whole folder with `.claude/` hides everything in it from Git, so change that line to `.claude/*` first. In a repo that doesn't ignore `.claude/`, keep the brief personal by adding `.claude/clone.md` to `.git/info/exclude`. Clone reads the file the same way in every case and doesn't warn about either choice.

### Worktrees

Clone reads `.claude/clone.md` in the current checkout. When the current checkout has none, Clone reads the main checkout's, the first entry that `git worktree list` shows. One gitignored brief in the main checkout therefore serves every linked worktree. A brief in the current checkout always wins, so a branch can commit its own brief and change it.

In a bare repo, `git worktree list` shows the bare repo's own folder first, so put the shared brief there, for example in `shop.git/.claude/clone.md`. A clone made with `--separate-git-dir` shows its Git folder first, so Clone can't find its main checkout: give each worktree its own brief.

Outside Git, Clone reads `.claude/clone.md` in the folder it runs in.

### Your personal brief

You can also keep a brief of your own in Clone's data folder, for notes that don't belong in a file the repo might share. Put it in the `projects/` folder there; the data folder depends on the install, see the table in [Kick-start a learning database](#kick-start-a-learning-database). That folder holds briefs for every repo, so start the file with a header naming the `project` that `context` prints:

```markdown
<!-- clone-scope: project:github.com/example/shop -->
# Shop, my notes

- My open questions for the product owner: see my notes app.
```

When both briefs exist, Clone uses both, and yours comes first: where they disagree, including on advisors, your personal brief wins. `context` lists them in `briefs`, highest precedence first, each with its `path` and its `source`, `personal` or `repo`. Clone passes both paths to its advisors and the decider. A repo without a repo brief works as before, with your personal brief alone.

Keep one personal brief per project. If two or more files in `projects/` carry the same project's header, Clone reads none of them: this is the one case where a personal brief is not read. `context` names them all in `advisor_errors` and asks you to keep one. Until then, the repo brief, `advisors.md`, your preferences and your permissions work as usual.

## Advisors per repo

Clone asks six built-in advisors: `engineering`, `qa`, `ux`, `product`, `scope` and `risk`. A brief can change that set for its repo, and a shared file can change it for every repo. Clone in a repo uses only that repo's resolved set, never another repo's advisors.

### In a brief

Add a `clone-advisors` block to the repo brief, `.claude/clone.md`, or to your personal brief:

```markdown
# Shop

<!-- clone-advisors
# The product owner's rules live in the tracker.
product: advisor-pm-shop
analytics: advisor-analytics-shop | when a change touches tracking events
ux: off
-->
```

- `role: agent` replaces a built-in role or adds a new one. A new role needs `| when …` to tell Clone when to ask it. A line that replaces an advisor without `| when …` keeps the description of the layer below, for example the shared defaults' if they set one, otherwise the built-in one.
- `role: off` switches a role off, and `role: on` switches it back on when a layer below switched it off.
- Role names use lowercase letters, digits and hyphens, and `on` and `off` are lowercase too. Agent names are written as Claude Code lists them, so `clone:product` names the bundled product advisor.
- A line starting with `#` is a comment. A file has one block. It opens with a line that is exactly `<!-- clone-advisors` and closes with a line that is exactly `-->`. A block inside a fenced code example is ignored, so notes can show examples.

If a brief or `advisors.md` has a malformed line, or one of them or an agent file can't be read, Clone ignores the advisor blocks in all of them and uses the built-in advisors. Any file in the data folder's `projects/` that Clone can't read counts, even another project's, because without its header Clone can't tell whose brief it is; hidden files there, such as an editor's lock files, are skipped. `context` lists every problem by file and line in `advisor_errors`, and a grill shows them at the start. Your preferences, permissions and every brief Clone can read still load as usual. Duplicate personal briefs are listed there too, but they leave out only themselves: the other files' advisor settings still apply.

### Shared defaults

`advisors.md` in the data folder applies the same kind of block to every repo. The data folder depends on the install; see the table in [Kick-start a learning database](#kick-start-a-learning-database). Anything outside the block is free notes.

```markdown
# Advisors for every repo

<!-- clone-advisors
product: advisor-pm-company
ux: off
-->
```

Settings merge role by role, each layer over the ones below it:

1. your personal brief
2. the repo brief
3. the shared defaults in `advisors.md`
4. the built-in advisors

For example:

- A repo brief's `ux: on` overrides a shared `ux: off`.
- A repo brief's `product: advisor-pm-shop` beats a shared `product: advisor-pm-company`, and your personal brief's `product: advisor-pm-mine` beats both.
- `on` only cancels an `off`. To use the bundled advisor where a layer below replaced it, name it: `product: clone:product`. Add your own `| when …` if that layer also changed its description.
- An `on` or `off` for a role that no layer below defines changes nothing and gets a warning naming the file and line, so removing a role from `advisors.md` doesn't break the briefs that mention it.
- Without `advisors.md` there are no shared settings.

`context` lists each advisor with its source (`built-in`, `shared`, `repo` or `personal`) and the roles switched off. Its `advisor_warnings` name an `on` or `off` that changes nothing and an agent it can't find.

### Where to keep advisor files

An advisor is an ordinary Claude Code agent file that you write. Clone keeps repos apart by routing: a repo only ever asks the advisors its resolved set names. The plugin doesn't enforce where the file lives.

- `~/.claude/agents/`: any session on this machine can load it.
- `<repo>/.claude/agents/`: only sessions in that repo can load it. Use this for an advisor with access to private sources, and keep the file out of git by adding its path to `.git/info/exclude`. A file kept out of git exists only in the checkout where you created it. The repo brief's main-checkout fallback doesn't cover agent files, so copy it into each worktree you run Clone in.

`context` warns when no agent file in either folder has the `name:` a block uses. A session may still provide that agent through `--agents` or managed settings.

### Read-only tools for an advisor

The bundled advisors read only the repo and never use a connection. An advisor you name in a brief or in `advisors.md` may use the read-only access its own agent definition grants, for example a tracker's read tools:

```markdown
---
name: advisor-pm-shop
description: Product advisor for the shop. Answers what users should see, from the tracker and the specs.
tools: Read, Grep, Glob, mcp__tracker__get_issue, mcp__tracker__search
---
```

Grant only tools that read, and always list `tools:`: an agent file without it gets every tool, including ones that write. Clone never asks an advisor to edit, run or post anything, and its brief to every advisor says to work read-only. Ask your advisor for the same ADVICE block the bundled advisors give, so the decider can weigh it. The format is in [the advisor contract](skills/advisor-contract/SKILL.md).

## Kick-start a learning database

If you already keep decision rules elsewhere, load them once into an empty store instead of starting from nothing. Write them as a `load` file, check it with a dry run, then load it.

Load into the folder Claude Code gives Clone (`${CLAUDE_PLUGIN_DATA}`), or Clone never reads the rules. The folder depends on how you run Clone:

| Install | Data folder |
| --- | --- |
| Marketplace (`claude plugin install clone@kdroscova-clone`) | `~/.claude/plugins/data/clone-kdroscova-clone` |
| Local checkout (`claude --plugin-dir /path/to/clone`) | `~/.claude/plugins/data/clone-inline` |

To check which one a session uses, run `/clone:review` and look at the `--data-dir` in the command it runs. Then run these from a checkout of this repo, with that folder:

```sh
DATA=~/.claude/plugins/data/clone-kdroscova-clone
python3 scripts/profile.py --data-dir "$DATA" load --input rules.json --dry-run
python3 scripts/profile.py --data-dir "$DATA" load --input rules.json
```

The dry run checks every record and reports the counts per table and any warnings, such as a folder scope that Clone would never match. It writes nothing. `load` works only on an empty store. It checks the whole file first, and writes nothing if any record is invalid. If a load is cut off partway, the folder may hold only this file's predictions. Run the same load again to finish it. Otherwise the refusal names the file that already holds records.

**Load only rules you approved yourself.** A loaded `active` record counts as approved, so it guides advice, or for a permission lets Clone choose, from the next grill on.

A load file has `"version": 2` and up to three tables: `preferences`, `permissions` (standing permissions) and `predictions`. Leave out a table you don't need. Each record is complete, with every field present and no others:

```json
{
  "version": 2,
  "preferences": [
    {
      "id": "p-5d0c8e3b9a1f4d27",
      "text": "Keep tests next to the existing tests for the same module.",
      "scope": "global",
      "project": null,
      "kind": "tests",
      "origin": "explicit",
      "status": "active",
      "why": "I asked for this in code review.",
      "conditions": null,
      "exclusions": null,
      "evidence": [],
      "approval": {"source": "my notes", "quote": "Yes, always.", "at": "2026-01-05T09:00:00+00:00"},
      "dismissal": null,
      "revocation": null,
      "withdrawal_reason": null,
      "supersedes": [],
      "created": "2026-01-05T09:00:00+00:00",
      "updated": null
    }
  ]
}
```

- **IDs** are `p-` for a preference, `d-` for a permission or `q-` for a prediction, followed by 16 lowercase hex characters and unique in the file. The prefixes are opaque labels; `d-` doesn't stand for a word. Clone keeps the IDs.
- **scope** is `global`, `project:<host>/<path>` with the Git origin as `context` prints it (the host in lowercase), or `path:<folder>` with the absolute path of the main checkout of a repo without a remote.
- **project** is the project or folder key where the rule was proposed (`project:…` or `path:…`), or null. It is never `global`.
- **kind** is `product`, `architecture`, `tests`, `scope`, `process`, `learning` or `other`. **origin** is `explicit` or `inferred`, and an inferred record needs evidence.
- **status** is `pending`, `active`, `dismissed`, `withdrawn` or `revoked`. An active record needs `approval` (`source`, `quote` and `at`), and a pending or dismissed record has none. A dismissed record needs `dismissal` with the same fields. A revoked one needs `revocation` (`source`, `quote`, `at` and `reason`), and a withdrawn one needs `withdrawal_reason`. `dismissal`, `revocation` and `withdrawal_reason` are null on records of any other status.
- **evidence** items have `source`, `question` and `answer`, plus an optional `ref`. Keep them to short excerpts.
- A permission needs `conditions` (when it applies) and `exclusions` (when Clone asks instead).
- **supersedes** lists the records this one replaced. Each must be another record in the same table, revoked, and with the same scope.
- **Times** are ISO 8601 with seconds, an optional 3- or 6-digit fraction, and `Z` or an offset: `2026-01-05T09:00:00Z` or `2026-01-05T09:00:00.123+01:00`. Clone stores `Z` as `+00:00`.
- A **prediction** has `id`, `session`, `question`, `lean`, `why`, `kind`, `scope`, `recommendation`, `departed`, `shown_before_answer`, `source` (`grill` or `import`), `predicted_at`, `status` (`waiting`, `answered` or `expired`), and `reply`, `verdict` (`hit`, `miss` or `needs-review`) and `answered_at` once answered. A `grill` prediction's question includes its lettered options (`A) …`, `B) …`); an `import` keeps its original wording. Clone counts imported predictions separately from the ones it makes in grills.

## Upgrading from 0.3

Clone 0.4 adds the repo brief. Your briefs in the data folder keep working as personal briefs, with nothing to move. `context` now lists briefs in `briefs` instead of `brief`, and the advisors a data-folder brief sets show the source `personal` instead of `repo`.

## Upgrading from 0.1

Clone 0.2 stores rules in a new format and doesn't read a 0.1 `profile.json`. Clone says so when a grill starts. Move that file aside in the data folder, then either start fresh or [load](#kick-start-a-learning-database) the rules you approved, written in the new format.

## Development

```sh
python3 -m unittest discover -s tests
claude plugin validate --strict .
```

GitHub Actions runs the unit tests on Linux and macOS with Python 3.9 and the newest Python.

The eval suite in `evals/` checks how the agents behave, using a small fixture app in `tests/fixtures/uploads-app`. Each case asks one agent one question and grades the answer: the recommendation, the evidence it finds, its flags, its format and its length. Run it before merging a prompt change:

```sh
claude plugin eval . --ablation none --scaffold --model sonnet --judge-model opus --no-publish
```

`--scaffold` lets each case copy the fixture into its working directory, followed by the case's own `files/` folder when it has one, such as the two briefs in `product-briefs-disagree`. `--ablation none` skips the no-plugin comparison, because every case calls a Clone agent by name. A full run of three runs per case costs about $2.60. Use `--case '<glob>' --runs 1` while iterating on one agent.

The standalone [grill-me-humanly skill](https://github.com/k-droscova/skills) is also available separately. The bundled copy is based on [Matt Pocock's grill-me](https://github.com/mattpocock/skills) and includes its [MIT attribution](skills/grill-me-humanly/LICENSE.txt).

Clone is [MIT licensed](LICENSE).
