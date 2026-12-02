"""LangGraph state machine for the query path (§15).

Nodes: analyze -> retrieve -> grade (CRAG, incl. bounded refine) -> answer -> persist.
The only conditional branch is after analyze (out-of-scope/meta skip retrieval).
"""

from __future__ import annotations

import re
from collections.abc import AsyncIterator
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from dualis.contracts.crag import CragAction, CragDecision
from dualis.contracts.evidence import Citation, Evidence
from dualis.contracts.query import QueryAnalysis
from dualis.orchestrator.deps import OrchestratorDeps
from dualis.orchestrator.state import QueryState
from dualis.storage.postgres.models import QueryRun


def _route_after_analyze(state: QueryState) -> str:
    analysis: QueryAnalysis = state["analysis"]
    return "answer" if analysis.intent in {"out_of_scope", "meta"} else "retrieve"


SYSTEM_PROMPT = (
    "You are DUALIS RAG. Answer the user's question using ONLY the provided evidence. "
    "Cite every factual claim with the matching [evidence_id] marker. "
    "Never invent quotes or ids. If the evidence is insufficient, say so."
)

_MARKER_RE = re.compile(r"\[([0-9a-fA-F-]{8,})\]")


def _verify_markers(text: str, valid_ids: set[str]) -> bool:
    markers = set(_MARKER_RE.findall(text))
    return bool(markers) and markers.issubset(valid_ids)


async def build_answer(state: QueryState, deps: OrchestratorDeps) -> tuple[str, list[Citation]]:
    decision: CragDecision | None = state.get("decision")
    evidence = state.get("evidence", [])
    tokens = state.get("tokens_used", 0)
    budget = state.get("budget_tokens", deps.budget.max_tokens)

    if decision is None or tokens > budget:
        return "I don't have enough verified information to answer that.", []
    if decision.action is CragAction.abstain:
        return "I don't have enough verified information to answer that.", []
    if decision.action is CragAction.clarify:
        questions = "; ".join(decision.clarification_questions) or "the request"
        return f"Could you clarify {questions}?", []

    citations: list[Citation] = []
    for ev in evidence[:5]:
        cid = ev.evidence_id
        citations.append(
            Citation(
                citation_id=cid,
                evidence_id=cid,
                doc_id=ev.doc_id,
                doc_version=ev.doc_version,
                section_path=ev.section_path,
                quote=ev.text,
                page=ev.page_from,
                source_uri=ev.source_uri,
            )
        )
    evidence_ids = {ev.evidence_id for ev in evidence[:5]}

    if deps.chat is not None and evidence:
        context = "\n\n".join(f"[{ev.evidence_id}] {ev.text}" for ev in evidence[:5])
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Question: {state['query']}\n\nEvidence:\n{context}"},
        ]
        try:
            draft = await deps.chat.complete(messages)
        except Exception:
            draft = ""
        if draft and _verify_markers(draft, evidence_ids):
            answer = draft
            if decision.conflict_ids:
                answer += "\n\nConflict detected between sources: " + ", ".join(
                    decision.conflict_ids
                )
            return answer, citations

    parts = [f"{ev.text} [{ev.evidence_id}]" for ev in evidence[:5]]
    answer = "\n\n".join(parts) if parts else "No supporting evidence was found."
    if decision.conflict_ids:
        answer += "\n\nConflict detected between sources: " + ", ".join(decision.conflict_ids)
    return answer, citations


def build_graph(deps: OrchestratorDeps, checkpointer: Any | None = None) -> Any:
    async def analyze(state: QueryState) -> dict[str, Any]:
        analysis = deps.analyzer.analyze(state["query"], deps.locale)
        return {
            "analysis": analysis,
            "tenant_id": deps.tenant_id,
            "budget_tokens": deps.budget.max_tokens,
        }

    async def retrieve(state: QueryState) -> dict[str, Any]:
        result = await deps.retriever.retrieve(state["analysis"])
        tokens = state.get("tokens_used", 0) + result.context.token_count
        deps.budget.charge(result.context.token_count)
        trace = dict(state.get("trace", {}))
        trace["retrieval"] = result.trace.model_dump()
        return {
            "evidence": result.evidence,
            "context": result.context,
            "tokens_used": tokens,
            "trace": trace,
        }

    async def grade(state: QueryState) -> dict[str, Any]:
        facts = []
        if deps.facts_fn is not None:
            facts = await deps.facts_fn(state["analysis"])

        async def retrieve_fn(
            analysis: QueryAnalysis, sources: list[str], iteration: int
        ) -> list[Evidence]:
            refined = analysis.model_copy(update={"source_hint": sources})
            result = await deps.retriever.retrieve(refined)
            deps.budget.charge(result.context.token_count)
            return result.evidence

        result = await deps.crag.process(
            state["analysis"], state.get("evidence", []), facts=facts, retrieve_fn=retrieve_fn
        )
        trace = dict(state.get("trace", {}))
        trace["crag"] = result.trace.model_dump()
        return {
            "decision": result.decision,
            "conflicts": result.conflicts,
            "evidence": result.evidence,
            "tokens_used": state.get("tokens_used", 0),
            "trace": trace,
        }

    async def answer(state: QueryState) -> dict[str, Any]:
        text, citations = await build_answer(state, deps)
        return {"answer": text, "citations": citations, "route": "answer"}

    async def persist(state: QueryState) -> dict[str, Any]:
        if deps.repo is None:
            return {}
        try:
            deps.repo.session.add(
                QueryRun(
                    id=state.get("trace", {}).get("run_id", "") or deps.tenant_id,
                    tenant_id=deps.tenant_id,
                    request_json={"query": state["query"], "locale": state.get("locale", "en")},
                    route_json=state.get("trace", {}),
                    response_json={"answer": state.get("answer", "")},
                    status="ok",
                )
            )
            await deps.repo.session.commit()
        except Exception:
            await deps.repo.session.rollback()
        return {}

    builder = StateGraph(QueryState)
    builder.add_node("analyze", analyze)
    builder.add_node("retrieve", retrieve)
    builder.add_node("grade", grade)
    builder.add_node("answer", answer)
    builder.add_node("persist", persist)

    builder.add_edge(START, "analyze")
    builder.add_conditional_edges(
        "analyze", _route_after_analyze, {"retrieve": "retrieve", "answer": "answer"}
    )
    builder.add_edge("retrieve", "grade")
    builder.add_edge("grade", "answer")
    builder.add_edge("answer", "persist")
    builder.add_edge("persist", END)

    return builder.compile(checkpointer=checkpointer or MemorySaver())


async def stream_query(
    graph: Any, state: QueryState, thread_id: str
) -> AsyncIterator[dict[str, object]]:
    """Yield per-node updates for SSE streaming."""
    config = {"configurable": {"thread_id": thread_id}}
    async for event in graph.astream(state, config=config, stream_mode="updates"):
        for node, update in event.items():
            yield {"node": node, "update": update}
