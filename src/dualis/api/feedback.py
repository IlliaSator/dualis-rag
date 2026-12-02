"""Feedback endpoint (§18.6)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from dualis.api.deps import current_user
from dualis.api.metrics import feedback_total

router = APIRouter(tags=["feedback"])

_feedback: list[dict[str, object]] = []


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    answer: str
    rating: int = Field(ge=1, le=5)
    comment: str = ""


@router.post("/feedback", status_code=202)
async def submit_feedback(
    body: FeedbackRequest, user: str = Depends(current_user)
) -> dict[str, object]:
    _feedback.append({**body.model_dump(), "user": user})
    feedback_total.inc()
    return {"status": "accepted", "count": len(_feedback)}


@router.get("/feedback")
async def feedback_count() -> dict[str, int]:
    return {"count": len(_feedback)}
