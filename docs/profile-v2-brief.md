# Profile store v2: brief for the design grill

Goal: extend `scripts/profile.py` so the plugin can hold everything the author's existing private Clone store holds, then import that store. After that, the private setup can run on the plugin instead of its own copy.

Nobody else uses the plugin yet, and this machine has no plugin data. So v2 needs no downgrade path and no v1 data migration. The only data to bring in is the private store.

## Today: v1

`profile.json` in `${CLAUDE_PLUGIN_DATA}` has this shape:

```json
{"version": 1, "preferences": [{"id": "p-1", "text": "…", "proposed_text": "…", "scope": "global | project:<host/path> | path:<folder>",
  "project": "…", "why": "…", "evidence": [{"source": "<session>", "question": "…", "answer": "…"}],
  "status": "pending | active | dismissed", "reminded": false, "review": {"source": "<session>", "quote": "…"}}]}
```

Commands are `context`, `pending`, `notice`, `propose` and `resolve`. `resolve` can only approve or dismiss a pending item.

What v1 cannot do:

- Revoke or replace an approved preference.
- Record a preference's kind.
- Record a prediction and score it.
- Keep a handoff beyond the current grill.

Two implementation details also need attention:

- `notice` rewrites the whole file on every call, so on every grill start (`scripts/profile.py:124-132`).
- IDs are `p-{len(records)+1}` (`scripts/profile.py:174`).

## The private store to import

A single `memory.json` (version 1) holds these tables. Counts are as of 2026-11-30.

| Table | Count | Notes |
| --- | --- | --- |
| preferences | 66 | 38 active, 19 dropped, 8 withdrawn, 1 revoked; 17 explicit and 49 inferred; active ones are 10 global, 19 project and 9 path scoped |
| delegations | 2 | 1 active and 1 dropped; standing, scoped responsibilities |
| predictions | 172 | 121 waiting and 51 answered (25 hit, 4 miss, 22 needs-review) |
| observations | 3,600 | evidence harvested from transcripts, stored as separate files of about 15 MB in total |

**Preference fields v1 lacks:**

- `kind`: product, architecture, tests, scope, process or learning
- `origin`: explicit or inferred
- `conditions` and `exclusions`
- `approval` (source, quote and time)
- `created` and `updated`
- `withdrawal_reason` and `supersedes`

**Statuses:** proposed, active, dropped, withdrawn and revoked. A revoked rule must never come back as active.

**IDs:** `p-` or `d-` followed by 16 hex characters of a SHA-256 over scope and text. They are stable and also serve as the duplicate key.

**Scopes:**

- The private store doesn't lowercase the host in `project:` scopes. v1 does.
- The private store matches `path:` scopes on subfolders. v1 needs an exact match and resolves worktrees to the main checkout.
- So the 9 active path-scoped preferences could stop applying after import.

**Delegations:**

- Each has a kind, scope, conditions, exclusions and an approval receipt.
- Automation checks them with a lookup by ID, kind and working directory.
- A grill handoff in v1 is the per-grill version of the same idea.

**Predictions:**

- Each records the session, the exact question with lettered options and its fingerprint, the predicted decision, why, kind, scope and the time.
- Only a later, non-historical reply in the same session scores a prediction: hit, miss or needs-review.
- Nothing expires waiting predictions.

## Already raised by Clone's advisors

These came from smoke and eval runs on this repo:

- **IDs:**
  - Use random IDs for new records, or keep imported hashed IDs.
  - The importer must re-key clashes.
  - Importing the same store twice needs a stored source ID.
- **Version field:** keeping version 1 with optional keys mattered only for other people running older plugin versions. Nobody does yet.
- **Delegations:** storing them inside `preferences` would make older code treat them as preferences.
- **Prediction growth:** predictions keep questions and answers, so retention and file growth need a decision.
- **Test imports:** a test that runs `import profile` can load Python's standard `profile` module instead of the script.

## Out of scope for v2

- harvesting evidence from transcripts
- weekly reminders and desktop notifications
- adapters for other automation
- a read-only hook for the advisors

## Decisions to settle

A suggested order; the grill may find a better one.

1. What v2 must hold: kinds, revoke and supersede, predictions, delegations, the importer.
2. Layout: one file, or separate files for fast-growing tables such as predictions.
3. IDs, and how imported IDs are kept or re-keyed.
4. Statuses, and how the private statuses map onto them.
5. Scope matching: subfolders for `path:`, and project normalization.
6. Predictions: who records them during a grill, when, and how they are scored and expired.
7. Delegations and handoffs: one concept or two.
8. The importer: dry run, repeat runs, what to skip (observations?), and how evidence is excerpted.
9. Tests.
