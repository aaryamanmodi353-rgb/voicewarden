"""Ledger verification and receipt endpoints."""

from typing import Any

from fastapi import APIRouter, Depends

from yubiverify.api.deps import policy_version, services
from yubiverify.domain.errors import NotFoundError
from yubiverify.ledger.verify import verify_entries

router = APIRouter(prefix="/v1", tags=["ledger"])


@router.get("/ledger/verify")
async def verify_ledger(
    svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Verify every stored chain entry and report its first broken index."""
    return {**verify_entries(await svc.repository.ledger_entries()), "policy_version": version}


@router.get("/receipts/{verdict_id}")
async def get_receipt(
    verdict_id: str, svc: Any = Depends(services), version: str = Depends(policy_version)
) -> dict[str, Any]:
    """Return the immutable chain receipt for a verdict."""
    receipt = await svc.repository.receipt(verdict_id)
    if receipt is None:
        raise NotFoundError(f"receipt not found for verdict {verdict_id}")
    return {"receipt": receipt, "policy_version": version}
