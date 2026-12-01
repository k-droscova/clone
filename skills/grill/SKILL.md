---
name: grill
description: Work through a software plan one decision at a time with Clone and its advisors. Use when the user wants a Clone-assisted planning interview, decision suggestions, or a handoff for routine decisions in a single grill.
disable-model-invocation: true
argument-hint: "[plan or change to discuss]"
---

# Clone-assisted grill

Topic: $ARGUMENTS

1. Read the bundled interview instructions at `${CLAUDE_PLUGIN_ROOT}/skills/grill-me-humanly/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/references/decisions.md` and the profile commands below. If the topic is unclear, ask what to plan. Keep the interview in this conversation.
2. Load the active profile and the project briefs that `context` lists under `briefs`. Run the notice command once at the start of this grill. When it reports a positive count, mention it in one line with `/clone:review`, then continue. When `context` lists standing permissions under `permissions`, list each one briefly: its ID, what it lets Clone choose, when it applies and when Clone asks instead. When it lists advisors from the shared defaults or a brief, or roles in `advisors_off`, name them in one line, and show each of its `advisor_warnings` in one line. When `advisor_errors` is not empty, show it in one line, naming each file and line to fix, then continue with the advisors `context` lists. Begin with a fresh handoff and an empty list of human decisions.
3. Follow the interview instructions. Inspect the repo, current task and prior answers first. Cite choices those sources already settle and move on. For each open question, consult Clone before the human answers. Ask one question at a time with your own recommendation and concrete options. Use the human's choice and reasoning as the learning evidence.
4. A developer can explicitly hand off a bounded choice in this grill, such as “For this plan, choose the regression tests using existing tools. Ask me about new dependencies.” State your understanding of what it covers and excludes. Ask for clarification if the grant is unclear. Apply it only within this grill and only when the advice and facts settle the choice. A standing permission works the same way, except that the developer approved it in `/clone:review` and it lasts until revoked. A learned preference influences advice. A handoff or standing permission permits a specific decision. Treat each new dependency, open product decision, behavior change or disputed recommendation as a question for the human unless already settled by the task or repo. Handoffs and standing permissions concern planning decisions and carry no execution or publishing permissions.
5. When using a handoff or standing permission, report the choice and its reason in one line that starts with “Clone chose” and names what allowed it: “your handoff for this grill” with the matching part, or the permission's ID and text. When you need the developer, show why and provide a recommendation. Keep a running record in the conversation of choices from the human, project sources and Clone. Invite the human to correct the choices as the plan comes together.
6. Present the finished plan first. Include any choices Clone made and any remaining blockers. Each new invocation starts a new grill with its own authority. Work stops at the plan unless the user separately asks to implement it.

## Predictions

Clone predicts each answer before the developer gives it, so its guesses can be checked against real decisions.

1. Before you ask the developer an open question, record Clone's prediction with `predict`. Pass the question exactly as you will ask it, with lettered options on their own lines (`A) …`, `B) …`), the DECISION block's Lean, Why and Kind, and your own recommended letter. A choice Clone makes under a handoff or standing permission gets no prediction, and neither does a question the sources already settle.
2. Ask the question without Clone's Lean. If the developer asks to see Clone's guess first, show it, and remember that it was shown.
3. Right after the reply, run `score` with the reply exactly as written. Set `shown_before_answer` to true when the guess was shown first.
4. Show one line with the result in words, for example: “Clone guessed B (keep the existing fake), from your rule ‘Prefer existing test tools for small fixes’: hit.” Name the preference only when Clone's Why relied on one. The result is `hit`, `miss` or `needs review`. The score is automatic only when both Clone's Lean and the reply are plain option letters. Anything else reads as needs review, including a letter that isn't one of the options. When the guess was shown first, add that it is left out of the hit rate.

If `predict` fails, ask the question anyway and skip the score. If `score` fails, say so in one line and continue.

## Learning at the end

Read `${CLAUDE_PLUGIN_ROOT}/references/review.md`. Propose only preferences supported by human choices or explicit preferences in this grill. Quote short relevant evidence, default to project scope, and keep generated decisions and assumptions out of the evidence. A specific choice for this task may have no lesson. When no useful proposal exists and no handoff was granted, the plan is the last thing to show.

Save new suggestions as pending, then offer **Review now** or **Review later** in one short note after the plan. Name the new suggestions. Review now uses the same steps as `/clone:review`. Later or silence leaves each suggestion pending. Human approval of its exact wording and scope activates a preference.

When the developer granted a handoff in this grill, offer to keep it as a standing permission, in the same note as any suggestions or on its own when there are none. Show the drafted permission: the handoff reworded so it no longer says “for this plan”, its scope, when it applies (conditions) and when Clone must ask instead (exclusions). Save it as a pending permission only if the developer accepts. Like a preference, it stays inactive until they approve it in review.

## Profile commands

Use the project directory for the code under discussion. For a typical grill in the current project, run:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" --cwd "${CLAUDE_PROJECT_DIR}" context
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" notice
```

Write each prediction and score payload to a temporary file with the file tool, and pass only its path. Keep conversation text out of shell arguments.

```json
{"question": "Where should the cancel regression test go?\nA) Next to the queue tests\nB) In a new file", "lean": "A", "why": "Your rule keeps tests next to the tests for the same module.", "kind": "tests", "recommendation": "A"}
```

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" --cwd "${CLAUDE_PROJECT_DIR}" --session "${CLAUDE_SESSION_ID}" predict --input "PAYLOAD_FILE"
```

The result holds the prediction ID. After the reply, score it with `{"reply": "<the developer's reply, verbatim>", "shown_before_answer": false}`:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" score PREDICTION_ID --input "PAYLOAD_FILE"
```

Use `${CLAUDE_SESSION_ID}` as the source when the review instructions need a session ID. If a profile command fails, state the specific failure. The human can still choose the plan decisions.
