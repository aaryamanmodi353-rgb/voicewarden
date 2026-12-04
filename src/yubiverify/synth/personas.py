"""Supported callee interaction personas."""

from enum import StrEnum


class Persona(StrEnum):
    """Synthetic callee styles used by the fleet simulator."""

    HOSTILE = "hostile"
    CONFUSED = "confused"
    SILENT = "silent"
    INTERRUPTING = "interrupting"
    DISTRESSED = "distressed"
