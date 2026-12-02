"""Query API: POST /query and SSE GET /query/stream (§15.7)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator, Awaitable, Callable

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict
from starlette.responses import StreamingResponse

from dualis.api.metrics import query_abstain_total, query_conflict_total, query_total
from dualis.contracts.answer import FinalAnswer
from dualis.contracts.common import Locale
from dualis.contracts.crag import CragAction, CragDecision, SufficiencyGrade
from dualis.orchestrator.deps import OrchestratorDeps
from dualis.orchestrator.graph import build_graph, stream_query
from dualis.orchestrator.state import QueryState

DepsProvider = Callable[[], Awaitable[OrchestratorDeps]]


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    locale: Locale = Locale.en


def create_query_router(deps_provider: DepsProvider) -> APIRouter:
    router = APIRouter(tags=["query"])

    @router.post("/query", response_model=FinalAnswer)
    async def query(request: QueryRequest) -> FinalAnswer:
        deps = await deps_provider()
        graph = build_graph(deps)
        state = await graph.ainvoke(
            {"query": request.query, "locale": request.locale.value},
            config={"configurable": {"thread_id": request.query[:32]}},
        )
        decision = state.get("decision")
        if decision is None:
            decision = CragDecision(
                action=CragAction.abstain,
                grade=SufficiencyGrade.out_of_scope,
                reason="no_decision",
            )
        query_total.inc()
        if decision.action is CragAction.abstain:
            query_abstain_total.inc()
        if decision.conflict_ids:
            query_conflict_total.inc()
        return FinalAnswer(
            answer=state.get("answer", ""),
            citations=state.get("citations", []),
            decision=decision,
            locale=request.locale.value,
            degraded=bool(state.get("trace", {}).get("crag", {}).get("degraded", False))
            if isinstance(state.get("trace"), dict)
            else False,
            trace=state.get("trace", {}),
        )

    @router.get("/query/stream")
    async def query_stream(
        query: str = Query(..., min_length=1),
        locale: Locale = Query(Locale.en),
    ) -> StreamingResponse:
        deps = await deps_provider()
        graph = build_graph(deps)
        state: QueryState = {"query": query, "locale": locale.value}

        async def event_gen() -> AsyncIterator[str]:
            async for event in stream_query(graph, state, query[:32]):
                yield f"data: {json.dumps(event, default=str)}\n\n"

        return StreamingResponse(event_gen(), media_type="text/event-stream")

    return router
