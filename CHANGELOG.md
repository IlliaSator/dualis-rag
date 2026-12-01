# Changelog

All notable changes to DUALIS RAG are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added — Phase 0 (bootstrap)

- Repository hygiene: Apache-2.0 code license, English-first `README.md` with
  `README.ru.md`, `.gitignore`, `.gitattributes`, `.editorconfig`.
- Normative specification copied to `docs/TECHNICAL_SPECIFICATION.md` and a phase
  plan in `docs/plan.md`.
- ADR-0001..0005 (tech stack, Qdrant, Neo4j, CrewAI isolation, English-first locale).
- Python tooling: `uv`-managed 3.12 project, Ruff, mypy (strict), pytest.
- Health endpoints `/health/live` and `/health/ready` with contract tests.
- Docker Compose (Postgres, Redis, Qdrant, Neo4j, API) with healthchecks, plus a
  pinned Dockerfile, `.env.example` and a Makefile (`bootstrap`/`up`/`doctor`/`verify-fast`).
- Pre-commit hooks (ruff, format, mypy, gitleaks, hygiene).
- GitHub Actions CI (lint + unit + guarded web build) and a dependency-spike job.
- Agent ship tooling (`scripts/agent_ship.py`, `.ps1`, `verify_remote_sync.sh`) and
  `docs/agent-protocol.md`.

[Unreleased]: https://github.com/IlliaSator/dualis-rag/compare/main...agent/phase-0-bootstrap