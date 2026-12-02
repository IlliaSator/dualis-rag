#!/usr/bin/env bash
# DUALIS RAG restore: Postgres + Qdrant + Neo4j from a backup stamp.
# Usage: scripts/restore.sh <stamp>   (e.g. 20260101-120000)
set -euo pipefail

STAMP="${1:?usage: restore.sh <stamp>}"
BACKUP_DIR="${BACKUP_DIR:-./backups}"
PGUSER="${POSTGRES_USER:-dualis}"
PGDB="${POSTGRES_DB:-dualis}"
QDRANT="${QDRANT_URL:-http://localhost:6333}"

echo "restoring $STAMP from $BACKUP_DIR"

# Postgres
docker compose exec -T postgres psql -U "$PGUSER" -d "$PGDB" < "$BACKUP_DIR/pg-$STAMP.sql"
echo "  postgres restored"

# Qdrant: recover latest snapshot per collection
curl -sf "$QDRANT/collections" | python -c "
import sys, json
data = json.load(sys.stdin)
for c in data['result']['collections']:
    print(c['name'])
" | while read -r coll; do
  snap=$(curl -sf "$QDRANT/collections/$coll/snapshots" | python -c "
import sys, json
data = json.load(sys.stdin)
snaps = data['result'].get('snapshots', [])
print(snaps[-1]['name'] if snaps else '')
")
  if [ -n "$snap" ]; then
    curl -sf -X POST "$QDRANT/collections/$coll/snapshots/$snap/recover" >/dev/null
    echo "  qdrant recovered -> $coll ($snap)"
  fi
done

# Neo4j
docker compose cp "$BACKUP_DIR/neo4j-$STAMP.dump" neo4j:/data/dumps/restore.dump
docker compose exec -T neo4j neo4j database load neo4j --from-path=/data/dumps --overwrite-destination=true restore.dump
echo "  neo4j restored"

echo "restore complete: $STAMP"