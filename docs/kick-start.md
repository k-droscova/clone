# Kick-start a learning database

If you already keep decision rules elsewhere, load them once into an empty store instead of starting from nothing. Write them as a `load` file, check it with a dry run, then load it.

## Find the data folder

Load into the folder Claude Code gives Clone (`${CLAUDE_PLUGIN_DATA}`), or Clone never reads the rules. The folder depends on how you run Clone:

| Install | Data folder |
| --- | --- |
| Marketplace (`claude plugin install clone@kdroscova-clone`) | `~/.claude/plugins/data/clone-kdroscova-clone` |
| Local checkout (`claude --plugin-dir /path/to/clone`) | `~/.claude/plugins/data/clone-inline` |

To check which one a session uses, run `/clone:review` and look at the `--data-dir` in the command it runs.

## Load

Run these from a checkout of this repo, with that folder:

```sh
DATA=~/.claude/plugins/data/clone-kdroscova-clone
python3 scripts/profile.py --data-dir "$DATA" load --input rules.json --dry-run
python3 scripts/profile.py --data-dir "$DATA" load --input rules.json
```

- The dry run checks every record and reports the counts per table and any warnings, such as a folder scope that Clone would never match. It writes nothing.
- `load` works only on an empty store. It checks the whole file first, and writes nothing if any record is invalid.
- If a load is cut off partway, the folder may hold only this file's predictions. Run the same load again to finish it. Otherwise the refusal names the file that already holds records.

**Load only rules you approved yourself.** A loaded `active` record counts as approved. From the next grill on, Clone uses a preference to guess your answers, to make the choices you hand off, and in the advice `/clone:ask` gives, and a permission lets Clone choose.

## The load file

A load file has `"version": 2` and up to three tables: `preferences`, `permissions` (standing permissions) and `predictions`. Leave out a table you don't need. Each record is complete, with every field present and no others:

```json
{
  "version": 2,
  "preferences": [
    {
      "id": "p-5d0c8e3b9a1f4d27",
      "text": "Keep tests next to the existing tests for the same module.",
      "scope": "global",
      "project": null,
      "kind": "tests",
      "origin": "explicit",
      "status": "active",
      "why": "I asked for this in code review.",
      "conditions": null,
      "exclusions": null,
      "evidence": [],
      "approval": {"source": "my notes", "quote": "Yes, always.", "at": "2026-01-05T09:00:00+00:00"},
      "dismissal": null,
      "revocation": null,
      "withdrawal_reason": null,
      "supersedes": [],
      "created": "2026-01-05T09:00:00+00:00",
      "updated": null
    }
  ]
}
```

## Field rules

- **IDs** are `p-` for a preference, `d-` for a permission or `q-` for a prediction, followed by 16 lowercase hex characters and unique in the file. The prefixes are opaque labels; `d-` doesn't stand for a word. Clone keeps the IDs.
- **scope** is `global`, `project:<host>/<path>` with the Git origin as `context` prints it (the host in lowercase), or `path:<folder>` with the absolute path of the main checkout of a repo without a remote.
- **project** is the project or folder key where the rule was proposed (`project:…` or `path:…`), or null. It is never `global`.
- **kind** is `product`, `architecture`, `tests`, `scope`, `process`, `learning` or `other`. **origin** is `explicit` or `inferred`, and an inferred record needs evidence.
- **status** is `pending`, `active`, `dismissed`, `withdrawn` or `revoked`. An active record needs `approval` (`source`, `quote` and `at`), and a pending or dismissed record has none. A dismissed record needs `dismissal` with the same fields. A revoked one needs `revocation` (`source`, `quote`, `at` and `reason`), and a withdrawn one needs `withdrawal_reason`. `dismissal`, `revocation` and `withdrawal_reason` are null on records of any other status.
- **evidence** items have `source`, `question` and `answer`, plus an optional `ref`. Keep them to short excerpts.
- A permission needs `conditions` (when it applies) and `exclusions` (when Clone asks instead).
- **supersedes** lists the records this one replaced. Each must be another record in the same table, revoked, and with the same scope.
- **Times** are ISO 8601 with seconds, an optional 3- or 6-digit fraction, and `Z` or an offset: `2026-01-05T09:00:00Z` or `2026-01-05T09:00:00.123+01:00`. Clone stores `Z` as `+00:00`.
- A **prediction** has `id`, `session`, `question`, `lean`, `why`, `kind`, `scope`, `recommendation`, `departed`, `shown_before_answer`, `source` (`grill` or `import`), `predicted_at`, `status` (`waiting`, `answered` or `expired`), and `reply`, `verdict` (`hit`, `miss` or `needs-review`) and `answered_at` once answered. A `grill` prediction's question includes its lettered options (`A) …`, `B) …`); an `import` keeps its original wording. Clone counts imported predictions separately from the ones it makes in grills.
