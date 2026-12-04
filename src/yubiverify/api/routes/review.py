"""Tier-3 human review endpoints."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from yubiverify.api.deps import policy_version, services
from yubiverify.domain.errors import NotFoundError

router = APIRouter(prefix="/v1/review", tags=["review"])


class ClaimRequest(BaseModel):
    """Reviewer identity for an atomic queue claim."""

    model_config = ConfigDict(extra="forbid")
    reviewer: str = Field(min_length=1, max_length=128)


class ResolveRequest(BaseModel):
    """Ground truth label and optional explanation."""

    model_config = ConfigDict(extra="forbid")
    label: str = Field(pattern="^(PASS|VIOLATION)$")
    note: str | None = Field(default=None, max_length=2000)


@router.get("")
async def list_review(
    limit: int = 100, svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """List open and claimed human review items."""
    return {"items": await svc.review.list(max(1, min(limit, 500))), "policy_version": version}


@router.post("/{review_id}/claim")
async def claim_review(
    review_id: int,
    body: ClaimRequest,
    svc: Any = Depends(services),
    version: str = Depends(policy_version),
) -> dict[str, Any]:
    """Claim an open review item for one reviewer."""
    if not await svc.review.claim(review_id, body.reviewer):
        raise NotFoundError("review item is missing or already claimed")
    return {"review_id": review_id, "state": "CLAIMED", "policy_version": version}


@router.post("/{review_id}/resolve")
async def resolve_review(
    review_id: int,
    body: ResolveRequest,
    svc: Any = Depends(services),
    version: str = Depends(policy_version),
) -> dict[str, Any]:
    """Resolve a claimed review with a binary ground truth label."""
    if not await svc.review.resolve(review_id, body.label, body.note):
        raise NotFoundError("review item is missing or not claimed")
    return {
        "review_id": review_id,
        "state": "RESOLVED",
        "label": body.label,
        "policy_version": version,
    }
