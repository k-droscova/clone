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

## How learning works

When the plan is ready, Clone can suggest a preference based on what you said. For example, “Use the existing test harness for small regression fixes when it can cover the behavior.”

- **Review now** opens the suggestion with the evidence behind it. Approve it, edit it, or dismiss it.
- **Review later** leaves the same suggestion pending in `/clone:review`. Ending the session leaves it there too.
- An approved preference guides future advice. A handoff gives Clone permission to make a choice in the current grill.

Clone starts with an empty profile and learns from new grills. It mentions new pending suggestions once at the start of a later grill.

## Install

Clone targets macOS and Linux. It uses Claude Code, Python 3.9 or newer, and Git to recognize the same project across checkouts.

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
| `/clone:review` | Review pending preferences from your grills. |

## Profile and project context

Claude Code gives Clone a local data directory. Clone stores pending and approved preferences with short excerpts of the human decisions that support them. Relevant preferences and excerpts enter the Claude session when it uses them for advice or review. Preferences can apply to one project or across your projects.

An optional [project brief](references/decisions.md#project-brief) points Clone to product sources and people to ask. With the marketplace install, put briefs in `plugins/data/clone-kdroscova-clone/projects/` under your Claude configuration directory, usually `~/.claude/`. A repo, a task, and your answers are enough to start.

## Development

```sh
python3 -m unittest discover -s tests
claude plugin validate --strict .
```

The eval suite in `evals/` checks how the agents behave, using a small fixture app in `tests/fixtures/uploads-app`. Each case asks one agent one question and grades the answer: the recommendation, the evidence it finds, its flags, its format and its length. Run it before merging a prompt change:

```sh
claude plugin eval . --ablation none --scaffold --model sonnet --judge-model opus --no-publish
```

`--scaffold` lets each case copy the fixture into its working directory. `--ablation none` skips the no-plugin comparison, because every case calls a Clone agent by name. A full run of three runs per case costs about $2.60. Use `--case '<glob>' --runs 1` while iterating on one agent.

The standalone [grill-me-humanly skill](https://github.com/k-droscova/skills) is also available separately. The bundled copy is based on [Matt Pocock's grill-me](https://github.com/mattpocock/skills) and includes its [MIT attribution](skills/grill-me-humanly/LICENSE.txt).

Clone is [MIT licensed](LICENSE).
