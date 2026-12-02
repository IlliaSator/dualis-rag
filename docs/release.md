# Release v1.0.0

## GitHub topics

Set on the repository (Settings → Topics):

```text
rag, agentic-rag, crag, langgraph, crewai, qdrant, neo4j, fastapi, nextjs, citations, verifiable-ai, dual-source, industrial, maintenance, i18n
```

## Release checklist (§22.10)

- [ ] All phase exit criteria green; `make verify` passes.
- [ ] `docs/` complete (spec, plan, ADRs, runbooks, API reference).
- [ ] Demo GIF in `README.md` (assets/demo.gif) — generated from a real session.
- [ ] `CHANGELOG.md` for v1.0.0.
- [ ] CI green on `main`; security scans run.
- [ ] GHCR images published by `release.yml` on tag `v1.0.0`
      (`ghcr.io/<owner>/dualis-api`, `dualis-web`, `dualis-worker`).
- [ ] GitHub Release created with generated notes.
- [ ] GitHub Pages docs deployed (`pages.yml`).
- [ ] `CITATION.cff` valid; `LICENSES.md` current.
- [ ] Final report published.

## Cut a release

```bash
git tag -a v1.0.0 -m "DUALIS RAG v1.0.0"
git push origin v1.0.0
```

`release.yml` builds and pushes the three images to GHCR and creates the GitHub
Release. `pages.yml` deploys the docs.