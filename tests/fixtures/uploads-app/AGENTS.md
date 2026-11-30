# Rules for coding agents

- Business logic lives in `uploads/core`. Adapters for HTTP, storage and analytics live in `uploads/adapters` and `uploads/analytics.py`.
- Core code never imports adapters. Adapters depend on core interfaces.
- Pass collaborators through constructors. No module-level singletons.
- Retries use `uploads/core/retry.py`. Don't write ad-hoc retry loops.
- Tests use the fakes in `tests/fakes.py` (`FakeClock`, `FakeTransport`). Never sleep in tests.
- CI runs `python -m unittest discover -s tests` (see `.github/workflows/test.yml`).
- Web components use the design-system `Button` and `StatusBadge` from `web/src/components`.
