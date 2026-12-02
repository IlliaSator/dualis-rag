"""Deep-investigation runner with validation, limits and fallback (§16).

The default ``CrewAIRunner`` lazily imports CrewAI (stack extra). Any error,
invalid report, tool-limit breach or budget overrun falls back to the balanced
path (``crew_fallback=True``) instead of fabricating an answer.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Protocol

from dualis.contracts.query import QueryAnalysis
from dualis.crew.contracts import CrewConfig, CrewReport, DeepResult
from dualis.crew.tools import ReadonlyTools, ToolLimitExceededError
from dualis.crew.validation import validate_report
from dualis.retrieval.retriever import RetrievalPipeline
from dualis.storage.neo4j import Neo4jAdapter


class CrewRunner(Protocol):
    async def run(self, analysis: QueryAnalysis, tools: ReadonlyTools) -> CrewReport: ...


class DeepInvestigator:
    def __init__(
        self,
        runner: CrewRunner,
        retriever: RetrievalPipeline,
        neo4j: Neo4jAdapter,
        tenant_id: str,
        config: CrewConfig | None = None,
    ) -> None:
        self.runner = runner
        self.retriever = retriever
        self.neo4j = neo4j
        self.tenant_id = tenant_id
        self.config = config or CrewConfig()

    async def run(self, analysis: QueryAnalysis) -> DeepResult:
        tools = ReadonlyTools(self.retriever, self.neo4j, self.tenant_id, self.config)
        try:
            report = await asyncio.wait_for(
                self.runner.run(analysis, tools), timeout=self.config.timeout_seconds
            )
        except ToolLimitExceededError as exc:
            return DeepResult(crew_fallback=True, reason=f"tool_limit:{exc}")
        except Exception as exc:
            return DeepResult(crew_fallback=True, reason=f"crew_error:{exc}")

        errors = validate_report(report, tools.used_evidence_ids)
        if errors:
            return DeepResult(crew_fallback=True, reason="invalid_report:" + ";".join(errors))
        if report.cost_usd > self.config.max_cost_usd:
            return DeepResult(crew_fallback=True, reason="over_budget")
        return DeepResult(report=report, cost_usd=report.cost_usd, evidence_ids=report.evidence_ids)


class CrewAIRunner:
    """Default runner backed by CrewAI (imported lazily; requires the stack extra)."""

    def __init__(
        self, config: CrewConfig, agents: list[dict[str, Any]], tasks: list[dict[str, Any]]
    ) -> None:
        self.config = config
        self.agents = agents
        self.tasks = tasks

    async def run(self, analysis: QueryAnalysis, tools: ReadonlyTools) -> CrewReport:
        from crewai import Agent, Crew, Process, Task

        def search_tool(query: str) -> str:
            return json.dumps(asyncio.run(tools.search(query)))

        def fact_tool(canonical_id: str) -> str:
            return json.dumps(asyncio.run(tools.get_fact(canonical_id)))

        def path_tool(equipment_id: str) -> str:
            return json.dumps(asyncio.run(tools.get_path(equipment_id)))

        crew_agents = [
            Agent(
                role=a["role"],
                goal=a["goal"],
                backstory=a["backstory"],
                tools=[search_tool, fact_tool, path_tool],
            )
            for a in self.agents
        ]
        crew_tasks = [
            Task(
                description=t["description"],
                expected_output=t["expected_output"],
                agent=crew_agents[0],
            )
            for t in self.tasks
        ]
        crew = Crew(agents=crew_agents, tasks=crew_tasks, process=Process.sequential)
        output = await asyncio.to_thread(crew.kickoff)
        data = getattr(output, "json_dict", None)
        if data is None:
            data = json.loads(getattr(output, "raw", "{}") or "{}")
        return CrewReport.model_validate(data)
