"""Append-only event log — the ledger. Source of truth, user-owned.

Port of core/src/log.rs + merge.rs. Events are SHA-chained; seq is dense and
reassigned on every append/merge. merge(a, b) is deterministic: any two divergent
logs resolve to the exact same ordered sequence (total order on (seq, kind, sha)),
so offline conflicts are unrepresentable at the state level.
"""

from __future__ import annotations

from .events import Event, Kind, event_sha
from .model import Document, NodeId


class Log:
    """Append-only ledger. The only way to mutate is to append a validated event."""

    def __init__(self, events: list[Event] | None = None):
        self.events: list[Event] = []
        for e in events or []:
            self.append(e)

    def _next_parent(self) -> str:
        return self.events[-1].sha if self.events else ""

    def _renumber(self) -> None:
        """Reassign dense seq + recompute parent/sha chain from scratch."""
        prev = ""
        for i, e in enumerate(self.events):
            e.seq = i
            e.parent = prev
            e.sha = e.compute_sha()
            prev = e.sha

    def append(self, event: Event) -> Event:
        """Assign seq/parent/sha and append. Returns the stored event."""
        event.seq = len(self.events)
        event.parent = self._next_parent()
        event.sha = event.compute_sha()
        self.events.append(event)
        return event

    def __len__(self) -> int:
        return len(self.events)

    def __getitem__(self, i: int) -> Event:
        return self.events[i]

    def since(self, seq: int) -> list[Event]:
        """Events after seq (for relay/sync)."""
        return [e for e in self.events if e.seq > seq]

    def head(self) -> str:
        return self.events[-1].sha if self.events else ""

    def at(self, seq: int) -> Event | None:
        for e in self.events:
            if e.seq == seq:
                return e
        return None


def merge(a: Log, b: Log) -> Log:
    """Deterministic merge of two divergent logs.

    Total order on (seq, kind, sha) guarantees convergence regardless of input
    order. Dense seq reassigned. Conflicts are unrepresentable — there is always
    exactly one canonical merged sequence.
    """
    seen: dict[str, Event] = {}
    for e in list(a.events) + list(b.events):
        key = e.sha
        if key not in seen:
            seen[key] = e.model_copy()
    merged = sorted(seen.values(), key=lambda e: (e.seq, e.kind.value, e.sha))
    out = Log()
    out.events = merged
    out._renumber()
    return out
