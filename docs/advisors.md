# Advisors

Clone asks six built-in advisors. A brief can change that set for its repo, and a shared file can change it for every repo. Clone in a repo uses only that repo's resolved set, never another repo's advisors.

| Role | Agent | Asked about |
| --- | --- | --- |
| `engineering` | `clone:engineering` | Code structure, boundaries, dependencies, state, concurrency, failure paths |
| `qa` | `clone:qa` | Test strategy, test levels, determinism, edge cases, manual QA |
| `ux` | `clone:ux` | Screens, states, copy, platform conventions, accessibility |
| `product` | `clone:product` | What users should see or be able to do |
| `scope` | `clone:scope` | Fix now, own commit, split or defer |
| `risk` | `clone:risk` | What could break: dependents, contracts, data, security, privacy, rollout |

## In a brief

Add a `clone-advisors` block to the repo brief, `.claude/clone.md`, or to your personal brief (see [Project briefs](briefs.md)):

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

### When a file has a problem

If a brief or `advisors.md` has a malformed line, or one of them or an agent file can't be read, Clone ignores the advisor blocks in all of them and uses the built-in advisors.

- Any `.md` file in the data folder's `projects/` that Clone can't read counts, even another project's, because without its header Clone can't tell whose brief it is. Hidden files there, such as an editor's lock files, are skipped.
- `context` lists every problem by file and line in `advisor_errors`, and a grill shows them at the start.
- Your preferences, permissions and every brief Clone can read still load as usual.
- Duplicate personal briefs are listed there too, but they leave out only themselves: the other files' advisor settings still apply.

## Shared defaults

`advisors.md` in the data folder applies the same kind of block to every repo. The data folder depends on the install; see [Where Clone keeps your data](learning.md#what-is-stored-and-where). Anything outside the block is free notes.

```markdown
# Advisors for every repo

<!-- clone-advisors
product: advisor-pm-company
ux: off
-->
```

Without `advisors.md` there are no shared settings.

## How settings merge

Settings merge role by role, each layer over the ones below it:

1. your personal brief
2. the repo brief
3. the shared defaults in `advisors.md`
4. the built-in advisors

Clone starts from the built-ins at the bottom of the stack and applies each layer above them in turn. A role that a layer doesn't mention keeps its setting from below.

```mermaid
flowchart BT
  B[Built-in advisors] --> S["Shared defaults<br/>advisors.md"] --> R["Repo brief<br/>.claude/clone.md"] --> P[Your personal brief] --> X(["This repo's advisors"])
```

In this example, your personal brief's product advisor wins, and the repo brief's `ux: on` cancels the shared `ux: off`, which brings back the built-in UX advisor:

| Layer | `product` | `ux` |
| --- | --- | --- |
| Built-in advisors | `clone:product` | `clone:ux` |
| Shared defaults | `advisor-pm-company` | `off` |
| Repo brief | | `on` |
| Your personal brief | `advisor-pm-mine` | |
| **This repo asks** | `advisor-pm-mine`, source `personal` | `clone:ux`, source `built-in` |

More examples:

- A repo brief's `ux: on` overrides a shared `ux: off`.
- A repo brief's `product: advisor-pm-shop` beats a shared `product: advisor-pm-company`, and your personal brief's `product: advisor-pm-mine` beats both.
- `on` only cancels an `off`. To use the bundled advisor where a layer below replaced it, name it: `product: clone:product`. Add your own `| when …` if that layer also changed its description.
- An `on` or `off` for a role that no layer below defines changes nothing and gets a warning naming the file and line, so removing a role from `advisors.md` doesn't break the briefs that mention it.

`context` lists each advisor with its source (`built-in`, `shared`, `repo` or `personal`) and the roles switched off. Its `advisor_warnings` name an `on` or `off` that changes nothing and an agent it can't find.

## Where to keep advisor files

An advisor is an ordinary Claude Code agent file that you write. Clone keeps repos apart by routing: a repo only ever asks the advisors its resolved set names. The plugin doesn't enforce where the file lives.

- `~/.claude/agents/`: any session on this machine can load it.
- `<repo>/.claude/agents/`: only sessions in that repo can load it. Use this for an advisor with access to private sources, and keep the file out of git by adding its path to `.git/info/exclude`. A file kept out of git exists only in the checkout where you created it. The repo brief's main-checkout fallback doesn't cover agent files, so copy it into each worktree you run Clone in.

`context` warns when no agent file in either folder has the `name:` a block uses. A session may still provide that agent through `--agents` or managed settings.

## Read-only tools for an advisor

The bundled advisors read only the repo and never use a connection. An advisor you name in a brief or in `advisors.md` may use the read-only access its own agent definition grants, for example a tracker's read tools:

```markdown
---
name: advisor-pm-shop
description: Product advisor for the shop. Answers what users should see, from the tracker and the specs.
tools: Read, Grep, Glob, mcp__tracker__get_issue, mcp__tracker__search
---
```

- Grant only tools that read, and always list `tools:`. An agent file without it gets every tool, including ones that write.
- Clone never asks an advisor to edit, run or post anything, and its brief to every advisor says to work read-only.
- Clone doesn't check `tools:`. It uses each agent file as written, so an advisor has whatever tools its file grants. A repo brief you didn't write can name an agent file that the repo itself supplies in `.claude/agents/`, so check that file's `tools:` before you run Clone in that repo.
- Ask your advisor for the same ADVICE block the bundled advisors give, so the decider can weigh it. The format is in [the advisor contract](../skills/advisor-contract/SKILL.md).
