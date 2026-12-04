"""Public verification receipt value."""

from pydantic import BaseModel, ConfigDict


class VerificationReceipt(BaseModel):
    """Hash-chain receipt for a completed verdict."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    verdict_id: str
    index: int
    hash: str
    previous_hash: str
    policy_version: str
    policy_hash: str
    timestamp: str
