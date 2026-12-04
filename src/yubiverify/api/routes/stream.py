"""Server-sent event stream for newly persisted violations."""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from yubiverify.api.deps import policy_version, services

router = APIRouter(prefix="/v1", tags=["stream"])


@router.get("/stream/violations")
async def violation_stream(
    request_id: int = Query(default=0, ge=0),
    svc: Any = Depends(services),
    version: str = Depends(policy_version),
) -> StreamingResponse:
    """Stream violation records newer than the supplied row cursor."""

    async def events() -> AsyncIterator[str]:
        nonlocal request_id
        while True:
            rows = await svc.repository.list_violations({"cursor": request_id}, 100)
            for row in rows:
                request_id = row["id"]
                payload = {**row, "policy_version": version}
                yield f"id: {request_id}\nevent: violation\ndata: {json.dumps(payload, separators=(',', ':'))}\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
