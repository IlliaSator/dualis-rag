# Runbook: Deployment

## Preconditions
- `make up` healthy (`make doctor` → 7/7).
- `.env` present (never committed); images pinned by digest in production.

## Deploy
1. `git pull` on the release tag.
2. `make bootstrap` (uv sync + pnpm install).
3. `docker compose up -d --build`.
4. `make doctor` → all `ok`.
5. Smoke: `curl -s localhost:8000/health/ready` and `dualis eval --dataset data/eval/questions.jsonl`.

## Rollback
See [rollback.md](rollback.md).

## Post-deploy
- Watch `/metrics` (query_total, abstain_total, conflict_total).
- Tail `docker compose logs -f api worker web`.