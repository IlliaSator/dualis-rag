# Runbook: Rollback (index + app)

## Index rollback (per handbook)
1. List versions: `docker compose exec -T qdrant sh -c 'ls /qdrant/storage/collections'`.
2. Switch alias back:
   ```bash
   curl -X PATCH http://localhost:6333/collections/aliases \
     -H 'Content-Type: application/json' \
     -d '{"actions":[{"update_alias":{"alias_name":"hb_equipment_active","collection_name":"hb_equipment_<prev_run>"}}]}'
   ```
3. Registry: `dualis admin rollback --handbook equipment --to-run <prev_run>` (Neo4j flags).
4. Verify: `dualis search --query "max temperature N-204"` returns the old version.

## App rollback
1. `docker compose up -d` with the previous image tag/digest.
2. `make doctor` → 7/7.

## Data
Restore from [backup-restore.md](backup-restore.md) if the index is corrupted.