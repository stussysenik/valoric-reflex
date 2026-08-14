"""The starter store: the items + dictionary rules that seed PocketBase.

The screenshot library (FleetView / FleetLog / FleetCore, each rendered for
several targets) is the canonical starting surface. ``seed(pb)`` writes these
plus the built-in dictionary rules into PocketBase idempotently, so a fresh
database becomes a working store in one call.

Run standalone to seed::

    python -m valoric_reflex.store.seed
"""

from __future__ import annotations

from . import pb as _pb
from .model import CssLib, ItemKind, Target
from .rules import builtin_rules


# ---------------------------------------------------------------------------
# Starter items — the screenshot library. Each is a *spec*; code is generated.
# ---------------------------------------------------------------------------

STARTER_ITEMS: list[dict] = [
    {
        "key": "fleet_view",
        "name": "Fleet View",
        "kind": ItemKind.component,
        "target": Target.tsx,
        "css": CssLib.tailwind,
        "intent": "A live fleet map with filters and a status legend.",
        "props": {"layers": ["ships", "routes"], "realtime": True},
        "version": 0,
    },
    {
        "key": "fleet_log",
        "name": "Fleet Log",
        "kind": ItemKind.component,
        "target": Target.vue,
        "css": CssLib.pico,
        "intent": "A chronological event log with severity badges.",
        "props": {"severity": ["info", "warn", "error"]},
        "version": 0,
    },
    {
        "key": "fleet_core",
        "name": "Fleet Core",
        "kind": ItemKind.store,
        "target": Target.svelte,
        "css": CssLib.none,
        "intent": "The shared fleet state container (ships, selection, clock).",
        "props": {"entities": ["ship", "route"]},
        "version": 0,
    },
    {
        "key": "fleet_view_swift",
        "name": "Fleet View",
        "kind": ItemKind.component,
        "target": Target.swift,
        "css": CssLib.none,
        "intent": "A live fleet map (SwiftUI) with filters and a status legend.",
        "props": {"layers": ["ships", "routes"], "realtime": True},
        "version": 0,
    },
    {
        "key": "fleet_core_reflex",
        "name": "Fleet Core",
        "kind": ItemKind.store,
        "target": Target.reflex,
        "css": CssLib.none,
        "intent": "The shared fleet state container as a Reflex State class.",
        "props": {"entities": ["ship", "route"]},
        "version": 0,
    },
]


def _rule_to_dict(rule) -> dict:
    return {
        "key": rule.id,
        "name": rule.name,
        "description": rule.description,
        "order": rule.order,
        "enabled": True,
        "group": rule.group,
    }


def seed_dictionary(pb: _pb.PocketBase) -> int:
    return _pb.seed_dictionary(pb, (_rule_to_dict(r) for r in builtin_rules()))


def seed_items(pb: _pb.PocketBase) -> int:
    n = 0
    for item in STARTER_ITEMS:
        _pb.save_item(pb, item)
        n += 1
    return n


def seed(pb: _pb.PocketBase) -> dict:
    """Idempotently seed dictionary + starter items. Returns counts."""
    return {
        "dictionary": seed_dictionary(pb),
        "items": seed_items(pb),
    }


if __name__ == "__main__":
    import sys

    pb = _pb.PocketBase()
    if not pb.token:
        if "--auth" in sys.argv:
            pb.auth_superuser("valoric@local.dev", "valoric12345")
            print("authenticated.")
        else:
            print("no token; run with --auth or set PB_TOKEN")
            sys.exit(1)
    res = seed(pb)
    print("seeded:", res)
    pb.close()
