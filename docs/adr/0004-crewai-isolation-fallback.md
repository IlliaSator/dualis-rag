# ADR-0004: CrewAI Isolation and Fallback

- **Status:** Accepted
- **Date:** 2026-12-01
- **Deciders:** Agent-executor, product owner
- **Phase:** 0

## Context

Deep, cross-handbook investigations benefit from a role-based team (lead
investigator, equipment specialist, operations specialist, evidence auditor).
CrewAI provides this, but it is a second agent runtime with its own loop and
state. Two risks must be controlled: (1) CrewAI must never become a second
orchestrator or write to the databases; (2) CrewAI may conflict with the
LangChain/LangGraph versions pinned for the rest of the stack.

## Decision

- **Invocation:** CrewAI runs only inside a single LangGraph node, only in
  `deep` mode, and only when the query is complex, cross-handbook, or CRAG
  failed. It is never invoked on the fast/balanced path.
- **Isolation:** Crew tools are read-only, tenant-scoped, size- and time-limited.
  Crew has no DB write access, no shell, no arbitrary network, and cannot call
  LangGraph (no recursion). This is enforced statically (import-linter: `crew`
  must not import `orchestrator`) and at runtime (tool permission checks).
- **Output contract:** Crew returns a Pydantic-validated report whose evidence IDs
  must come from actual tool calls; invented IDs are rejected.
- **Limits:** `max_iter`, `max_rpm`, overall timeout, token/cost budget; on breach → abort.
- **Fallback:** on error/timeout/invalid report, fall back to the balanced path and
  mark the response `crew_fallback`.
- **Version isolation (fallback plan):** if CrewAI conflicts with the pinned
  LangChain/LangGraph versions, CrewAI is moved into a separate `crew-worker`
  process exposing an HTTP contract. The LangGraph node calls that contract. This
  keeps the core environment clean and is the documented fallback.

## Consequences

- Cost is bounded: the expensive team runs only where the cheap path failed.
- The core dependency tree stays consistent; the `crew-worker` split is available
  without redesigning the query path.
- Crew can never corrupt sources or leak chain-of-thought; failures degrade to a
  normal balanced answer with a visible marker.
- Every Crew run is traced (roles, tools, tokens, cost, prompt versions) for audit.