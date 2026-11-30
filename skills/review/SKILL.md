---
name: review
description: Review pending preferences and standing permissions learned during Clone-assisted grills, or revoke and replace approved ones. Use when the user wants to see, approve, edit, dismiss, defer, revoke or replace Clone's preferences or standing permissions.
disable-model-invocation: true
---

# Review Clone's suggestions

Read `${CLAUDE_PLUGIN_ROOT}/references/review.md`. List pending proposals:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/profile.py" --data-dir "${CLAUDE_PLUGIN_DATA}" pending
```

Show one proposal at a time with the exact wording, scope, reason and human evidence. For a standing permission (`type: delegation`), also show when it applies and when Clone asks instead. Let the user approve it, edit it and approve the revised version, dismiss it, or leave it pending. Use `${CLAUDE_SESSION_ID}` as the source for approvals, dismissals and revocations. Each is saved separately with the user's exact reply: a dismissal never counts as an approval.

A proposal affects advice, or for a permission lets Clone choose, only once approved. When the user asks to revoke or replace an approved rule, follow the reference: list the active rules with `context` for that project, then revoke it with their reply and reason, or approve a replacement that supersedes it. The user can finish the review at any point. If nothing is pending, say so.
