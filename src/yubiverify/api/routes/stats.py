"""Overview, rule, and agent statistics endpoints."""

from typing import Any

from fastapi import APIRouter, Depends

from yubiverify.api.deps import policy_version, services

router = APIRouter(prefix="/v1/stats", tags=["stats"])


@router.get("/overview")
async def overview(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return total verdict status and mean evaluation latency."""
    return {
        **await svc.repository.overview(),
        "queue_depth": svc.queue.depth(),
        "policy_version": version,
    }


@router.get("/rules")
async def rule_stats(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return persisted violation counts by rule and severity."""
    return {
        "counts": await svc.repository.violation_rule_counts(),
        "policy_version": version,
    }


@router.get("/agents")
async def agent_stats(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return violation counts grouped by agent identifier."""
    rows = await svc.repository.violation_agent_counts()
    return {"agents": rows, "policy_version": version}
