"""Verdict and violation query endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime

from yubiverify.api.deps import policy_version, services
from yubiverify.domain.errors import NotFoundError

router = APIRouter(prefix="/v1", tags=["verdicts"])


@router.get("/calls/{call_id}/verdict")
async def get_verdict(
    call_id: str, svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return the canonical verdict for a completed call."""
    verdict = await svc.repository.get_verdict(call_id)
    if verdict is None:
        raise NotFoundError(f"verdict is not available for call {call_id}")
    return {"verdict": verdict.model_dump(mode="json"), "policy_version": version}


@router.get("/violations")
async def list_violations(
    rule: str | None = None,
    severity: str | None = None,
    agent: str | None = None,
    campaign: str | None = None,
    since: AwareDatetime | None = None,
    until: AwareDatetime | None = None,
    cursor: int | None = Query(default=None, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    svc: Any = Depends(services),
    version: str = Depends(policy_version),
) -> dict[str, Any]:
    """Filter violations and return cursor-paged rows."""
    filters = {
        "rule": rule,
        "severity": severity,
        "agent": agent,
        "campaign": campaign,
        "since": since,
        "until": until,
        "cursor": cursor,
    }
    rows = await svc.repository.list_violations(filters, limit)
    next_cursor = rows[-1]["id"] if len(rows) == limit else None
    return {"items": rows, "next_cursor": next_cursor, "policy_version": version}
