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

## Какую проблему решает

Большинство RAG-демо делают одно из трёх: **галлюцинируют**, **смешивают несколько
источников в один ответ** или **не могут доказать**, откуда взялся ответ. DUALIS RAG
избегает всех трёх:

- **Проверяемо** — каждое утверждение цитирует точный фрагмент источника.
- **Два источника** — `equipment` и `operations` остаются раздельными; ответ не
  смешивает их незаметно.
- **Конфликты** — расхождения показываются и разрешаются явным правилом приоритета,
  а не усреднением.
- **Честно** — при недостатке данных — отказ или уточняющий вопрос, а не догадка.

## Где применять

- **Промышленная / техническая поддержка** — руководства по оборудованию +
  операционные процедуры (демо-домен: насосы, компрессоры, ТО, допуски, безопасность).
- **Комплаенс / регулируемые Q&A** — два свода правил (например, политика +
  регламент) с цитатами и обработкой конфликтов.
- **Референс-архитектура** — рабочий шаблон citation-first мультиисточникового
  agentic RAG на LangGraph + CrewAI + CRAG + Qdrant + Neo4j.
- **Исследования / обучение** — оркестрация, вложенные агенты, CRAG и проверяемые
  цитаты end-to-end.

Это **демонстрация / референс-реализация**, а не готовый SaaS.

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

Требуется: Docker + Docker Compose (запущенный), `uv`, `make`, Python 3.12, Node 22 + pnpm (или выполните команды вручную).

**Установка и запуск Docker** (один раз):
- **Windows / macOS:** установите Docker Desktop и запустите его (меню «Пуск» / Applications).
- **Linux:** установите Docker Engine, затем запустите демон:
  ```bash
  sudo systemctl start docker      # запустить сейчас
  sudo systemctl enable docker     # опционально: автозапуск
  ```

Проверьте, что демон запущен:
```bash
docker info
docker compose version
```

Затем:
```bash
make bootstrap   # установить uv-зависимости (+ pnpm для web)
make up          # поднять postgres, redis, qdrant, neo4j, api, worker, web
make doctor      # проверить здоровье -> 7/7
```

> `make up` запускает `docker compose up -d --build` (поднимает **контейнеры**). Демон Docker должен быть уже запущен (см. выше) — `docker compose up` сам демон не запускает.

CLI запускайте через `uv run dualis ...` (или активируйте `.venv`). Загрузка демо-корпуса:
```bash
uv run dualis ingest --manifest data/demo/manifest.equipment.yaml  --base-dir data/demo/equipment
uv run dualis ingest --manifest data/demo/manifest.operations.yaml --base-dir data/demo/operations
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
uv run dualis search --query "max temperature N-204"
uv run dualis stats
uv run dualis eval --dataset data/eval/questions.jsonl
uv run dualis admin rollback --handbook equipment --to-run <run_id>   # нужен admin-токен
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

## Подключение LLM (мозг)

По умолчанию конвейер работает офлайн (детерминированный хэш-эмбеддер + правила +
экстрактивные ответы), чтобы демо запускалось без ключей. Для реального «мозга»
задайте провайдера в `.env` (уже читается `config/settings.py`):

```bash
LLM_BASE_URL=https://api.openai.com/v1   # OpenAI-совместимый; Ollama: http://localhost:11434/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
EMBEDDING_MODEL=BAAI/bge-m3
RERANKER_MODEL=BAAI/bge-reranker-v2-m3
```

Адаптер провайдера реализован (`src/dualis/llm/provider.py`,
`src/dualis/llm/embeddings.py`): задайте env выше — система использует LLM для
синтеза ответа (каждый маркер `[evidence_id]` проверяется по реальным evidence;
при выдуманных id — откат к экстрактивному ответу) и эмбеддинги `bge-m3`. Без
`LLM_API_KEY` работает офлайн-детерминированный режим. LLM не пишет в БД и не
генерирует Cypher.

> `EMBEDDING_MODEL` должен обслуживаться тем же OpenAI-совместимым эндпоинтом
> (или задайте доступную там модель, например `text-embedding-3-large`).
> Reranker (`RERANKER_MODEL`) зарезервирован; по умолчанию используется MMR.

## Свои данные

Демо-корпус (насосы, компрессоры, коды отказов, допуски) **синтетический** — он нужен
только чтобы показать цитаты, конфликты и межсправочные связи. Замените его своими
данными:

1. Создайте **манифест** на каждый справочник (YAML):
   ```yaml
   handbook:
     id: equipment            # или operations
     title: Мой справочник по оборудованию
     authority: primary
     owner: Engineering
     default_acl: [demo-users]
     language: ru             # en | ru | multi
     profile: equipment_profile   # или operations_profile
     source: { type: local, path: data/my/equipment }
   documents:
     - doc_id: my-manual-1
       file: manual.md        # .md | .csv | .pdf (с текстовым слоем)
       title: Моё руководство
       doc_type: manual
       version: "1.0"
       effective_from: 2025-01-01
       language: ru
       authority: primary
       acl_groups: [demo-users]
   ```
2. Положите файлы в каталог и загрузите:
   ```bash
   uv run dualis ingest --manifest path/to/manifest.yaml --base-dir path/to/files
   ```
3. Повторите для второго справочника и задавайте вопросы (web/CLI/API).

Повторная загрузка того же манифеста **идемпотентна** (без дублей); новая загрузка
создаёт новую версию и атомарно переключает алиас (поддерживается откат).
Форматы: Markdown, CSV, PDF (с текстовым слоем). DOCX/HTML/XLSX — в планах.
Единицы, таблицы и условия сохраняются; некачественные таблицы попадают в карантин.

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

## Ограничения и устранение проблем

- **Офлайн по умолчанию** — без `LLM_API_KEY` используется детерминированный
  хэш-эмбеддер + правила + экстрактивные ответы (без реального LLM). Для ИИ задайте
  `LLM_*` (см. выше).
- **Reranker зарезервирован** — `RERANKER_MODEL` только в конфиге; по умолчанию MMR.
- **Docker daemon должен быть запущен** — иначе `make up`/`make doctor` падают
  (`doctor` показывает `degraded`).
- **Порты** — web `3000`, api `8000`, postgres `5432`, qdrant `6333`, neo4j `7474/7687`.
- **Форматы** — Markdown, CSV, PDF (текстовый слой); DOCX/HTML/XLSX в планах.
- **CrewAI** — реальные прогоны за extra `stack`; основной путь — LangGraph.

## Лицензия

- Код: [Apache-2.0](LICENSE)
- Документация и демо-данные: CC BY 4.0 (см. [`data/demo/LICENSE`](data/demo/LICENSE))

Сторонние лицензии — в [`LICENSES.md`](LICENSES.md).