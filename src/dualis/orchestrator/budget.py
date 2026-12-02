"""Token / iteration budgets for the query path (§15.6)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Budget:
    max_tokens: int = 8000
    max_iterations: int = 2
    tokens_used: int = 0
    iterations: int = 0

    def charge(self, tokens: int) -> bool:
        """Charge tokens; return False if the budget is now exhausted."""
        self.tokens_used += max(0, tokens)
        return not self.exhausted()

    def exhausted(self) -> bool:
        return self.tokens_used >= self.max_tokens or self.iterations >= self.max_iterations

    def remaining(self) -> int:
        return max(0, self.max_tokens - self.tokens_used)
