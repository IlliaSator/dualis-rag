"""Context pack assembly with a token budget (§12.6)."""

from __future__ import annotations

from dualis.contracts.evidence import ContextItem, ContextPack, Evidence

DEFAULT_BUDGET = 8000


def build_context_pack(evidence: list[Evidence], budget: int = DEFAULT_BUDGET) -> ContextPack:
    """Select top evidence up to the token budget; count dropped items."""
    items: list[ContextItem] = []
    used = 0
    dropped = 0
    for rank, ev in enumerate(evidence):
        tokens = ev.tokens or max(1, len(ev.text.split()))
        if used + tokens > budget and items:
            dropped += 1
            continue
        used += tokens
        items.append(ContextItem(evidence=ev, rank=rank, selected=True))
    return ContextPack(items=items, token_count=used, budget=budget, dropped=dropped)
