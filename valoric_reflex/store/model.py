"""Plain data shapes for the generative store.

Everything here is a Pydantic model or a closed enum — no behavior, no
framework coupling. The store is *neutral*: a target is just a string enum, a
CSS lib is just a string enum, and a rule declares which (kind, target, css) it
applies to. Adding a new target is a one-line enum entry + rule templates; the
generator, diff, and UI are unchanged.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Closed enums. A new target/css is a decision (an entry here), not a habit.
# ---------------------------------------------------------------------------


class Target(str, Enum):
    """Generation targets. Each is a real framework the store emits source for."""

    tsx = "tsx"  # React + TypeScript (the .js/.tsx target)
    react = "react"  # React (JSX)
    vue = "vue"  # Vue SFC
    svelte = "svelte"  # Svelte component
    swift = "swift"  # SwiftUI
    reflex = "reflex"  # Reflex (Python) — the host framework
    vanilla = "vanilla"  # Plain TS/DOM, no framework


class CssLib(str, Enum):
    """CSS libraries a rule can key its styling output off of."""

    tailwind = "tailwind"
    css_modules = "css-modules"
    styled_components = "styled-components"
    pico = "pico"
    unocss = "unocss"
    none = "none"  # hand-written / inline


class ItemKind(str, Enum):
    """The kind of generative item — drives which rules are eligible."""

    component = "component"
    store = "store"
    hook = "hook"
    util = "util"
    page = "page"


ItemId = str
RuleId = str


class Item(BaseModel):
    """One generative item in the library.

    An item is a *specification*, not code: it names a thing, tags it with a
    target + css + kind, and carries a free-form ``intent`` (what it should do)
    plus structured ``props`` (fields the rules fill in). Code is always
    *generated* from this spec + the dictionary — never hand-stored.
    """

    id: ItemId
    name: str
    kind: ItemKind
    target: Target
    css: CssLib
    intent: str = ""  # natural-language spec ("a live fleet map with filters")
    props: dict[str, Any] = Field(default_factory=dict)  # structured inputs
    version: int = 0  # bumped on each accepted generation


class Log(BaseModel):
    """One structured log entry attached to a generation.

    Logs are the *keeping logs* half of the product thesis: every generation
    records what happened (rules fired, refusals, token-ish costs) so the
    surface can show a real trail instead of a black box.
    """

    id: str = ""
    generation_id: str = ""
    level: Literal["info", "warn", "error", "rule"] = "info"
    message: str = ""
    meta: dict[str, Any] = Field(default_factory=dict)


class Generation(BaseModel):
    """One generated snapshot of an item.

    A generation is immutable once produced. The *current* code of an item is
    simply its latest accepted generation. ``diff_vs_prev`` is computed at
    generation time (see ``diff``) so the UI never diffs — it only reads.
    """

    id: str = ""
    item_id: ItemId
    prompt: str = ""  # the chat prompt that triggered it
    code: str = ""  # the generated source
    target: Target = Target.tsx
    css: CssLib = CssLib.tailwind
    rules_used: list[RuleId] = Field(default_factory=list)  # which rules fired
    diff_vs_prev: dict[str, Any] = Field(default_factory=dict)  # additions/deletions
    accepted: bool = False
    created_at: str = ""  # ISO timestamp
    seq: int = 0  # monotonic per item (1, 2, 3, ...)


class Dictionary(BaseModel):
    """The expandable dictionary of generation rules.

    The dictionary is the thing you grow: add a rule and every item whose
    (kind, target, css) it matches can now use it. Rules are selected and
    ordered by ``rules.select_rules``; the generator never hard-codes a target.
    """

    rules: list["RuleRef"] = Field(default_factory=list)


class RuleRef(BaseModel):
    """A rule as stored in the dictionary (id + enabled + override order)."""

    id: RuleId
    enabled: bool = True
    order: int = 0  # force a composition order lower than the default
