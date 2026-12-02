# DUALIS RAG

[![CI](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/IlliaSator/dualis-rag)](https://github.com/IlliaSator/dualis-rag/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

> **Два справочника. Один проверяемый ответ.**

[English](README.md) · [Документация](https://illiasator.github.io/dualis-rag/)

Citation-first RAG по **двум независимым справочникам** (`equipment`, `operations`),
которые не смешиваются. Каждое утверждение цитирует точный фрагмент; конфликты
разрешаются явным правилом приоритета; при нехватке данных — честный отказ.

## Ключевое

- **Проверяемо** — каждое утверждение цитирует реальный фрагмент.
- **Два источника** — справочники остаются раздельными.
- **Конфликты** — разрешаются приоритетом, без усреднения.
- **Агентно** — LangGraph + вложенный read-only CrewAI (deep) + политика CRAG.
- **Свой LLM и данные** — OpenAI-совместимый провайдер; Markdown/CSV/PDF.

## Быстрый старт

Требуется: Docker (запущенный демон), `uv`, `make`, Python 3.12, Node 22 + pnpm.

```bash
# 1) Запустить демон Docker (один раз)
#   Windows/macOS: запустить Docker Desktop
#   Linux:         sudo systemctl start docker
docker info

# 2) Поднять стек (контейнеры) и проверить
make bootstrap
make up          # docker compose up -d --build (postgres, redis, qdrant, neo4j, api, worker, web)
make doctor      # 7/7

# 3) Загрузить демо-корпус
uv run dualis ingest --manifest data/demo/manifest.equipment.yaml  --base-dir data/demo/equipment
uv run dualis ingest --manifest data/demo/manifest.operations.yaml --base-dir data/demo/operations
```

Откройте **http://localhost:3000** (по умолчанию английский; RU — переключателем).

> `make up` поднимает контейнеры; демон Docker должен быть уже запущен.

## Использование

- **Web** — `http://localhost:3000`: чат с цитатами и блоком конфликта.
- **CLI** — `uv run dualis search --query "..."`, `uv run dualis stats`, `uv run dualis eval`.
- **API** — `http://localhost:8000`: `POST /query`, `GET /query/stream` (SSE), `/health/ready`, `/metrics`.

```bash
curl -s -X POST localhost:8000/query -H 'Content-Type: application/json' \
  -d '{"query":"compare maintenance interval for N-204"}'
```

## LLM (мозг) и свои данные

- **Подключить реальный LLM:** задайте `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `EMBEDDING_MODEL` в `.env` — адаптер реализован (OpenAI-совместимый). См. [docs/llm.md](docs/llm.md).
- **Свои документы:** создайте манифест на справочник и `uv run dualis ingest`. См. [docs/bring-your-own-data.md](docs/bring-your-own-data.md).

## Архитектура

| Задача | Технология |
|---|---|
| Векторный поиск (dense + sparse) | Qdrant |
| Граф (сущности, факты, конфликты) | Neo4j |
| Оркестрация | LangGraph |
| Глубокое расследование | CrewAI (вложенный, read-only) |
| API / UI | FastAPI (SSE) / Next.js (EN, RU) |
| Источник истины | PostgreSQL |

## Разработка

```bash
make verify-fast   # ruff + format + mypy + unit-тесты
make test          # полный набор
```

## Документация и лицензия

- [Сайт docs](https://illiasator.github.io/dualis-rag/) · [ТЗ](docs/TECHNICAL_SPECIFICATION.md) · [План](docs/plan.md) · [ADR](docs/adr/README.md) · [Runbooks](docs/runbooks/deployment.md)
- Код: [Apache-2.0](LICENSE) · Данные и docs: CC BY 4.0 · [Сторонние лицензии](LICENSES.md)