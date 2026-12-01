# Contributing

## Before you start

- Open an issue before a bigger change, such as a new command, agent or storage format, so we can agree on the direction first.
- Small fixes, such as a typo or a broken test, can go straight to a pull request.

## Checks

Run both before you open a pull request:

```sh
python3 -m unittest discover -s tests
claude plugin validate --strict .
```

The unit tests must pass on Python 3.9, the oldest supported version, and on the newest Python release. CI runs both.

## Prompt changes

Unit tests can't show how the agents behave. If you change `agents/`, `skills/` or `references/`, add an eval note to the pull request:

- which cases in `evals/` cover the change
- the results, or why you didn't run them

```text
Evals: qa-cancel-regression, scope-introduced-crash
Results: 1 run each, all graders passed
```

The eval suite calls a model for every case, so a full run costs money. While you iterate, run one case once:

```sh
claude plugin eval . --case qa-cancel-regression --runs 1 --ablation none --scaffold --model sonnet --judge-model opus --no-publish
```

`--case` also takes a glob, such as `'scope-*'`.

## Test data

Tests, fixtures and eval cases use synthetic data only. Never commit real profile data, briefs or decision excerpts.

## Pull requests

- A pull request merges only with green CI and every review thread resolved.
- Pull requests merge with "Rebase and merge", so each commit lands on `main` as you wrote it.

## License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
