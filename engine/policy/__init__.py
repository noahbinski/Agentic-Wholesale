"""Deterministic gates.

A gate is a stop with a reason code, not a heavily weighted feature. Gates run
before any scoring, and they have no override path for any identity.
"""

# `events` stays a submodule reference, not a re-exported function name — the
# registry reads as events.events() and shadowing it here breaks the import.
from .events import Event, event, event_names
from .idempotency import (
    IdempotencyLedger, InMemoryLedger, Reservation, build_key, deliberate_repeat,
)
from .market_gate import MarketGateResult, check_market
from .source_gate import SourceGateResult, check_source_run
from .tool_allowlist import ToolDecision, check_tool

__all__ = [
    "Event", "event", "event_names",
    "IdempotencyLedger", "InMemoryLedger", "Reservation", "build_key", "deliberate_repeat",
    "MarketGateResult", "check_market",
    "SourceGateResult", "check_source_run",
    "ToolDecision", "check_tool",
]
