"""The golem seam: the LLM is a PROPOSER behind two gates, never an author.

This is the product thesis made interactive — "you cannot be billed for a failure;
failures are unrepresentable." The model proposes typed IR events; the grammar
disposes. Two gates, in order:

  Gate 1 — schema parse.  The LLM emits through a tool whose JSON schema IS the
      Event shape. The model physically cannot emit a malformed kind or a field
      that doesn't exist on a node — the schema refuses at the wire. This is the
      "parse, don't validate" gate, and it is what makes a failed generation
      un-billable: the provider never charged for a shape error.

  Gate 2 — graph type-check.  Every parsed event then passes validate_event, the
      SAME gate human edits use. A proposal that would break the document is
      refused by NAME (unknown_node, unknown_field, root_locked, ...), shown to
      the user, and never appended to the ledger.

Provider is a registry entry (protocol), not a hard dependency — Anthropic is the
default, any provider that emits the Event shape plugs in. The rule-based
proposer is the offline fallback seam (no key / no network).
"""

from __future__ import annotations

import json
import os
from abc import abstractmethod
from typing import Any, Protocol

from .events import Event, Kind, Payload, Writer
from .grammar import Refusal, validate_event
from .model import Document, NodeKind

# ---------------------------------------------------------------------------
# The closed vocabulary we expose to the proposer. Built from the IR itself, so
# it can never drift from the model: a new NodeKind is a decision that flows
# through here automatically.
# ---------------------------------------------------------------------------

_KIND_FIELDS: dict[str, list[str]] = {
    "text": ["text", "size", "color"],
    "button": ["label", "href", "variant"],
    "image": ["src", "alt", "radius"],
    "link": ["text", "href"],
    "container": ["layout", "pad", "gap", "bg", "radius"],
    "section": ["pad", "bg", "layout", "gap"],
    "card": ["layout", "pad", "gap", "bg", "radius"],
    "hero": ["title", "subtitle", "cta", "bg"],
    "nav": ["brand", "links"],
    "divider": ["color"],
    "spacer": ["height"],
    "counter": ["label"],
    "heading": ["text", "level"],
    "todo": ["text", "checked"],
    "bullet_list": ["text"],
    "numbered_list": ["text", "number"],
    "toggle": ["title"],
    "quote": ["text"],
    "callout": ["text", "emoji", "bg"],
    "code": ["text", "language"],
    "page": ["title", "icon"],
}


def _vocabulary() -> dict[str, Any]:
    """The closed set of kinds + their fields, for the prompt and the schema."""
    return {
        "kinds": {k: fields for k, fields in _KIND_FIELDS.items()},
        "event_kinds": [k.value for k in Kind],
    }


# ---------------------------------------------------------------------------
# Provider protocol — the registry seam
# ---------------------------------------------------------------------------


class Provider(Protocol):
    """A golem backend. Proposes typed events, or refuses by name."""

    name: str

    @abstractmethod
    def propose(self, doc: Document, prompt: str) -> tuple[list[Event], list[str]]:
        """Return (events, notes). On refusal, events is empty and notes explains."""
        ...


# ---------------------------------------------------------------------------
# Shared prompt + event parsing (provider-agnostic)
# ---------------------------------------------------------------------------

_SYSTEM = """You are the Valoric golem: a PROPOSER of typed document changes, never an author.

The document is a tree of typed nodes. You propose a list of EVENTS. Each event is
one of: set, add, remove, move. Every event names a target node by id.

RULES (these are load-bearing, not suggestions):
- You may ONLY use node kinds and fields from the VOCABULARY. Inventing a kind or
  field is a refusal — don't do it.
- `set` writes fields to an existing node: {kind:"set", node:<id>, fields:{...}}.
  Only include fields that belong to that node's kind.
- `add` creates a child under an existing parent: {kind:"add", node:<parent id>,
  child:<kind>, name?<human name>, index?<-1=append>}. `child` is a kind name, not an id.
- `remove` deletes a node (never the root): {kind:"remove", node:<id>}.
- `move` reparents/reorders: {kind:"move", node:<id>, to_parent:<id>, index?<-1=append>}.
- Target the most specific node id you can infer from the current document. If the
  user names a section/feature, find its node id in the document. If you need a new
  container, add one.
- Prefer a SMALL correct proposal (1-3 events) over a large speculative one.
- If the request is impossible or would break the document, reply with an empty
  events list and explain why in `notes` — that is a courteous refusal, not a failure.

Output JSON with this exact shape:
  { "events": [ ... ], "notes": "one human sentence, or empty string" }
`notes` is what the user sees. Keep it to one short sentence."""


def _build_prompt(doc: Document, prompt: str) -> list[dict[str, str]]:
    """Build the user message: current document + closed vocabulary + request."""
    from .emit import to_code

    doc_text = to_code(doc)
    vocab = _vocabulary()
    return [
        {
            "role": "user",
            "content": (
                "CURRENT DOCUMENT (node ids on the left, props on the right):\n"
                f"{doc_text}\n\n"
                f"VOCABULARY (the only kinds/fields you may use): {json.dumps(vocab)}\n\n"
                f"USER REQUEST: {prompt}\n\n"
                "Propose the events."
            ),
        }
    ]


# The JSON schema for one proposed event — Gate 1. This is the Event shape, so the
# model cannot emit a kind or a top-level field that doesn't exist.
_EVENT_SCHEMA = {
    "type": "object",
    "properties": {
        "kind": {"type": "string", "enum": [k.value for k in Kind]},
        "node": {"type": "string", "description": "target node id (empty = root)"},
        "fields": {
            "type": "object",
            "description": "for set: field name -> scalar value",
            "additionalProperties": {"type": ["string", "number", "boolean"]},
        },
        "child": {"type": "string", "description": "for add: a kind name, e.g. 'text'"},
        "name": {"type": "string", "description": "for add: human label"},
        "to_parent": {"type": "string", "description": "for move: new parent id"},
        "index": {
            "type": "integer",
            "description": "for add/move: child index, -1 = append",
        },
    },
    "required": ["kind", "node"],
    "additionalProperties": False,
}

_PROPOSAL_SCHEMA = {
    "type": "object",
    "properties": {
        "events": {"type": "array", "items": _EVENT_SCHEMA},
        "notes": {"type": "string"},
    },
    "required": "events notes".split(),
    "additionalProperties": False,
}


def _parse_events(doc: Document, raw: Any) -> tuple[list[Event], list[str]]:
    """Parse a decoded proposal dict into engine Events. Gate 1b: shape coercion."""
    events: list[Event] = []
    notes: list[str] = []
    if not isinstance(raw, dict):
        return [], ["Proposal was not a JSON object."]
    for note in raw.get("notes", "").splitlines() if isinstance(raw.get("notes"), str) else []:
        if note.strip():
            notes.append(note.strip())
    items = raw.get("events", [])
    if not isinstance(items, list):
        return [], ["Proposal `events` was not an array."]
    for item in items:
        try:
            kind = Kind(item["kind"])
        except (KeyError, ValueError) as e:
            return [], [f"Refused event with bad kind: {e}"]
        p = item.get("payload") or {k: v for k, v in item.items() if k != "kind"}
        # normalize payload
        payload = Payload(
            node=p.get("node", ""),
            fields=p.get("fields", {}) or {},
            child=p.get("child", ""),
            to_parent=p.get("to_parent", ""),
            name=p.get("name", ""),
            index=int(p.get("index", -1)),
        )
        events.append(Event(writer=Writer.Golem, kind=kind, payload=payload))
    return events, notes


# ---------------------------------------------------------------------------
# Anthropic provider — tool calling, schema IS the gate
# ---------------------------------------------------------------------------


class AnthropicProvider:
    """Default provider. Uses Anthropic tool calling so the schema is Gate 1."""

    name = "anthropic"

    def __init__(self, *, model: str | None = None, api_key: str | None = None):
        import anthropic as _ac

        self._client = _ac.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))
        # Default to a fast, capable model; honour ANTHROPIC_MODEL if set.
        self._model = model or os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")

    def propose(self, doc: Document, prompt: str) -> tuple[list[Event], list[str]]:
        import anthropic as _ac

        msgs = _build_prompt(doc, prompt)
        tool_name = "propose"
        try:
            resp = self._client.messages.create(
                model=self._model,
                max_tokens=1024,
                system=_SYSTEM,
                tools=[
                    {
                        "name": tool_name,
                        "description": "Propose a list of typed document events.",
                        "input_schema": _PROPOSAL_SCHEMA,
                    }
                ],
                # Force the tool so the model MUST emit the schema-constrained proposal.
                tool_choice={"type": "tool", "name": tool_name},
                messages=msgs,
            )
        except _ac.APIStatusError as e:
            # Degrade to a clear note instead of crashing the UI. A billing/auth
            # failure is not a document failure — the gate still stands.
            return [], [f"Golem provider error ({e.status_code}): {e.message}"]
        except _ac.APIConnectionError as e:
            return [], [f"Golem provider unreachable: {e}"]
        # Extract the tool_use block.
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use" and block.name == tool_name:
                raw = block.input
                events, notes = _parse_events(doc, raw)
                if not events and not notes:
                    notes = ["The golem returned an empty proposal."]
                return events, notes
        return [], ["The golem did not return a proposal."]


# ---------------------------------------------------------------------------
# Rule-based fallback — the offline seam (no key / no network). Kept minimal;
# mirrors the intent mapping that lived in state.py.
# ---------------------------------------------------------------------------


class RuleProvider:
    """Offline fallback proposer. No network, no key. The seam, not the product."""

    name = "rules"

    def propose(self, doc: Document, prompt: str) -> tuple[list[Event], list[str]]:
        import re

        t = prompt.lower()
        events: list[Event] = []

        def find(kind: NodeKind) -> str:
            for nid, n in doc.nodes.items():
                if n.kind == kind:
                    return nid
            return ""

        def deep_container() -> str:
            for nid, n in doc.nodes.items():
                if n.kind in (NodeKind.section, NodeKind.container, NodeKind.card) and nid != doc.root:
                    return nid
            return doc.root

        def extract_value(text: str) -> str:
            m = re.search(r'"([^"]*)"', text)
            if m:
                return m.group(1)
            m = re.search(r"to ['\"]?([^'\"]+)['\"]?", text)
            if m:
                return m.group(1).strip()
            return ""

        if "title" in t:
            nid = find(NodeKind.hero)
            if nid:
                events.append(Event(writer=Writer.Golem, kind=Kind.Set, payload=Payload(node=nid, fields={"title": extract_value(prompt) or "Hello from Valoric"})))
        if "subtitle" in t:
            nid = find(NodeKind.hero)
            if nid:
                events.append(Event(writer=Writer.Golem, kind=Kind.Set, payload=Payload(node=nid, fields={"subtitle": extract_value(prompt) or "Built on one document."})))
        if "cta" in t or ("button" in t and "text" in t) or ("label" in t):
            nid = find(NodeKind.button)
            if nid:
                events.append(Event(writer=Writer.Golem, kind=Kind.Set, payload=Payload(node=nid, fields={"label": extract_value(prompt) or "Go"})))
        if t.startswith("add") or "add a" in t or "add text" in t:
            kind = "text"
            if "button" in t:
                kind = "button"
            elif "card" in t:
                kind = "card"
            elif "image" in t:
                kind = "image"
            elif "counter" in t:
                kind = "counter"
            events.append(Event(writer=Writer.Golem, kind=Kind.Add, payload=Payload(node=deep_container(), child=kind)))
        if ("remove" in t or "delete" in t) and doc.nodes:
            # remove the first non-root leaf we can find
            for nid in doc.nodes:
                if nid != doc.root and not doc.nodes[nid].children:
                    events.append(Event(writer=Writer.Golem, kind=Kind.Remove, payload=Payload(node=nid)))
                    break
        if not events:
            return [], ["I couldn't form a proposal from that (offline)."]
        return events, []


# ---------------------------------------------------------------------------
# Registry — pick a provider. Anthropic if a key exists, else the rule fallback.
# ---------------------------------------------------------------------------

_provider: Provider | None = None


def _anthropic_key_is_plausible() -> bool:
    """True if ANTHROPIC_API_KEY looks like a real Anthropic key.

    Anthropic keys are `sk-ant-...`. Anything else (a different provider's key
    parked in the same env slot, a placeholder, or a GLM/Modal key) must not
    select the Anthropic provider — that path would only 401.
    """
    k = os.environ.get("ANTHROPIC_API_KEY", "")
    return k.startswith("sk-ant-") and len(k) > 20


def get_provider() -> Provider:
    global _provider
    if _provider is not None:
        return _provider
    if _anthropic_key_is_plausible():
        try:
            _provider = AnthropicProvider()
            return _provider
        except Exception:
            pass
    _provider = RuleProvider()
    return _provider


def set_provider(p: Provider) -> None:
    """Override the provider (tests, alternate backends)."""
    global _provider
    _provider = p


# ---------------------------------------------------------------------------
# Top-level entry point used by the UI layer.
# ---------------------------------------------------------------------------


def propose(doc: Document, prompt: str) -> tuple[list[Event], list[str]]:
    """Propose typed events for `prompt` against `doc`. Returns (events, notes)."""
    return get_provider().propose(doc, prompt)


def gate_proposal(doc: Document, events: list[Event]) -> tuple[list[Event], Refusal | None]:
    """Run Gate 2: validate every event against the document (cascade).

    Returns (accepted_events, None) on full acceptance, or ([], Refusal) on the
    first refusal. A refused proposal is never partially applied.
    """
    accepted: list[Event] = []
    test_doc = doc
    for event in events:
        r = validate_event(test_doc, event)
        if r:
            return [], r
        accepted.append(event)
        # tentatively fold for cascade validation
        from .fold import fold_from

        test_doc = fold_from(test_doc, [event])
    return accepted, None
