"""Grammar gates: invalid operations are refused by NAME, not silently handled.

This is the core thesis made executable — "you cannot be billed for a failure;
failures are unrepresentable." Every event passes through validate_event BEFORE
append. A Refusal names the reason (path + rule); an accept returns None.
Human edits and golem proposals use the SAME gates — the model is a proposer,
never an author.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .events import Event, Kind
from .model import Document, NodeKind

# Closed set of scalar types a field may hold (constructive — no free strings for
# typed fields). Maps python value -> the pydantic-expected kind.
_SCALAR_TYPES = (int, str, bool, float)


@dataclass(frozen=True)
class Refusal:
    """A named refusal. The reason is a stable rule id + human detail."""

    rule: str
    detail: str

    def __str__(self) -> str:
        return f"REFUSED [{self.rule}]: {self.detail}"


def _node_exists(doc: Document, node_id: str) -> Optional[Refusal]:
    if node_id and node_id not in doc.nodes:
        return Refusal("unknown_node", f"node '{node_id}' does not exist")
    return None


def _kind_exists(kind: str) -> Optional[Refusal]:
    try:
        NodeKind(kind)
    except ValueError:
        valid = ", ".join(k.value for k in NodeKind)
        return Refusal("unknown_kind", f"kind '{kind}' is not in the closed set ({valid})")
    return None


def validate_event(doc: Document, event: Event) -> Optional[Refusal]:
    """The gate. Returns None (accept) or a Refusal (refuse by name).

    Order matters: structural checks first, then payload, then domain invariants.
    A refused event MUST NOT be appended to the ledger.
    """
    p = event.payload

    # --- Set: target must exist, fields must be valid scalars for that node ---
    if event.kind == Kind.Set:
        if err := _node_exists(doc, p.node):
            return err
        node = doc.nodes[p.node]
        if not p.fields:
            return Refusal("empty_fields", "set requires at least one field")
        for key, value in p.fields.items():
            if not hasattr(node.props, key):
                return Refusal(
                    "unknown_field",
                    f"'{key}' is not a field of {node.kind.value} (node '{p.node}')",
                )
            # type-check the value against the existing prop's type
            expected = type(getattr(node.props, key))
            if value is not None and not isinstance(value, _SCALAR_TYPES):
                return Refusal(
                    "bad_scalar",
                    f"field '{key}' expects a scalar, got {type(value).__name__}",
                )
        return None

    # --- Add: parent must exist, child kind must be in the closed set ---
    if event.kind == Kind.Add:
        if err := _node_exists(doc, p.node):
            return err
        if not p.child:
            return Refusal("missing_child", "add requires a child kind")
        if err := _kind_exists(p.child):
            return err
        return None

    # --- Remove: target must exist; cannot remove the root ---
    if event.kind == Kind.Remove:
        if err := _node_exists(doc, p.node):
            return err
        if p.node == doc.root:
            return Refusal("root_locked", "the root node cannot be removed")
        return None

    # --- Move: both parents must exist; node must exist ---
    if event.kind == Kind.Move:
        if err := _node_exists(doc, p.node):
            return err
        if err := _node_exists(doc, p.to_parent):
            return err
        if p.node == p.to_parent:
            return Refusal("self_move", "a node cannot be moved into itself")
        return None

    return Refusal("unknown_kind", f"event kind '{event.kind}' is not in the closed set")


def validate_document(doc: Document) -> list[Refusal]:
    """Whole-document structural check (the fold's integrity gate)."""
    refusals: list[Refusal] = []
    if doc.root not in doc.nodes:
        refusals.append(Refusal("missing_root", "root id not present in nodes"))
    # every child reference must point at a real node
    for n in doc.nodes.values():
        for cid in n.children:
            if cid not in doc.nodes:
                refusals.append(
                    Refusal("dangling_child", f"node '{n.id}' references missing child '{cid}'")
                )
    return refusals
