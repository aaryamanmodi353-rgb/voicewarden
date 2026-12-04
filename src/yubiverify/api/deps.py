"""FastAPI dependency access to app-scoped services."""

from typing import Any

from fastapi import Request


def services(request: Request) -> Any:
    """Return services created by the app factory."""
    return request.app.state.services


def policy_version(request: Request) -> str:
    """Return the currently active policy version."""
    return request.app.state.services.policies.snapshot()["version"]
