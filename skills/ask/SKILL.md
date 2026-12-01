---
name: ask
description: Get Clone's read-only advice on one software decision using relevant advisors and approved preferences. Use when the user wants to ask Clone a single trade-off without starting a grill.
disable-model-invocation: true
argument-hint: "[one decision to consider]"
---

# Ask Clone

Decision: $ARGUMENTS

If the question is missing, ask for it. Read `${CLAUDE_PLUGIN_ROOT}/references/decisions.md`.

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" --cwd "${CLAUDE_PROJECT_DIR}" context
```

Check relevant repo evidence, the optional project briefs that `context` lists under `briefs`, and the actual task. Use the decision protocol to consult the appropriate advisor from the ones `context` resolves for this repo, and Clone. Show each of `context`'s `advisor_warnings` in one line. When `advisor_errors` is not empty, show it in one line, naming each file and line to fix, then continue with the advisors `context` lists. If `context` fails for another reason, state the failure and follow the decision protocol's fallback. Report the recommendation, its concrete consequence, and any missing decision. When the evidence settles it, cite that evidence. When it depends on the user's judgment or product intent, say what the user needs to decide and show Clone's lean. Present this as advice. Unlike a grill, ask records no prediction and scores nothing. Keep the working tree and profile read-only during this command.
