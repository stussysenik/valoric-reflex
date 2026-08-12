"""Valoric engine: constructive IR, append-only log, pure fold, grammar gates.

Faithful port of the canonical Valoric core (see valoric/DOCS/CONSTRUCTIVE_MODELING.md):
- Apps are data: a strict typed IR. Invalid states are unrepresentable by construction.
- Every edit is a typed Event in an append-only ledger.
- fold(log) -> Document is a pure function; projections (canvas/code/preview) derive from it.
- Grammar gates refuse invalid ops by NAME (never silently), so failures are not billable.
"""

from .events import Event, Kind, Payload, Writer
from .grammar import Refusal, validate_event
from .log import Log
from .model import (
    ButtonProps,
    CardProps,
    ContainerProps,
    DividerProps,
    Document,
    HeroProps,
    ImageProps,
    LayoutBox,
    LinkProps,
    NavProps,
    Node,
    NodeId,
    NodeKind,
    NodeProps,
    Palette,
    SectionProps,
    SpacerProps,
    StyleProps,
    TextProps,
    TypeScale,
)

__all__ = [
    "Event",
    "Kind",
    "Payload",
    "Writer",
    "Refusal",
    "validate_event",
    "Log",
    "ButtonProps",
    "CardProps",
    "ContainerProps",
    "DividerProps",
    "Document",
    "HeroProps",
    "ImageProps",
    "LayoutBox",
    "LinkProps",
    "NavProps",
    "Node",
    "NodeId",
    "NodeKind",
    "NodeProps",
    "Palette",
    "SectionProps",
    "SpacerProps",
    "StyleProps",
    "TextProps",
    "TypeScale",
]
