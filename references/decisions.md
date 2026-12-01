# Making one decision

1. **Gather.** Read the repo instructions, task, tests and optional project briefs that the decision touches.
   - Use code and tests to describe what the product actually does. For an open change users would see, look for an accepted requirement or an earlier human decision.
   - Fetch ticket, spec or design content only through access the developer has granted, then pass the relevant text on. The bundled advisors read only the repo. An advisor named in a brief or the shared defaults may also use the read-only access its own agent definition grants, such as ticket or design read tools.
2. **Pick advisors** from the `advisors` that `profile.py context` returns. Each names a role, the agent to start, when to ask it, and its source: `built-in`, `shared` (the shared defaults), `repo` (the repo brief) or `personal` (the developer's own brief). Roles in `advisors_off` are switched off for this repo, so don't start them. Use only this repo's resolved set. One or two advisors usually suffice. Start several in parallel when the question spans them.
   - Add the active `risk` role when the change touches shared code, a public or wire contract, persisted data, or security and privacy.
   - Skip advisors when a written rule or an earlier human decision already settles the question, and cite it.
   - Show each of `context`'s `advisor_warnings` in one line, for example an advisor whose agent file can't be found.
   - When `advisor_errors` is not empty, show it in one line at the start, naming each file and line to fix, and continue with the advisors that `advisors` then lists. Usually that means the built-ins: no file's advisor settings apply until it's fixed, while the rest of each brief still applies. Duplicate personal briefs are the exception: they leave out only themselves, and the other files' settings still apply.
   - If `context` fails for another reason, name the failure and pick from the built-in table below.
3. **Brief each advisor.** An advisor starts fresh and sees only this message:

   ```text
   Question: <as asked>
   Options: A) … B) … (recommended: <letter>)
   Task context: <requirements, acceptance criteria and earlier human decisions that bear on it>
   Sources: <ticket, spec or design text you fetched, or none>
   Change: <plan summary, or diff stat and changed files when they matter>
   Repo: <absolute path>
   Project briefs: <each entry in briefs from profile.py context as "<source>: <path>", highest precedence first, or none>
   Work read-only: don't edit, run or post anything. Reply with one ADVICE block.
   ```

   Leave approved preferences out, so the advice stays independent. Clone applies preferences in the next step.
4. **Ask Clone.** Send the `clone:decider` agent the following:
   - the same question and options
   - the approved preferences from `profile.py context`
   - the earlier human decisions
   - the current handoff
   - the active standing permissions from `profile.py context` (under `permissions`), each with its ID, text, conditions and exclusions, or none
   - every ADVICE block, verbatim
   - the repo path, and each entry in `briefs` from `profile.py context` as `<source>: <path>`, highest precedence first, or none

   Name any advisor that failed or was skipped, and why, including the roles in `advisors_off` with their source, for example "risk off (repo brief)".
5. **Use the result.** The conversation owns the plan and its current handoff.
   - Clone's Lean is a prediction, separate from your own recommendation.
   - When `Needs the developer` names a question, ask it with your recommendation. In a grill, record the Lean as a prediction and hold it back until the developer answers, as the grill skill describes. `/clone:ask` shows the Lean and records nothing.
   - Use a choice under a handoff or standing permission only when the DECISION block says it covers the question and you agree the grant's scope and exclusions match. Name the handoff or permission you used.
   - Pause work that depends on an unresolved decision.

These are the built-in advisors. `context` lists them with these descriptions unless a brief or the shared defaults change them.

| Question touches | Agent |
| --- | --- |
| Code structure, boundaries, dependencies, state, concurrency, failure paths | `clone:engineering` |
| Test strategy, test levels, determinism, edge cases, manual QA | `clone:qa` |
| Screens, states, copy, platform conventions, accessibility | `clone:ux` |
| What users should see or be able to do | `clone:product` |
| Fix now, own commit, split or defer | `clone:scope` |
| What could break: dependents, contracts, data, security, privacy, rollout | `clone:risk` |

Use the agent names exactly as Claude Code lists them. The bundled advisors never use a connection. An advisor named in a brief or the shared defaults may use the read-only connections its own agent definition grants. Never ask any advisor to edit, run the app or tests, or post anything.

## Project briefs

A repo can have two optional Markdown briefs. `profile.py context` lists them in `briefs`, highest precedence first, each with its `path` and `source`:

- `personal`: the developer's own brief in the plugin data directory under `projects/`. That folder holds briefs for every repo, so the header names the `project` that `context` returns. The helper resolves the repo by normalized Git origin, or by its main checkout path when there is no origin. When two or more files carry this project's header, Clone reads none of them, the one case where a personal brief is not read, and `advisor_errors` names them all until the developer keeps one.
- `repo`: `.claude/clone.md` at the top of the current checkout, or of the main checkout when the current one has none. Outside Git, the folder Clone runs in counts as the top. It needs no header, because its place ties it to the repo. The team may commit it, or the developer may keep it gitignored.

```markdown
<!-- clone-scope: project:github.com/example/shop -->
# Shop

- Order rules: see docs/orders.md.
- Unresolved checkout behavior: ask the product owner.
```

Without the header line, the same content works as `.claude/clone.md`. Read every brief `context` lists. When they disagree, the personal brief wins.

A brief can also set this repo's advisors in a `clone-advisors` block, and `advisors.md` in the plugin data directory sets shared defaults for every repo. Settings merge role by role: the personal brief, then the repo brief, then `advisors.md`, then the built-ins. Clone's own `docs/advisors.md`, next to this `references/` folder, describes the format. `context` returns the resolved set.

Use the briefs as an index to the relevant sources. The repo, task and earlier human decisions are enough to begin a grill when there is no brief.
