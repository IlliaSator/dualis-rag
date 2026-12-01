# DUALIS RAG

> **Два справочника. Один проверяемый ответ.**

[English version](README.md)

DUALIS RAG (Dual-Source Agentic RAG) — production-oriented демонстрация
мультиагентной RAG-системы с проверяемыми цитатами, которая отвечает на вопросы
по **двум независимым справочникам**, не сливая их в один индекс.

- **Справочник A — `equipment`:** оборудование, параметры, коды отказов, запчасти.
- **Справочник B — `operations`:** процедуры, допуски, роли, графики ТО, охрана труда.

Каждое фактическое утверждение в ответе имеет **проверяемую цитату** на точный
фрагмент источника. Если справочники расходятся, система показывает конфликт,
классифицирует его и применяет явное правило приоритета, а не усредняет числа.
Если доказательств недостаточно — система честно отказывается.

> **Статус:** Phase 0 (bootstrap). Репозиторий строится по фазам.
> См. [`docs/plan.md`](docs/plan.md) и нормативное ТЗ
> [`docs/TECHNICAL_SPECIFICATION.md`](docs/TECHNICAL_SPECIFICATION.md).

## Зачем две БД и два агентских фреймворка?

| Задача | Технология | Причина |
|---|---|---|
| Семантический + лексический поиск фрагментов | **Qdrant** | Dense + sparse, payload-фильтры, алиасы версий |
| Сущности, факты, многошаговые связи, конфликты | **Neo4j** | Граф — другой тип знания, а не копия векторов |
| Оркестрация запроса | **LangGraph** | Детерминированный автомат: состояние, checkpoint, HITL, стриминг |
| Глубокое межсправочное расследование | **CrewAI** | Ролевая команда, только `deep`, read-only инструменты |
| Интеграционный слой | **LangChain** | Загрузчики, документы, эмбеддинги, retrievers, промпты |

`LangGraph` владеет процессом. `CrewAI` — вложенный расследователь, а не второй
оркестратор. `CRAG` — политика (оценка достаточности + корректирующие действия), а не библиотека.

## Быстрый старт

```bash
make bootstrap   # установить uv-зависимости + pnpm-зависимости
make up          # docker compose: postgres, redis, qdrant, neo4j, api, worker, web
make doctor      # проверить здоровье всех сервисов
```

Затем откройте веб-интерфейс на `http://localhost:3000` и задайте вопрос по-английски
(по умолчанию) или переключитесь на русский переключателем языка.

## Структура репозитория

```text
src/dualis/        Python-пакет (contracts, config, ingestion, retrieval, graph,
                   crag, orchestrator, crew, verification, api, evaluation, workers)
apps/web/          Next.js UI (English default, Russian on demand)
prompts/           Версионированные шаблоны промптов (не в коде)
config/            YAML-конфигурация (retrieval, crag, crew, ontology, pricing, ...)
data/demo/         Синтетический демо-корпус (CC BY 4.0)
data/eval/         Вопросы для оценки и gold evidence
tests/             unit / contract / integration / e2e / security
docs/              Документация, ADR, протокол агента
scripts/           agent_ship, bootstrap, doctor, seed, eval
infra/             Docker, Postgres, Neo4j, Qdrant, Caddy
```

## Разработка

```bash
make verify-fast   # ruff + format check + mypy + целевой pytest
make verify        # полный набор проверок
make test          # полный набор тестов
```

## Языковая политика

Английский — язык по умолчанию для UI, ответов, README и docs. Русский —
полноценная локаль, включаемая явно через `LanguageSwitcher` или `locale=ru`.
Цитаты всегда остаются в языке оригинала.

## Лицензия

- Код: [Apache-2.0](LICENSE)
- Документация и демо-данные: CC BY 4.0 (см. [`data/demo/LICENSE`](data/demo/LICENSE))

Сторонние лицензии — в [`LICENSES.md`](LICENSES.md).