"""Events: the unit of change. Append-only, typed, integer payloads only.

Port of core/src/event.rs. Every accepted action — human edit, golem proposal,
import commit — is an Event. The closed Kind set + typed Payload make malformed
operations unrepresentable at the wire level.
"""

from __future__ import annotations

import hashlib
import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Writer(str, Enum):
    """Who wrote the event. Same path for human/golem/import; only this tag differs."""

    Human = "human"
    Golem = "golem"
    Import = "import"


class Kind(str, Enum):
    """Closed set of event kinds. A malformed kind is unrepresentable here."""

    Set = "set"  # write fields to a path
    Add = "add"  # add a child node at an index
    Remove = "remove"  # remove a node (and its subtree)
    Move = "move"  # reparent / reorder a node
    Pulse = "pulse"  # a running creation fired (counter++, toggle, ...) — runtime state


class Payload(BaseModel):
    """What the event says, addressed to a node path.

    Fields are typed values (int | str | bool). The map is canonical-sorted on
    serialize so a payload has exactly one spelling (merge-determinism, §7).
    """

    node: str = ""  # target node id ('' = document root)
    fields: dict[str, Any] = Field(default_factory=dict)  # property path -> value
    index: int = -1  # child index for Add/Move (-1 = append)
    child: str = ""  # node kind to instantiate for Add (e.g. "text")
    from_parent: str = ""  # Move: previous parent
    to_parent: str = ""  # Move: new parent
    name: str = ""  # human-readable node name for Add


class Event(BaseModel):
    """One immutable entry in the ledger. seq is assigned by the Log on append."""

    writer: Writer = Writer.Human
    kind: Kind = Kind.Set
    payload: Payload = Field(default_factory=Payload)
    seq: int = 0  # dense sequence, reassigned on every merge
    ts: float = Field(default_factory=time.time)
    parent: str = ""  # sha of parent event ('' = root / genesis)
    sha: str = ""  # sha of this event (set by Log.append)

    def compute_sha(self) -> str:
        """Deterministic content hash — the event's identity."""
        # Canonical, content-only: seq/parent are structural, excluded from body hash.
        body = self.model_dump(include={"writer", "kind", "payload"}, mode="json")
        return hashlib.sha256(str(sorted(body.items())).encode()).hexdigest()[:16]


def event_sha(event: Event) -> str:
    return event.compute_sha()
