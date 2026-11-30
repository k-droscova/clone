---
name: review
description: Review pending preferences learned during Clone-assisted grills. Use when the user wants to see, approve, edit, dismiss, or defer Clone's proposed preferences.
disable-model-invocation: true
---

# Review Clone's suggestions

Read `${CLAUDE_PLUGIN_ROOT}/references/review.md`. List pending proposals:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" pending
```

Show one proposal at a time with the exact wording, scope, reason and human evidence. Let the user approve it, edit it and approve the revised version, dismiss it, or leave it pending. Use `${CLAUDE_SESSION_ID}` as the source for approvals and dismissals.

A proposal affects advice when approved. The user can finish the review at any point. If the list is empty, say so.
