# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| `v1.x` (public release) | Yes |
| `main` (development) | Best effort |

## Reporting a vulnerability

Please **do not** open a public issue for security vulnerabilities. Report them
privately to the maintainers via GitHub Security Advisories
("Report a vulnerability" on the repository) or by contacting the owner.

Include: description, affected version/commit, reproduction steps, and impact.
We aim to acknowledge within 3 working days and to ship a fix or mitigation
within 10 working days for critical issues.

## Security posture (see TECHNICAL_SPECIFICATION.md §19)

- All external requests are authenticated; `tenant_id` comes only from a verified token.
- Document text is untrusted: instructions inside documents are never executed.
- Secrets never enter Git, logs, traces, client bundles or API responses.
- Graph queries use parameterized templates only; the LLM never generates Cypher at runtime.
- Web search is disabled by default.
- Dependencies are scanned (`pip-audit`, `pnpm audit`, Trivy); lockfiles are mandatory.
- Uploads pass an allowlist, size limit and archive/macro checks.

## Hardening checklist for deployments

- [ ] Rotate any secret that was ever committed (history rewrite requires owner approval).
- [ ] Run behind TLS with HSTS and a restrictive CSP.
- [ ] Restrict admin endpoints to VPN/allowlist.
- [ ] Enable dependency and image scanning in CI.