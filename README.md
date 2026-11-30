# Clone for Claude Code

Work through a software decision with a Clone that learns the preferences you approve. Start by answering questions on a real task. Over time, Clone can use your approved preferences and the project's evidence to give better advice.

## Install

Requires Claude Code, Python 3.9 or newer, and Git for repository scope detection. Clone targets macOS and Linux.

Once the plugin has been published on GitHub:

```sh
claude plugin marketplace add k-droscova/clone
claude plugin install clone@kdroscova-clone
```

For a checkout of the plugin, load it for one session from the project you want to discuss:

```sh
claude --plugin-dir /path/to/clone
```

## Try a first grill

```text
/clone:grill Plan a fix for upload retries that continue after cancellation.
```

Claude asks one concrete question at a time. Clone can call an engineering, QA, UX, scope, or product advisor, then use the advice and any approved preferences to reason about your choice. A first grill starts with your answers.

If you want help with routine choices, say something specific like “For this plan, pick regression tests that use the existing tools. Ask me if a test needs a new library.” Clone shows the choices it makes within that handoff. If a question needs your intent, it asks with a recommendation. The handoff lasts for that grill.

When the plan is ready, Clone can offer a preference based on what you said. **Review now** shows the evidence and lets you approve, edit, or dismiss it. **Review later** keeps it pending for the same review flow. Ending the session leaves pending suggestions available as well. On a later grill, Clone mentions new pending suggestions once.

| Command | What it does |
| --- | --- |
| `/clone:grill` | Run a planning interview with Clone's advice and optional handoffs. |
| `/clone:grill-me-humanly` | Run the interview with you as the answerer. |
| `/clone:ask` | Get advice on one decision. |
| `/clone:review` | Review the pending preferences from your grills. |

## Profile and project context

Claude Code gives the plugin a local data directory. Clone saves pending and approved preferences there with short excerpts of the human decisions that support them. The profile starts empty and learns from your new grills. Relevant excerpts and preferences enter the Claude session when it uses them for advice or review.

Clone starts from the repo, the task, and your approved preferences. An optional [project brief](references/decisions.md#project-brief) points to extra product sources or people to ask. With the marketplace install, put briefs in `plugins/data/clone-kdroscova-clone/projects/` under your Claude configuration directory, usually `~/.claude/`. You can approve preferences for one project or across your projects. Permission to decide is given separately for each grill.

## Development

```sh
python3 -m unittest discover -s tests
claude plugin validate --strict .
```

See [grill-me-humanly](https://github.com/k-droscova/skills) for the standalone interview skill. The bundled copy is based on [Matt Pocock's grill-me](https://github.com/mattpocock/skills) and carries its [MIT attribution](skills/grill-me-humanly/LICENSE.txt).

The plugin is released under the [MIT license](LICENSE).
