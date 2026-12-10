"""Backward-compatible classification facade for the shared dispatcher."""
from dataclasses import dataclass
from .capabilities import classify as classify_operation

@dataclass(frozen=True)
class Capability:
    kind: str
    reason: str

def classify(question):
    from .routing import _scope_reason
    reason = _scope_reason(question) or classify_operation(question)
    return Capability("deterministic", reason) if reason else None
