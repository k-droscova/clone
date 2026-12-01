# Development

Before you open a pull request, follow [Contributing](../CONTRIBUTING.md).

## Run a local checkout

If you have a local checkout of this repo, you can load it for a single session. Run Claude from the project you want to discuss.

```sh
claude --plugin-dir /path/to/clone
```

A local checkout keeps its data in its own folder, apart from the marketplace install's; see [What is stored, and where](learning.md#what-is-stored-and-where).

## Tests

```sh
python3 -m unittest discover -s tests
claude plugin validate --strict .
```

Clone needs Python 3.9 or newer. The tests run on Python 3.9, the oldest supported version, and on the newest Python release.

GitHub Actions runs the unit tests on Linux and macOS with Python 3.9 and the newest Python.

## Evals

The eval suite in `evals/` checks how the agents behave, using a small fixture app in `tests/fixtures/uploads-app`. Each case asks one agent one question and grades the answer: the recommendation, the evidence it finds, its flags, its format and its length. A full run:

```sh
claude plugin eval . --ablation none --scaffold --model sonnet --judge-model opus --no-publish
```

- `--scaffold` lets each case copy the fixture into its working directory, followed by the case's own `files/` folder when it has one, such as the two briefs in `product-briefs-disagree`.
- `--ablation none` skips the no-plugin comparison, because every case calls a Clone agent by name.
- A full run of three runs per case costs about $2.60.
- Use `--case '<glob>' --runs 1` while iterating on one agent.
