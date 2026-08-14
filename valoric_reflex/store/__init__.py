"""The generative store: a neutral, universal generator.

A library of *items* (components, stores, ...) each targeting a framework +
CSS lib. Generation is rule composition: a growable **dictionary** of named,
target-aware rules is selected by (kind, target, css), ordered, and composed
into real source. Adding a rule to the dictionary makes it available to every
matching item — the dictionary is the thing you expand.

Sub-modules:
    model      — plain data shapes (Item, Generation, Log, enums).
    rules      — the rule model + the built-in dictionary + selection/compose.
    generate   — pure ``generate(item, dictionary, prompt, prev) -> Generation``.
    diff       — line-level diff + stats between two code snapshots.
    pb         — thin PocketBase REST client (items/generations/logs/dictionary).
    seed       — the starter store (FleetView / FleetLog / FleetCore + ...).
"""

from . import diff, generate, model, pb, rules, seed
from .generate import generate
from .model import (
    CssLib,
    Dictionary,
    Generation,
    Item,
    ItemId,
    ItemKind,
    Log,
    Target,
)

__all__ = [
    "diff",
    "generate",
    "model",
    "rules",
    "CssLib",
    "Dictionary",
    "Generation",
    "Item",
    "ItemId",
    "ItemKind",
    "Log",
    "Target",
]
