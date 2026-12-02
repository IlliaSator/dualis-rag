# Runbook: Backup & Restore

## Backup (run `scripts/backup.sh`)
- Postgres: `pg_dump` → `backups/pg-<stamp>.sql`.
- Qdrant: snapshot per active collection via `POST /collections/<name>/snapshots`.
- Neo4j: `neo4j database dump` → `backups/neo4j-<stamp>.dump`.
- Metadata: `git rev-parse HEAD` recorded in `backups/manifest-<stamp>.txt`.

## Restore (run `scripts/restore.sh`)
1. `docker compose up -d postgres qdrant neo4j`.
2. `psql -f backups/pg-<stamp>.sql`.
3. Qdrant: `POST /collections/<name>/snapshots/<snap>/recover`.
4. Neo4j: `neo4j database load <dump>`.
5. `make doctor` → 7/7; `dualis stats` matches.

## Schedule
- Nightly backup; weekly restore drill in staging. Backups are access-controlled.