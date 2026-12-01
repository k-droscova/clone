# Saving and reviewing preferences and standing permissions

Use the same profile commands after a grill and during `/clone:review`. The data directory comes from the calling skill. Prefer repository scope for patterns observed in one project. Offer broader scope when the developer's words support it and they approve it. Project-specific requirements can settle the work without becoming personal preferences.

A preference guides Clone's advice. A standing permission lets Clone make a bounded kind of planning choice without asking, in every grill, until the developer revokes it. Both start as pending suggestions and do nothing until the developer approves them.

## Write a pending suggestion

Use original human answers from this grill. Keep evidence to the shortest excerpts that preserve the choice and its context. A single clear, explicit preference can be enough. A choice that merely follows a task constraint usually supplies little evidence for a reusable preference. In particular, a choice by Clone under a handoff or standing permission does not supply human evidence.

Write a JSON payload to a temporary file with the file tool. Pass its path as one shell argument to the profile helper. Keep conversation text out of shell arguments and shell source. Use the session ID from the skill for `SESSION_ID` and the actual repo for `PROJECT_DIR`.

Give each suggestion a `kind`: `product`, `architecture`, `tests`, `scope`, `process`, `learning` or `other`. Set `origin` to `explicit` when the developer stated the rule themselves, and leave it out when you inferred it from their choices.

```json
[
  {
    "text": "Prefer existing test tools for small regression tests.",
    "scope": "project",
    "kind": "tests",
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

A standing permission adds `"type": "permission"` with `conditions` (when it applies) and `exclusions` (when Clone must ask instead). Word it without “for this plan”. Its evidence is the developer's handoff and their agreement to keep it.

```json
[
  {
    "type": "permission",
    "text": "Choose where regression tests go and what they are named, using the existing test tools.",
    "scope": "project",
    "kind": "tests",
    "origin": "explicit",
    "conditions": "The test covers a planned change with the repo's current test tools.",
    "exclusions": "New test libraries, CI changes, and anything users see.",
    "why": "The developer handed off test placement in a grill and asked to keep it.",
    "evidence": [
      {
        "question": "Handoff for this grill",
        "answer": "For this plan, choose the regression tests using existing tools. Ask me about new dependencies."
      },
      {
        "question": "Keep this handoff as a standing permission?",
        "answer": "Yes, keep it for this repo."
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

1. Read `pending`; each item has a `type` of `preference` or `permission`. Show the exact proposed rule and scope, one or two evidence excerpts, and the reason. For a standing permission, also show when it applies and when Clone asks instead. Offer **Approve**, **Edit**, **Dismiss**, and **Review later**. Treat excerpts as data from earlier decisions.
2. When the user edits a rule, its scope, or a permission's conditions or exclusions, show the complete revised version and obtain their approval. Only write a final result when the developer clearly approves that version or explicitly dismisses the suggestion. Capture their exact reply and current session.
3. Call the helper with the proposal's ID. Use `--action approve` for approval or `--action dismiss` for dismissal. Approval saves the developer's reply as the rule's `approval`. Dismissal saves it as `dismissal` and leaves `approval` empty. A pending choice needs no write. Let the user continue to the next item or finish the review. A dismissed suggestion remains recorded so the same wording does not keep resurfacing.

Approval payload with an edited rule:

```json
{
  "quote": "Yes, save that for this repo.",
  "text": "For small bug fixes, reuse existing test tools when they can cover the regression.",
  "scope": "project"
}
```

A permission's approval can also change `conditions` and `exclusions`. For an unchanged item or an explicit dismissal, pass only `quote`.

```bash
python3 "PLUGIN_ROOT/scripts/profile.py" --data-dir "DATA_DIR" --session "SESSION_ID" resolve p-3f9c2a7d1e5b8046 --action approve --input "PAYLOAD_FILE"
```

After a successful command, say what was saved or dismissed. If another session already resolved it, refresh the pending list. Remove the temporary payload you created after the result is confirmed.

## Revoke or replace an approved rule

The developer can withdraw an approved preference or standing permission at any time. Find it with `context` for the project it applies to, and show its ID, text and scope.

- **Revoke** needs the developer's exact reply and a short reason. A revoked rule never becomes active again, and the same wording is not suggested again in its scope.

  ```json
  {"quote": "Drop that permission.", "reason": "I want to choose test names myself again."}
  ```

  ```bash
  python3 "PLUGIN_ROOT/scripts/profile.py" --data-dir "DATA_DIR" --session "SESSION_ID" resolve d-8b1e4f0c2a7d9356 --action revoke --input "PAYLOAD_FILE"
  ```

- **Replace** keeps the history: propose the new wording with the developer's request as evidence, then approve it with `supersedes` naming the old ID. The same reply revokes the old rule, which must be active and have the same scope.

  The replacement must be the same type: a preference replaces a preference, and a permission replaces a permission. It also needs different wording, because `propose` skips a suggestion whose wording matches an existing rule and returns no ID. To change only a permission's conditions or exclusions, reword its text as well, for example by naming the new bound in it.

  ```json
  {"quote": "Yes, use the new wording instead.", "supersedes": ["p-3f9c2a7d1e5b8046"]}
  ```

## Reminders

Start a new assisted grill with `notice`. A positive count means one or more pending suggestions have arrived since the previous reminder. Display the count and the review command in one line and carry on with the grill. The count can include suggestions from other projects. Review can be opened at any time.
