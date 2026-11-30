---
name: grill
description: Work through a software plan one decision at a time with Clone and its advisors. Use when the user wants a Clone-assisted planning interview, decision suggestions, or a handoff for routine decisions in a single grill.
disable-model-invocation: true
argument-hint: "[plan or change to discuss]"
---

# Clone-assisted grill

Topic: $ARGUMENTS

1. Read the bundled interview instructions at `${CLAUDE_PLUGIN_ROOT}/skills/grill-me-humanly/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/references/decisions.md` and the profile commands below. If the topic is unclear, ask what to plan. Keep the interview in this conversation.
2. Load the active profile and applicable project brief. Run the notice command once at the start of this grill. When it reports a positive count, mention it in one line with `/clone:review`, then continue. Begin with a fresh handoff and an empty list of human decisions.
3. Follow the interview instructions. Inspect the repo, current task and prior answers first. Cite choices those sources already settle and move on. For each open question, consult Clone before the human answers. Ask one question at a time with your own recommendation and concrete options. Keep Clone’s prediction until the human answers. Compare it with the human’s actual choice. Use the human’s choice and reasoning as the learning evidence.
4. A developer can explicitly hand off a bounded choice in this grill, such as “For this plan, choose the regression tests using existing tools. Ask me about new dependencies.” State your understanding of what it covers and excludes. Ask for clarification if the grant is unclear. Apply it only within this grill and only when the advice and facts settle the choice. A learned preference influences advice. A handoff permits a specific decision in this plan. Treat each new dependency, open product decision, behavior change or disputed recommendation as a question for the human unless already settled by the task or repo. A handoff concerns planning decisions and carries no execution or publishing permissions.
5. When using a handoff, report the choice and its reason in one line with “Clone chose” and the matching permission. When you need the developer, show why and provide a recommendation. Keep a running record in the conversation of choices from the human, project sources and Clone. Invite the human to correct the choices as the plan comes together.
6. Present the finished plan first. Include any choices Clone made and any remaining blockers. Each new invocation starts a new grill with its own authority. Work stops at the plan unless the user separately asks to implement it.

## Learning at the end

Read `${CLAUDE_PLUGIN_ROOT}/references/review.md`. Propose only preferences supported by human choices or explicit preferences in this grill. Quote short relevant evidence, default to project scope, and keep generated decisions and assumptions out of the evidence. A specific choice for this task may have no lesson. When no useful proposal exists, the plan is the last thing to show.

Save new suggestions as pending, then offer **Review now** or **Review later** in one short note after the plan. Name the new suggestions. Review now uses the same steps as `/clone:review`. Later or silence leaves each suggestion pending. Human approval of its exact wording and scope activates a preference.

## Profile commands

Use the project directory for the code under discussion. For a typical grill in the current project, run:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" --cwd "${CLAUDE_PROJECT_DIR}" context
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" notice
```

Use `${CLAUDE_SESSION_ID}` as the source when the review instructions need a session ID. If a profile command fails, state the specific failure. The human can still choose the plan decisions.
