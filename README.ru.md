# DUALIS RAG

[![CI](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml/badge.svg)](https://github.com/IlliaSator/dualis-rag/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/IlliaSator/dualis-rag)](https://github.com/IlliaSator/dualis-rag/releases)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

> **Два справочника. Один проверяемый ответ.**

[English version](README.md) · [Документация](https://illiasator.github.io/dualis-rag/)

DUALIS RAG (Dual-Source Agentic RAG) — citation-first RAG-система, которая
отвечает на вопросы по **двум независимым справочникам**, не сливая их:

- **Справочник A — `equipment`:** оборудование, параметры, коды отказов, запчасти.
- **Справочник B — `operations`:** процедуры, допуски, роли, графики ТО, охрана труда.

Каждое фактическое утверждение имеет **проверяемую цитату** на точный фрагмент.
При расхождении справочников система показывает конфликт, классифицирует его и
применяет явное правило приоритета (не усредняет). При недостатке данных — честно
отказывается.

## Как это работает

```text
вопрос -> анализ (интент, сущности, язык)
       -> поиск (Qdrant dense+sparse, Neo4j граф/факты) -> RRF + rerank
       -> CRAG-оценка (sufficient / partial / insufficient / conflict)
       -> ответ с цитатами  |  уточнение  |  отказ
```

- **LangGraph** владеет процессом (состояние, checkpoint, стриминг).
- **CrewAI** — вложенный read-only расследователь только для `deep`-запросов.
- **CRAG** — политика (оценка достаточности + корректирующие действия), не библиотека.
- **Qdrant** (векторы) и **Neo4j** (граф/факты/конфликты) — производные индексы;
  **Postgres** — источник истины.

## Быстрый старт

Требуется: Docker + Docker Compose, `uv`, `make` (или выполните команды вручную).

```bash
make bootstrap   # установить uv-зависимости (+ pnpm для web)
make up          # поднять postgres, redis, qdrant, neo4j, api, worker, web
make doctor      # проверить здоровье -> 7/7
```

Загрузите демо-корпус (два справочника):

```bash
dualis ingest --manifest data/demo/manifest.equipment.yaml  --base-dir data/demo/equipment
dualis ingest --manifest data/demo/manifest.operations.yaml --base-dir data/demo/operations
```

Откройте веб-интерфейс на **http://localhost:3000** и задайте вопрос по-английски
(по умолчанию) или переключитесь на русский переключателем языка.

## Использование

### Веб-интерфейс
- Задайте вопрос; каждый ответ показывает **цитаты** с дословными фрагментами.
- Конфликты отображаются отдельным **блоком конфликта**.
- Переключатель **EN | RU** (сохраняется; диалог не сбрасывается).

### CLI
```bash
dualis search --query "max temperature N-204"
dualis stats
dualis eval --dataset data/eval/questions.jsonl
dualis admin rollback --handbook equipment --to-run <run_id>   # нужен admin-токен
```

### HTTP API (FastAPI, http://localhost:8000)
```bash
curl -s localhost:8000/health/ready
curl -s -X POST localhost:8000/query \
  -H 'Content-Type: application/json' \
  -d '{"query":"compare maintenance interval for N-204"}'
curl -s localhost:8000/metrics        # Prometheus-счётчики
# SSE-стрим:
curl -N "localhost:8000/query/stream?query=vibration%20inspection"
```

## Архитектура

| Задача | Технология |
|---|---|
| Векторный поиск (dense + sparse) | Qdrant |
| Граф (сущности, факты, конфликты) | Neo4j |
| Оркестрация | LangGraph |
| Глубокое расследование | CrewAI (вложенный, read-only) |
| API | FastAPI (async, SSE) |
| UI | Next.js (English default, Russian on demand) |
| Реляционная БД | PostgreSQL |

## Структура репозитория

```text
src/dualis/        Python-пакет (contracts, config, ingestion, retrieval, graph,
                   crag, orchestrator, crew, api, evaluation, worker)
apps/web/          Next.js UI (English default, Russian on demand)
prompts/           Версионированные шаблоны промптов (не в коде)
config/            YAML-конфигурация (retrieval, crag, crew, ontology, pricing, ...)
data/demo/         Синтетический демо-корпус (CC BY 4.0)
data/eval/         Вопросы для оценки и gold evidence
tests/             unit / integration / e2e / security
docs/              Документация, ADR, протокол агента, runbooks
scripts/           agent_ship, doctor, gen_eval, loadtest, backup/restore
infra/             Docker-ассеты
```

## Разработка

```bash
make verify-fast   # ruff + format + mypy + unit-тесты
make verify        # полный набор проверок
make test          # полный набор тестов
```

## Документация

- [Сайт документации](https://illiasator.github.io/dualis-rag/) (MkDocs, GitHub Pages)
- [Техническое задание](docs/TECHNICAL_SPECIFICATION.md) — нормативные требования
- [План](docs/plan.md) — фазы и критерии выхода
- [ADR](docs/adr/README.md) — архитектурные решения
- [Runbooks](docs/runbooks/deployment.md) — деплой, откат, инциденты, бэкап

## Языковая политика

Английский — язык по умолчанию для UI, ответов, README и docs. Русский —
полноценная локаль, включаемая явно через `LanguageSwitcher` или `locale=ru`.
Цитаты всегда остаются в языке оригинала.

## Лицензия

- Код: [Apache-2.0](LICENSE)
- Документация и демо-данные: CC BY 4.0 (см. [`data/demo/LICENSE`](data/demo/LICENSE))

Сторонние лицензии — в [`LICENSES.md`](LICENSES.md).