# How a grill works

`/clone:grill <topic>` runs a planning interview in your conversation. Clone asks one question at a time, each with its own recommendation and concrete options, and ends with a plan.

A first grill starts with your answers: Clone has learned nothing about you yet. It can still consult engineering, QA, UX and accessibility, product, scope or risk advisors before suggesting a choice. It checks the repo and earlier decisions so it can ask about the choices that are still open.

## A grill step by step

1. **Load.** Clone reads your approved preferences, your standing permissions and the project's [briefs](briefs.md). It mentions new pending suggestions once, lists each active standing permission, and names any advisor changes, warnings or errors from the briefs and shared defaults.
2. **Read first.** It inspects the repo, the task and your earlier answers. A choice those sources already settle is cited and skipped.
3. **Ask.** For each open question, Clone consults its advisors and the decider, records the decider's guess, then asks you with its own recommendation and options. The guess stays hidden.
4. **Score.** After you reply, Clone shows one line with the result, such as `Clone guessed A (unit test with the existing FakeClock): hit.`
5. **Plan.** The finished plan comes first, with any choices Clone made and any remaining blockers. Work stops at the plan unless you separately ask to implement it.
6. **Learn.** Clone may suggest preferences based on your answers, and offer to keep a handoff as a standing permission. See [How Clone learns](learning.md).

Each new `/clone:grill` starts a new grill with its own authority: no handoff, and an empty list of your answers. Approved preferences and standing permissions carry over.

## One decision

A question that the task, a written rule or an earlier decision already settles is cited and skipped. An open question goes to one or two advisors from the repo's resolved set: the built-ins, changed by the shared defaults and briefs. The decider then weighs their advice against your approved preferences. If a handoff or standing permission covers the question, Clone makes the choice and says so. Otherwise it records its guess, keeps it hidden, and asks you. Your answer scores the guess: hit, miss or needs review.

```mermaid
flowchart TD
  Q[Open question] --> S{"Already<br/>settled?"}
  S -- yes --> C[Cite it and move on]
  S -- no --> A["Advisors from this repo's set"]
  A --> D["Decider weighs the advice<br/>against your preferences"]
  D --> H{"Handoff or<br/>permission<br/>covers it?"}
  H -- yes --> CH["Clone chooses and names<br/>what allowed it"]
  H -- no --> G["Guess recorded, kept hidden"]
  G --> Y["You answer, and<br/>the guess is scored"]
```

For example, with the handoff "Choose regression tests using the existing tools", the question "Where should the cancel test go?" can end at "Clone chose". The question "Add a new mocking library?" is excluded, so it comes to you.

## Advisors and the decider

Advisors recommend. The decider predicts what you would choose. Clone asks neither to change anything.

- **Advisors.** Six are built in: `engineering`, `qa`, `ux`, `product`, `scope` and `risk`. A brief or a shared file can replace, add or switch off advisors for a repo; see [Advisors](advisors.md).
- **What an advisor sees.** Each starts fresh and sees only Clone's brief: the question and options with the recommendation, the task context, any ticket or design text you gave access to, the change, the repo path, the project briefs, and an instruction to work read-only. It replies with an ADVICE block: a recommendation, its confidence, the evidence, and flags such as `user-visible` or `product-decision`.
- **Independent advice.** Clone leaves your preferences out of the advisors' brief, so their advice stays independent. It applies them in the next step.
- **The decider** (`clone:decider`) gets the same question, your approved preferences, your earlier answers in this grill, the current handoff, your standing permissions, every ADVICE block and the briefs. It replies with a DECISION block: its guess (the Lean), its confidence, one sentence of why, and whether you need to decide.

The decider hands the question to you when any of these is true:

- it would ask for clarification itself
- the advisors disagree, or an advisor's flag makes it your call
- an option changes what users see or can do, and nothing already settles it
- it adds a dependency, changes the task's scope, or touches security, privacy or data that can't be restored
- an approved preference and the evidence point different ways
- only the recommendation supports a guess, and the choice is hard to undo

It still gives its guess. In a grill, the guess stays hidden until you answer. In `/clone:ask`, you see it up front.

## Handoffs

You can give Clone a narrow handoff for the current plan.

> Choose regression tests using the existing tools. Ask me if a test needs a new library.

- Clone says what it understands the handoff to cover and exclude, and asks if that is unclear.
- It chooses only inside that scope, and only when the advice and facts settle the choice.
- Each choice shows as one line that starts with "Clone chose", gives its reason, and names the part of the handoff that allowed it.
- A new dependency, an open product question, a behavior change or a disputed recommendation comes back to you with a recommendation.
- The handoff expires when the grill ends.

A standing permission is a handoff that lasts until you revoke it. Each grill lists the active ones, and a choice made under one names its ID. You approve and revoke them in `/clone:review`; see [Standing permissions](learning.md#standing-permissions).

## The other commands

- **`/clone:ask <decision>`** uses the same advisors and decider for a single decision, without a grill. It reports the recommendation, its concrete consequence, any decision that is still yours, and Clone's guess. It records no prediction and scores nothing.
- **`/clone:grill-me-humanly`** runs the planning interview without Clone. Claude asks plain-language questions with its own recommendation and a concrete scenario or code snippet for each option, and you answer every one.
- **`/clone:review`** handles everything Clone learned; see [How Clone learns](learning.md).

## What Clone never does

- Change your code during a grill or `/clone:ask`. Work stops at the plan unless you separately ask to implement it.
- Run, post or publish anything under a handoff or standing permission. Both cover planning decisions only.
- Ask an advisor to edit, run the app or tests, or post. The bundled advisors have only Read, Grep and Glob, and Clone's brief tells every advisor to work read-only. An advisor named in a brief or `advisors.md` has whatever tools its own agent file grants, so give it read-only tools; see [Read-only tools for an advisor](advisors.md#read-only-tools-for-an-advisor).
- Use a suggestion before you approve it, or count a dismissal as an approval.
- Bring back a rule you revoked.
- Treat its own confidence or guess as permission beyond your handoff and standing permissions.
