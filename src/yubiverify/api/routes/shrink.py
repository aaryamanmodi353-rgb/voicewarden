"""Minimal counterexample endpoint."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from yubiverify.api.deps import policy_version, services
from yubiverify.domain.errors import NotFoundError
from yubiverify.policy.loader import load_lexicons
from yubiverify.shrinker.ddmin import minimize
from yubiverify.shrinker.report import build_report

router = APIRouter(prefix="/v1", tags=["shrinker"])


class ShrinkRequest(BaseModel):
    """Requested invariant to preserve during minimization."""

    model_config = ConfigDict(extra="forbid")
    rule_id: str = Field(pattern=r"^INV-\d{3}$")


@router.post("/calls/{call_id}/shrink")
async def shrink_call(
    call_id: str,
    body: ShrinkRequest,
    svc: Any = Depends(services),
    version: str = Depends(policy_version),
) -> dict[str, Any]:
    """Return a 1-minimal trace preserving the selected rule violation."""
    call = await svc.repository.load_call(call_id)
    policy = await svc.repository.call_policy(call_id)
    if call is None or policy is None:
        raise NotFoundError(f"call not found: {call_id}")
    lexicons = load_lexicons(policy, svc.policy_dir)

    def still_fails(events: list[Any]) -> bool:
        candidate = call.model_copy(update={"events": events})
        violations, _ = __import__(
            "yubiverify.policy.registry", fromlist=["evaluate_rules"]
        ).evaluate_rules(candidate, policy, lexicons, {})
        return any(item.rule_id == body.rule_id for item in violations)

    original = call.canonical_events()
    minimized = minimize(original, still_fails)
    if not still_fails(minimized):
        raise NotFoundError(f"rule {body.rule_id} is not present in call {call_id}")
    return {"result": build_report(original, minimized, body.rule_id), "policy_version": version}
