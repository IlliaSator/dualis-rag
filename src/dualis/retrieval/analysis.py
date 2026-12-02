"""Rule-based query analysis and source routing (§12.2).

Rules are free and deterministic; an LLM is only used in Phase 2+ when rules are
not confident. This phase ships the rule layer with a safe fallback.
"""

from __future__ import annotations

import re

from dualis.contracts.common import Locale
from dualis.contracts.query import (
    Complexity,
    EntityMention,
    QueryAnalysis,
    QueryConstraints,
    SubQuestion,
)

EQUIPMENT_RE = re.compile(r"\b([NKV]-\d{2,4})\b", re.IGNORECASE)
FAILURE_RE = re.compile(r"\b(F-\d{3,4})\b", re.IGNORECASE)
PROCEDURE_RE = re.compile(r"\b(OPS-[PR]-\d{3,4})\b", re.IGNORECASE)

OUT_OF_SCOPE = ("poem", "poetry", "joke", "stih", "стих", "шутк")
META = ("what can you do", "who are you", "что ты умеешь", "кто ты")
CONFLICT = ("conflict", "discrepan", "contradict", "расхожден", "противоречи", "несоответств")
COMPARE = ("compare", "comparison", "difference", "differ", "сравн", "отлич", "различ")
CROSS = (
    "permit",
    "who approves",
    "authorized",
    "repair",
    "допуск",
    "кто допускает",
    "ремонт",
    "требован",
)
TROUBLE = ("fault", "vibrat", "failure", "error", "отказ", "вибрац", "неисправ", "why", "почему")
PROCEDURE = ("procedure", "how to", "replace", "step", "процедур", "как заменить", "порядок", "шаг")
PARAMETER = (
    "max",
    "maximum",
    "temperature",
    "torque",
    "pressure",
    "flow",
    "interval",
    "параметр",
    "максимальн",
    "крутящ",
    "температур",
    "давлен",
    "периодичн",
    "интервал",
)

SOURCE_KEYWORDS = {
    "equipment": (
        "pump",
        "compressor",
        "equipment",
        "temperature",
        "torque",
        "pressure",
        "насос",
        "компрессор",
        "оборудован",
        "температур",
        "крутящ",
        "давлен",
    ),
    "operations": (
        "procedure",
        "permit",
        "role",
        "loto",
        "inspection",
        "procedura",
        "процедур",
        "допуск",
        "роль",
        "осмотр",
        "тб",
        "безопасн",
    ),
}


def _detect_language(text: str) -> str:
    return "ru" if re.search(r"[\u0430-\u044f\u0451]", text, re.IGNORECASE) else "en"


def _contains(text: str, words: tuple[str, ...]) -> bool:
    return any(word in text for word in words)


class QueryAnalyzer:
    """Deterministic rule-based analyzer with a safe fallback."""

    def analyze(self, query: str, locale: Locale = Locale.en) -> QueryAnalysis:
        normalized = " ".join(query.split())
        lowered = normalized.lower()
        language = _detect_language(normalized)
        response_language = locale.value

        entities: list[EntityMention] = []
        for match in EQUIPMENT_RE.findall(normalized):
            entities.append(
                EntityMention(
                    text=match, canonical_id=match.lower(), type="equipment", confidence=0.9
                )
            )
        for match in FAILURE_RE.findall(normalized):
            entities.append(
                EntityMention(
                    text=match, canonical_id=match.lower(), type="failure_code", confidence=0.9
                )
            )
        for match in PROCEDURE_RE.findall(normalized):
            entities.append(
                EntityMention(
                    text=match, canonical_id=match.lower(), type="procedure", confidence=0.9
                )
            )

        if _contains(lowered, OUT_OF_SCOPE):
            intent, confidence = "out_of_scope", 0.9
        elif _contains(lowered, META):
            intent, confidence = "meta", 0.9
        elif _contains(lowered, CONFLICT):
            intent, confidence = "conflict_check", 0.85
        elif _contains(lowered, COMPARE):
            intent, confidence = "comparison", 0.8
        elif _contains(lowered, CROSS):
            intent, confidence = "cross_handbook", 0.8
        elif _contains(lowered, TROUBLE):
            intent, confidence = "troubleshooting", 0.75
        elif _contains(lowered, PROCEDURE):
            intent, confidence = "procedure", 0.75
        elif _contains(lowered, PARAMETER):
            intent, confidence = "parameter_lookup", 0.7
        else:
            intent, confidence = "fact_lookup", 0.5

        sources = self._route(intent, lowered, entities)
        complexity = self._complexity(intent, entities, sources)
        needs_graph = (
            intent in {"cross_handbook", "troubleshooting", "comparison"} or len(sources) == 2
        )
        needs_conflict = intent in {"conflict_check", "comparison"} or "interval" in lowered

        subquestions = [SubQuestion(id="q1", text=normalized, source_hint=sources)]
        constraints = QueryConstraints(
            equipment_ids=[
                e.canonical_id for e in entities if e.type == "equipment" and e.canonical_id
            ]
        )

        return QueryAnalysis(
            original_query=query,
            normalized_query=normalized,
            language=language,  # type: ignore[arg-type]
            response_language=response_language,  # type: ignore[arg-type]
            intent=intent,  # type: ignore[arg-type]
            complexity=complexity,
            source_hint=sources,
            entities=entities,
            constraints=constraints,
            subquestions=subquestions,
            needs_graph=needs_graph,
            needs_conflict_check=needs_conflict,
            reason_short=f"rules:{intent}",
            confidence=confidence,
        )

    def _route(self, intent: str, lowered: str, entities: list[EntityMention]) -> list[str]:
        if intent in {"meta", "out_of_scope"}:
            return []
        has_equipment = any(e.type in {"equipment", "failure_code"} for e in entities)
        has_operations = _contains(lowered, SOURCE_KEYWORDS["operations"])
        if intent in {"cross_handbook", "troubleshooting", "comparison", "conflict_check"}:
            return ["equipment", "operations"]
        if intent == "procedure":
            return ["operations", "equipment"] if has_equipment else ["operations"]
        if intent == "parameter_lookup":
            return ["equipment"]
        if has_equipment and not has_operations:
            return ["equipment", "operations"]
        if has_operations and not has_equipment:
            return ["operations", "equipment"]
        return ["equipment", "operations"]

    def _complexity(
        self, intent: str, entities: list[EntityMention], sources: list[str]
    ) -> Complexity:
        if intent in {"cross_handbook", "conflict_check"} or len(entities) >= 3:
            return "complex"
        if (
            len(sources) == 2
            or len(entities) >= 2
            or intent in {"procedure", "comparison", "troubleshooting"}
        ):
            return "moderate"
        return "simple"
