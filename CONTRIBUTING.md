# Contributing to DUALIS RAG

Thanks for your interest. DUALIS RAG is built phase by phase by an AI
agent-executor following a strict Git protocol
([`docs/agent-protocol.md`](docs/agent-protocol.md)).

## Getting started

```bash
make bootstrap   # uv sync --extra dev (+ pnpm install when apps/web exists)
make up          # docker compose: postgres, redis, qdrant, neo4j, api
make doctor      # verify service health
make verify-fast # ruff + format + mypy + unit tests
```

## Ground rules

- Work on an `agent/<phase>-<slug>` branch; `main` is protected.
- One change = one green increment: code + test + docs.
- Conventional Commits only; no `wip`/`fix`/`update`/`final`.
- No secrets, no `.env`, no files > 5 MB, no `git add -A`, no `--no-verify`,
  no force-push to `main`.
- Every increment is pushed and the remote SHA is verified (`PUSH_OK`).
- No stubs or `NotImplementedError` in `src/`; no skipped tests to make CI green.
- English-first for code comments, docs and commit messages; UI strings live in
  `apps/web/locales/en.json` (source of truth) and `ru.json`.

## Tests

- Unit: `tests/unit`
- Contract: `tests/contract`
- Integration: `tests/integration`
- E2E: `tests/e2e`
- Security: `tests/security`

Run `make test` for the full suite. Coverage for core modules must stay ≥ 85%.

## License

By contributing you agree that your contributions are licensed under
Apache-2.0 (code) and CC BY 4.0 (docs and demo data).