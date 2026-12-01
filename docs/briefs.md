# Project briefs

A brief is an optional Markdown file that points Clone to a project's product sources and the people to ask. It can also [set the repo's advisors](advisors.md). A repo, a task and your answers are enough to start, so you can add a brief later.

A project can have two briefs:

- the **repo brief**, `.claude/clone.md` in the repo, which you can keep to yourself or share with your team
- your **personal brief**, in Clone's data folder, for notes that don't belong in a file the repo might share

Clone passes both to its advisors and the decider.

## Repo brief

A repo brief is a Markdown file at `.claude/clone.md` in the top folder of the repo. Use it as an index: where the product rules live, who decides open product questions, which rules files matter. It needs no header, because its place in the repo says which repo it belongs to.

```markdown
# Shop

- Order rules: see docs/orders.md.
- Unresolved checkout behavior: ask the product owner.
```

### Personal or shared with the team

Many repos ignore `.claude/*` in `.gitignore`. There the brief is yours and stays on your machine. To share it with your team, add an exception after that line and commit the file, the way some repos already share `.claude/skills/`:

```gitignore
.claude/*
!.claude/clone.md
```

- The exception works only after `.claude/*`. A repo that ignores the whole folder with `.claude/` hides everything in it from Git, so change that line to `.claude/*` first.
- In a repo that doesn't ignore `.claude/`, keep the brief personal by adding `.claude/clone.md` to `.git/info/exclude`.
- Clone reads the file the same way in every case and doesn't warn about either choice.

### Worktrees

Clone reads `.claude/clone.md` in the current checkout. When the current checkout has none, Clone reads the main checkout's, the first entry that `git worktree list` shows. One gitignored brief in the main checkout therefore serves every linked worktree. A brief in the current checkout always wins, so a branch can commit its own brief and change it.

- **Bare repo:** `git worktree list` shows the bare repo's own folder first, so put the shared brief there, for example in `shop.git/.claude/clone.md`.
- **`--separate-git-dir`:** a clone made this way shows its Git folder first, so Clone can't find its main checkout. Give each worktree its own brief.
- **Outside Git,** Clone reads `.claude/clone.md` in the folder it runs in.

## Your personal brief

You can also keep a brief of your own in Clone's data folder, for notes that don't belong in a file the repo might share. Put it in the `projects/` folder there as a `.md` file, such as `projects/shop.md`; Clone skips any other file there without a warning. The data folder depends on the install; see [Where Clone keeps your data](learning.md#what-is-stored-and-where).

That folder holds briefs for every repo, so start the file with a header naming the `project` that `context` prints:

```markdown
<!-- clone-scope: project:github.com/example/shop -->
# Shop, my notes

- My open questions for the product owner: see my notes app.
```

The `project` is the repo's Git origin, with the host in lowercase, such as `project:github.com/example/shop`. A repo without a remote uses `path:` and the absolute path of its main checkout.

## When both briefs exist

Clone uses both, and yours comes first: where they disagree, including on advisors, your personal brief wins.

- `context` lists them in `briefs`, highest precedence first, each with its `path` and its `source`, `personal` or `repo`.
- Clone passes both paths to its advisors and the decider.
- A repo without a repo brief works as before, with your personal brief alone.

Keep one personal brief per project. If two or more files in `projects/` carry the same project's header, Clone reads none of them: this is the one case where a personal brief is not read. `context` names them all in `advisor_errors` and asks you to keep one. Until then, the repo brief, `advisors.md`, your preferences and your permissions work as usual.
