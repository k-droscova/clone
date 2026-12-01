# How Clone learns

Clone starts with an empty profile and learns from new grills, unless you [kick-start it](kick-start.md) with rules you already have. Nothing it learns takes effect until you approve it.

After the plan, Clone may suggest preferences that your answers support, and can offer to keep a handoff you gave as a standing permission. In `/clone:review` you approve, edit, dismiss or defer each one. Clone uses an approved preference to guess your answers, to make the choices you hand off, and in the advice `/clone:ask` gives. An approved standing permission lets it make one kind of choice itself.

```mermaid
flowchart LR
  A[Your answers in a grill] -- if they support a rule --> S[Pending suggestion]
  H[Your handoff in a grill] -- if you agree to keep it --> S
  S --> R{"/clone:review"}
  R -- later --> S
  R -- dismiss --> X["Dismissed: the same wording isn't<br/>suggested again in that scope"]
  R -- approve or edit --> P["Approved preference<br/>or standing permission"]
  P -- used in --> F["Later grills and /clone:ask"]
  P -- revoke --> V["Revoked: never comes back"]
```

## Suggestions

When the plan is ready, Clone can suggest a preference based on what you said. For example, "Use the existing test harness for small regression fixes when it can cover the behavior."

- Clone suggests only what your own choices or explicit preferences in this grill support, quoting short excerpts as evidence. A choice Clone made under a handoff or standing permission is not evidence, and a choice specific to one task may teach nothing.
- **Review now** opens the suggestion with the evidence behind it. Approve it, edit it, or dismiss it.
- **Review later** leaves the same suggestion pending in `/clone:review`. Ending the session leaves it there too.
- Clone mentions new pending suggestions once, at the start of a later grill. The count can include suggestions from other projects.

Each suggestion has a kind: `product`, `architecture`, `tests`, `scope`, `process`, `learning` or `other`.

## Reviewing

`/clone:review` shows one pending item at a time: its exact wording, scope, reason and evidence, and for a standing permission also when it applies and when Clone asks instead.

- **Approve** activates it.
- **Edit** changes the wording, the scope, or a permission's conditions and exclusions. Clone shows the full revised version and saves it only when you approve that version.
- **Dismiss** keeps it on record, so the same wording isn't suggested again in that scope.
- **Review later** leaves it pending. You can end the review at any point.

Clone saves your exact reply with every approval, dismissal and revocation. A dismissal never counts as an approval.

## Preferences, handoffs and standing permissions

- Clone uses an approved preference to guess your answers, to make the choices you hand off, and in the advice `/clone:ask` gives. A preference that points against the evidence sends the question back to you.
- A handoff gives Clone permission to make a choice in the current grill.
- A standing permission does the same in every grill until you revoke it.

## Standing permissions

A standing permission is a handoff that lasts. It names what Clone may choose, when that applies and when Clone must ask instead. For example:

- **Text:** Choose where regression tests go and what they are named, using the existing test tools.
- **Applies when:** the test covers a planned change with the repo's current test tools.
- **Ask instead for:** new test libraries, CI changes, and anything users see.

You approve each one in `/clone:review`, and you can revoke it there at any time. Each grill starts by listing the active permissions, and every choice Clone makes under one names it.

At the end of a grill where you gave a handoff, Clone can offer to keep it as a standing permission. Clone saves it only if you agree, and it does nothing until you approve it in review. Handoffs and standing permissions cover planning decisions only, never running, posting or publishing anything.

## Revoking and replacing

`/clone:review` can also revoke an approved preference or permission, or replace it with new wording. A revoked rule never comes back.

- **Revoke** needs your reply and a short reason. The same wording is never suggested again in that scope.
- **Replace** keeps the history: the new rule names the old one it supersedes, and the same reply revokes the old one. Both must be the same type and scope, and the new wording must differ. To change only a permission's conditions or exclusions, reword its text too.

## Scope

Preferences and permissions can apply to one project or across your projects. A suggestion defaults to the project it came from. Clone offers a broader scope when your words support it, and you approve that too.

Clone recognizes a project by its Git origin, so every checkout and worktree of a repo shares the same rules. A repo without a remote is recognized by the path of its main checkout, and a folder outside Git by its own path.

## Predictions and scoring

Clone also checks its own guesses. Before each question you answer in a grill, it records what it predicts you will choose, and keeps that guess hidden. After you reply, it shows one line such as "Clone guessed B (keep the existing fake), from your rule 'Prefer existing test tools for small fixes': hit". It names a rule only when the guess relied on one.

- When both Clone's guess and your answer are plain option letters, such as `B` or `A, C`, the answer is scored as a hit or a miss.
- Anything else, including a letter that isn't one of the options, is marked for review.
- If you ask to see the guess before answering, Clone shows it and leaves that question out of its hit rate.
- A choice Clone makes under a handoff or standing permission gets no prediction, and neither does a question the sources already settle.
- A prediction is scored once. One left unanswered for 30 days counts as expired.
- `/clone:ask` still shows Clone's guess up front and records nothing.

## What is stored, and where

Claude Code gives Clone a local data folder. Which one depends on how you run Clone:

| Install | Data folder |
| --- | --- |
| Marketplace (`claude plugin install clone@kdroscova-clone`) | `~/.claude/plugins/data/clone-kdroscova-clone` |
| Local checkout (`claude --plugin-dir /path/to/clone`) | `~/.claude/plugins/data/clone-inline` |

To check which one a session uses, run `/clone:review` and look at the `--data-dir` in the command it runs.

- `profile.json` holds pending and approved preferences and standing permissions, with short excerpts of the human decisions that support them.
- `predictions.json` holds each grill question, Clone's prediction and your reply, so Clone can score its guesses.
- `projects/` holds your [personal briefs](briefs.md#your-personal-brief).
- `advisors.md` holds your [shared advisor defaults](advisors.md#shared-defaults).

Relevant preferences and excerpts enter the Claude session when it uses them for advice or review.
