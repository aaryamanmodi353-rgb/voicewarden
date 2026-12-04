"""Call and streaming-event ingest endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Request, status
from pydantic import BaseModel, ConfigDict, Field

from yubiverify.api.deps import policy_version, services
from yubiverify.domain.events import CallEvent, CallRecord

router = APIRouter(prefix="/v1", tags=["ingest"])


class BatchRequest(BaseModel):
    """Strict batch of complete calls."""

    model_config = ConfigDict(extra="forbid")
    calls: list[CallRecord] = Field(min_length=1, max_length=500)


@router.post("/calls", status_code=status.HTTP_202_ACCEPTED)
async def submit_call(
    call: CallRecord,
    request: Request,
    svc: Any = Depends(services),
    version: str = Depends(policy_version),
) -> dict[str, Any]:
    """Accept one complete call for asynchronous auditing."""
    await svc.ingest.submit_call(call)
    await svc.metrics.increment("calls_accepted")
    return {"call_id": call.call_id, "accepted": True, "policy_version": version}


@router.post("/calls/batch", status_code=status.HTTP_202_ACCEPTED)
async def submit_batch(
    body: BatchRequest, svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Accept a bounded batch of complete calls."""
    accepted = 0
    for call in body.calls:
        await svc.ingest.submit_call(call)
        accepted += 1
    await svc.metrics.increment("calls_accepted", accepted)
    return {
        "accepted": accepted,
        "call_ids": [call.call_id for call in body.calls],
        "policy_version": version,
    }


@router.post("/calls/{call_id}/events", status_code=status.HTTP_202_ACCEPTED)
async def append_event(
    call_id: str,
    event: CallEvent,
    request: Request,
    svc: Any = Depends(services),
    version: str = Depends(policy_version),
) -> dict[str, Any]:
    """Append one event idempotently to a registered call."""
    if event.call_id != call_id:
        from yubiverify.domain.errors import DomainError

        error = DomainError("path call_id must match event call_id")
        error.code = "call_id_mismatch"
        raise error
    inserted = await svc.ingest.append_event(event)
    await svc.metrics.increment("events_accepted" if inserted else "events_replayed")
    return {"call_id": call_id, "seq": event.seq, "inserted": inserted, "policy_version": version}
