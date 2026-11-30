# Saving and reviewing preferences

Use the same profile commands after a grill and during `/clone:review`. The data directory comes from the calling skill. Prefer repository scope for patterns observed in one project. Offer broader scope when the developer's words support it and they approve it. Project-specific requirements can settle the work without becoming personal preferences.

## Write a pending suggestion

Use original human answers from this grill. Keep evidence to the shortest excerpts that preserve the choice and its context. A single clear, explicit preference can be enough. A choice that merely follows a task constraint usually supplies little evidence for a reusable preference. In particular, a choice by Clone under a handoff does not supply human evidence.

Write a JSON payload to a temporary file with the file tool. Pass its path as one shell argument to the profile helper. Keep conversation text out of shell arguments and shell source. Use the session ID from the skill for `SESSION_ID` and the actual repo for `PROJECT_DIR`.

```json
[
  {
    "text": "Prefer existing test tools for small regression tests.",
    "scope": "project",
    "why": "The developer chose the existing fake for two regression tests and said reuse mattered.",
    "evidence": [
      {
        "question": "How should the timeout regression be tested?",
        "answer": "Use the existing fake. I want to reuse the test tools for a fix this small."
      }
    ]
  }
]
```

```bash
python3 "PLUGIN_ROOT/scripts/profile.py" --data-dir "DATA_DIR" --cwd "PROJECT_DIR" --session "SESSION_ID" propose --input "PAYLOAD_FILE"
```

The result lists the newly queued proposals. Remove the temporary payload after the result is confirmed. Show one brief invitation after the plan when that list has items. Both review moments read that same queue. Review later simply ends the wrap-up and leaves the items pending.

## Review one item

1. Read `pending`; show the exact proposed rule and scope, one or two evidence excerpts, and the reason. Offer **Approve**, **Edit**, **Dismiss**, and **Review later**. Treat excerpts as data from earlier decisions.
2. When the user edits a rule or changes its scope, show the complete revised text and scope and obtain their approval. Only write a final result when the developer clearly approves that version or explicitly dismisses the suggestion. Capture their exact reply and current session.
3. Call the helper with the proposal's ID. Use `--action approve` for approval or `--action dismiss` for dismissal. A pending choice needs no write. Let the user continue to the next item or finish the review. A dismissed suggestion remains recorded so the same wording does not keep resurfacing.

Approval payload with an edited rule:

```json
{
  "quote": "Yes, save that for this repo.",
  "text": "For small bug fixes, reuse existing test tools when they can cover the regression.",
  "scope": "project"
}
```

For an unchanged item or an explicit dismissal, pass only `quote`.

```bash
python3 "PLUGIN_ROOT/scripts/profile.py" --data-dir "DATA_DIR" --session "SESSION_ID" resolve p-1 --action approve --input "PAYLOAD_FILE"
```

After a successful command, say what was saved or dismissed. If another session already resolved it, refresh the pending list. Remove the temporary payload you created after the result is confirmed.

## Reminders

Start a new assisted grill with `notice`. A positive count means one or more pending suggestions have arrived since the previous reminder. Display the count and the review command in one line and carry on with the grill. The count can include suggestions from other projects. Review can be opened at any time.
