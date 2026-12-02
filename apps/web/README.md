# DUALIS RAG Web (Next.js)

English-first UI with a Russian switch. Chat over the DUALIS RAG API with
verifiable citations and a conflict block.

## Develop

```bash
pnpm install
pnpm dev          # http://localhost:3000
```

Set `NEXT_PUBLIC_API_BASE` to point at the API (default `http://localhost:8000`).

## Build

```bash
pnpm build
pnpm start
```

## E2E

```bash
pnpm test:e2e     # Playwright (mocked API)
```

## i18n

`locales/en.json` is the source of truth; `locales/ru.json` is the translation.
The active locale comes from the `dualis_locale` cookie (default `en`).