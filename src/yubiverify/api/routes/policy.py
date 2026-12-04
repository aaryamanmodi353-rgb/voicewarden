"""Active policy inspection and atomic reload routes."""

from typing import Any

from fastapi import APIRouter, Depends

from yubiverify.api.deps import policy_version, services

router = APIRouter(prefix="/v1/policy", tags=["policy"])


@router.get("")
async def get_policy(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return the active policy version and content hash."""
    policy = svc.policies.snapshot()
    return {"version": version, "policy_hash": policy["policy_hash"], "policy_version": version}


@router.get("/rules")
async def get_rules(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return active declarative rule identifiers and parameters."""
    return {"rules": svc.policies.snapshot()["rules"], "policy_version": version}


@router.post("/reload")
async def reload_policy(svc: Any = Depends(services)) -> dict[str, Any]:
    """Validate and atomically activate the policy file snapshot."""
    policy = await svc.policies.reload()
    await svc.repository.save_policy(policy)
    return {
        "reloaded": True,
        "policy_hash": policy["policy_hash"],
        "policy_version": policy["version"],
    }
