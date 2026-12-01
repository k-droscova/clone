# Clone for Claude Code

Clone helps you work through software decisions one question at a time. It learns the preferences you approve and uses them alongside project rules, code and advice from specialist agents. For example, approve "Prefer existing test tools for small regression tests" once, and every later grill in that repo uses it when Clone guesses, or chooses for you, how to test a fix.

## Install

Clone runs on macOS and Linux, with Claude Code, Python 3.9 or newer, and Git.

```sh
claude plugin marketplace add k-droscova/clone
claude plugin install clone@kdroscova-clone
```

## Commands

| Command | What it does |
| --- | --- |
| `/clone:grill` | Work through a plan with Clone's advice and optional handoffs for this grill. |
| `/clone:grill-me-humanly` | Run a planning interview where you answer each question. |
| `/clone:ask` | Get Clone's advice on one decision. |
| `/clone:review` | Review pending preferences and standing permissions, or revoke and replace approved ones. |

A handoff lets Clone make one kind of planning choice for you during one grill. A standing permission is a handoff you approve in `/clone:review` that lasts until you revoke it. Neither lets Clone edit, run, post or publish anything.

## Try it

Start Claude Code in a repo you're working on (`cd your-repo && claude`), then type `/clone:grill` followed by a change you're planning. Lines starting with `>` are what you type.

```text
> /clone:grill Plan a fix for upload retries that continue after cancellation.
How should the fix be tested?
  A) A unit test in tests/test_queue.py with the existing FakeClock (recommended)
  B) An integration test against a local HTTP server
> A
Clone guessed A (unit test with the existing FakeClock): hit.

Plan: in _attempt(), stop when the upload was cancelled; test it with FakeClock.
New suggestion: "Prefer existing test tools for small regression tests."
Review now or Review later?
```

Before each question, Clone asks its advisors and privately guesses which option you will pick. The guess is separate from its recommendation and is scored once you answer. After the plan, Clone may suggest preferences that your answers support. A suggestion does nothing until you approve it. After that, Clone uses it to guess your answers, to make the choices you hand off, and in the advice `/clone:ask` gives.

```mermaid
flowchart BT
  subgraph each["Each question"]
    direction LR
    Q[Open question] --> A[Advisors] --> G["Clone's guess (hidden)"] --> Y[You answer, guess scored]
  end
  subgraph after["After the plan"]
    direction LR
    S[Suggestion] --> R["/clone:review"] --> P[Approved preference]
  end
  each -- after the plan --> after -- used in later grills --> each
```

## Learn more

- [How a grill works](docs/how-it-works.md): a grill step by step, advisors and the decider, handoffs, what Clone never does
- [How Clone learns](docs/learning.md): suggestions, review, standing permissions, predictions, what is stored where
- [Project briefs](docs/briefs.md): point Clone at your product sources with `.claude/clone.md`
- [Advisors](docs/advisors.md): change, add or switch off advisors per repo or for every repo
- [Kick-start](docs/kick-start.md): load decision rules you already keep elsewhere
- [Upgrading](docs/upgrading.md), [Development](docs/development.md), [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md)

The bundled `/clone:grill-me-humanly` is based on [Matt Pocock's grill-me](https://github.com/mattpocock/skills) and includes its [MIT attribution](skills/grill-me-humanly/LICENSE.txt). A standalone [grill-me-humanly skill](https://github.com/k-droscova/skills) is also available. Clone is [MIT licensed](LICENSE).
