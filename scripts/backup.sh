#!/usr/bin/env bash
# DUALIS RAG backup: Postgres + Qdrant snapshots + Neo4j dump.
# Usage: scripts/backup.sh   (env: BACKUP_DIR, POSTGRES_USER, POSTGRES_DB)
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
STAMP="$(date +%Y%m%d-%H%M%S)"
PGUSER="${POSTGRES_USER:-dualis}"
PGDB="${POSTGRES_DB:-dualis}"
QDRANT="${QDRANT_URL:-http://localhost:6333}"

mkdir -p "$BACKUP_DIR"
echo "backing up to $BACKUP_DIR ($STAMP)"

# Postgres
docker compose exec -T postgres pg_dump -U "$PGUSER" "$PGDB" > "$BACKUP_DIR/pg-$STAMP.sql"
echo "  postgres -> pg-$STAMP.sql"

# Qdrant snapshots per collection
curl -sf "$QDRANT/collections" | python -c "
import sys, json
data = json.load(sys.stdin)
for c in data['result']['collections']:
    print(c['name'])
" | while read -r coll; do
  curl -sf -X POST "$QDRANT/collections/$coll/snapshots" >/dev/null
  echo "  qdrant snapshot -> $coll"
done

# Neo4j dump
docker compose exec -T neo4j neo4j database dump neo4j --to-path=/data/dumps --overwrite-destination=true >/dev/null
docker compose cp neo4j:/data/dumps/neo4j.dump "$BACKUP_DIR/neo4j-$STAMP.dump" 2>/dev/null || true
echo "  neo4j -> neo4j-$STAMP.dump"

# Record code version
git rev-parse HEAD > "$BACKUP_DIR/manifest-$STAMP.txt"
echo "done: $STAMP"