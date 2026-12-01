# Agent Git Protocol

This document describes the mandatory Git protocol for the AI agent-executor
(TECHNICAL_SPECIFICATION.md §2) and the `make ship` helper that enforces it.

## The iron rule

After **every** successful action the agent MUST make an atomic commit and
`git push` to the agent branch. An action is not complete until the remote
confirms that its HEAD equals the local commit (`PUSH_OK`). A local commit
without a push is an unfinished action.

## One action = one green increment

An action is a finished, verified increment that:

- implements a concrete requirement;
- leaves the branch with all applicable checks green;
- contains no secrets or junk;
- has a test proving the behavior (except pure-docs changes);
- is committed **and pushed**;
- has confirmation that the remote HEAD equals the local SHA.

Not actions: saving a file, mid-refactor, "almost done", running the linter,
creating an empty module. But a bundle of ten unrelated changes is not one action
either. Granularity: one meaningful green increment.

## Algorithm (per §2.3)

| Step | Action |
|---|---|
| 1 | `git fetch origin`; `git status --short` |
| 2 | Review `git diff` (no stray files, secrets, debug) |
| 3 | `make verify-fast` (ruff, format, mypy, targeted pytest) |
| 4 | Secret scan staged; no file > 5 MB; no `.env` |
| 5 | `git add -- <exact paths>` (never `-A`/`.`) |
| 6 | `git diff --cached --check` |
| 7 | Commit (Conventional Commits + requirement ID + verified command) |
| 8 | `git fetch origin`; `git rebase origin/<branch>` if branch exists on remote |
| 9 | Re-run fast checks if rebase changed anything |
| 10 | `git push -u origin <branch>` |
| 11 | Compare `git rev-parse HEAD` with `git ls-remote --heads origin <branch>` |
| 12 | Check CI for the new SHA; red CI is the next priority |

## Commit format

```text
<type>(<scope>): <subject>

<why: what and why, 1-3 sentences>

Refs: FR-XXX-NN, AC-NN
Verified: <exact verification command>
Agent: <agent name>
```

Types: `feat`, `fix`, `test`, `docs`, `refactor`, `perf`, `build`, `ci`, `chore`,
`security`. Scopes: `ingestion`, `retrieval`, `graph`, `crag`, `orchestrator`,
`crew`, `api`, `web`, `eval`, `infra`, `docs`, `security`, `repo`.

Forbidden messages: `wip`, `fix`, `update`, `changes`, `final`, `asdf`, `test2`.

## `make ship`

```bash
make ship MSG="feat(api): add SSE query endpoint" \
          PATHS="src/dualis/api/query.py tests/api/test_query_stream.py"
```

`scripts/agent_ship.py` (and the PowerShell analog `scripts/agent_ship.ps1`)
implement §2.9:

1. Branch must start with `agent/` (unless `--bootstrap`).
2. `PATHS` non-empty, no forbidden files.
3. Run `make verify-fast`.
4. Secret-scan staged files (gitleaks; skipped if absent).
5. Reject files > 5 MB.
6. `git add --` only the given paths.
7. Validate the commit message (Conventional Commits).
8. Commit.
9. Fetch/rebase; re-verify if rebase changed anything.
10. Push.
11. Compare remote SHA with local.
12. Print `PUSH_OK sha=<sha> branch=<branch>` or
    `PUSH_FAILED stage=<stage> error=<code>`.

Exit codes: `0` ok, `10` checks, `11` secret/size, `12` push,
`13` nothing to commit, `14` wrong branch.

`scripts/verify_remote_sync.sh <branch>` performs step 11 standalone.

## If push is impossible (§2.6)

| Situation | Action |
|---|---|
| No `origin` | Stop; request URL or permission to create. |
| Auth error | Stop; do not print the token; ask user to check `gh auth status`/SSH. |
| Network down | 3 retries (2, 4, 8 s); then stop, keep local commit, print `PUSH_PENDING`. |
| Non-fast-forward | `fetch` + `rebase`; never force-push. |
| Pre-commit hook failed | Fix the cause; never `--no-verify`. |
| Secret staged | Remove from index and file; rotate if already pushed. |
| File > 5 MB | Do not commit; compress or use LFS with approval. |
| Red CI | Fixing it is the next action; no new features. |

After three failed push attempts the agent MUST stop.

## Report format (§2.10 / §29.5)

```text
PHASE: 0 — Bootstrap
ACTION: <what was done>
REQ: <requirement ids>
VERIFY: make verify-fast -> passed
TEST: pytest <file> -> N passed
COMMIT: <subject>
PUSH: PUSH_OK <sha> <branch>
CI: queued/passed/failed (<url>)
NEXT: <next increment>
BLOCKERS: none
```

"Done" without `PUSH_OK` and a CI reference is forbidden.