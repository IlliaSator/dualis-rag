# ADR-0005: English-First Locale Policy with Russian on Demand

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** Agent-executor, product owner
- **Phase:** 0

## Context

The product must be presentable on international GitHub (English-first) while
fully serving a Russian-speaking audience. The two handbooks may contain documents
in either language, and citation quotes must remain in the original language.
A naive "auto-detect the query language" approach produces mixed-language answers
and mistranslated citations.

## Decision

- **Default locale:** `en`. Supported locales: `en`, `ru`.
- **Resolution order:** explicit `locale` (API/UI) → `Accept-Language` → cookie/UI
  profile (`dualis_locale`) → `en`. The query language never overrides an explicit choice.
- **Auto-detect:** disabled by default; `AUTO_DETECT_QUERY_LOCALE=true` may enable it
  only for requests with no locale/header, and the resolved locale is echoed in `response.locale`.
- **UI:** visible `LanguageSwitcher` (EN | RU) in the header, persisted in cookie and
  profile; switching does not reset the dialog; statuses, errors and new answers switch
  language; previous messages keep their language with a badge.
- **Prompts:** English canonical; `ru` variants for answer/verifier/safety with identical
  rules; `response_language` is passed to the model; the verifier checks `language_ok`.
- **Citations:** quotes are never translated; a translated quote in the body is marked
  `(translated from ...)` / `(перевод с ...)`.
- **Public artifacts:** English-first (`README.md`, docs, ADRs, release notes, demo);
  `README.ru.md` and `docs/ru/` are additions.
- **Formatting:** numbers/dates/units via `Intl.*`; source units are not translated.
- **Eval:** metrics computed per locale; release gate is EN; RU correctness must be
  within 5 p.p. of EN; `locale_accuracy ≥ 0.98`; cross-lingual subset included.

## Consequences

- International visitors get a coherent English experience; Russian users get a
  first-class, fully functional locale (including conflicts, graph, admin).
- No hardcoded Russian strings in React; all UI strings come from message catalogs
  (`locales/en.json` is the source of truth, `ru.json` the translation).
- Cross-lingual retrieval is supported: an English query also searches Russian
  documents and vice versa, with original-language citations.
- Adding a new locale is a config + catalog change, not a core rewrite (P2).