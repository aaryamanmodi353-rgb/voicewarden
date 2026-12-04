"""Liveness, readiness, and Prometheus endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, Response

from yubiverify.api.deps import policy_version, services
from yubiverify.metrics.prometheus import render_metrics

router = APIRouter(tags=["health"])


@router.get("/healthz")
async def health(version: str = Depends(policy_version)) -> dict[str, Any]:
    """Return process liveness."""
    return {"status": "ok", "policy_version": version}


@router.get("/readyz")
async def ready(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return readiness after database and policy initialization."""
    await svc.repository.check_ready()
    return {"status": "ready", "policy_version": version}


@router.get("/metrics")
async def metrics(svc: Any = Depends(services), version: str = Depends(policy_version)) -> Response:
    """Expose Prometheus text metrics including active policy version."""
    body = await render_metrics(svc.metrics, svc.queue.depth())
    label = version.replace('"', "")
    body += f'yubiverify_policy_version{{version="{label}"}} 1\n'
    return Response(content=body, media_type="text/plain; version=0.0.4")
