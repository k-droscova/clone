# Making one decision

1. Read the relevant repo instructions, ticket, tests and optional project brief. Read any source links or files only through access the developer has granted. Use tests and code to describe actual behavior. For an open user-visible change, look for an accepted requirement or human decision.
2. Distinguish the interviewer's recommendation from Clone's best prediction of what this person would choose. Send the exact question, options, recommendation, relevant facts, and earlier decisions to the matching read-only advisor. Include approved preferences when they affect the decision. Open only the sources needed for the task.
3. Give the resulting advice and the same inputs to the `clone:decider` agent. Ask it for a choice, a reason, and anything that requires a person. If an advisor could not run or evidence is missing, say so. In a grill, pause work that depends on an unresolved decision.
4. The conversation owns the plan and its current handoff, if any. Clone's recommendation is advice. A provided fact can settle a choice. When the developer has granted a narrow handoff, check the actual question against its scope and exclusions before using Clone's choice. Ask if the fit is unclear, the advice conflicts, or there is an unsettled product decision.

| Topic | Agent |
| --- | --- |
| Architecture and code organization | `clone:engineering` |
| Tests and QA | `clone:qa` |
| Interface and interaction | `clone:ux` |
| What belongs in this change | `clone:scope` |
| What users should see or be able to do | `clone:product` |

Use the installed agent name exactly as listed by Claude Code. An advisor can read the relevant repo and report what it found. Do not ask it to edit, run the app, or use a connection that cannot provide read-only access. The decision agent has its own context with the supplied evidence and preferences.

## Project brief

The profile helper resolves the repo by normalized Git origin, or by its main checkout path when there is no origin. A developer can place an optional Markdown file in the plugin data directory under `projects/`. Its header contains the `project` returned by `profile.py context`, for example:

```markdown
<!-- clone-scope: project:github.com/example/shop -->
# Shop

- Order rules: see docs/orders.md.
- Unresolved checkout behavior: ask the product owner.
```

Use the brief as an index to the relevant sources. The repo, task and earlier human decisions are enough to begin a grill when there is no brief.
