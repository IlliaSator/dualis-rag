# Runbook: Incident response

## Severity
- **SEV1**: no answer path (API down / both indices down).
- **SEV2**: degraded (vector-only, no graph/conflicts).
- **SEV3**: single-tenant or single-handbook issue.

## First 5 minutes
1. `make doctor` — which check fails.
2. `curl -s localhost:8000/health/ready` and `/metrics`.
3. `docker compose ps` and `docker compose logs --tail=100 api`.

## Mitigate
- Vector store down → API returns 503 (no fabricated answers). Restore Qdrant from snapshot.
- Neo4j down → degraded (vector-only), conflicts suppressed. Expected.
- LLM provider down → predictable degradation + circuit breaker; retry later.

## Communicate
- Status in the incident channel; update `docs/runbooks/incident.md` with a timeline.

## Postmortem
- Root cause, blast radius, detection, fix, follow-ups. No secrets in the report.