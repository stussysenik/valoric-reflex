"""The dictionary of generation rules — the thing you expand.

A *rule* is a named, ordered, target-aware code-building block. It declares
which (kind, target, css) tuples it applies to and carries a template per
target. To generate an item you:

    1. ``select_rules`` — filter the dictionary to rules matching the item's
       (kind, target, css), composed in ``order``.
    2. ``compose`` — resolve each rule's template against the item's context
       (name / intent / props) and concatenate.

The store is *neutral* because a target is just an enum value and a rule's
output for that target is just a template — the selector/composer never
special-case a framework. Add a target by extending the ``Target`` enum and
adding templates; add a rule by appending to ``DICTIONARY``. The generator and
UI are unchanged. That is the whole point of the dictionary: it is the thing
you expand, and expansion never touches the engine.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable, Iterable

from .model import CssLib, Item, ItemKind, Target

RuleId = str

# A template is a function of the item -> source string. Keeping it callable
# (not a bare string) lets rules do real, target-specific work (e.g. SwiftUI
# layout vs JSX) without the composer knowing any framework.
TemplateFn = Callable[[Item], str]


@dataclass
class Rule:
    """One generation rule.

    ``applies`` is a predicate over (kind, target, css). The built-ins use the
    named helpers below; a rule may also pass an arbitrary predicate for
    cross-cutting concerns (e.g. "only when the item has a ``fields`` prop").

    ``build`` returns the target-specific template function for a given target,
    so one rule cleanly emits different source for tsx vs vue vs swift.
    """

    id: RuleId
    name: str
    description: str
    order: int  # global composition order (lower = earlier)
    applies: Callable[[ItemKind, Target, CssLib], bool]
    build: Callable[[Target], TemplateFn]
    # Human-facing grouping for the dictionary UI (Foundation / Logic / ...).
    group: str = "General"


# ---------------------------------------------------------------------------
# Predicate helpers — the eligibility language of the dictionary.
# ---------------------------------------------------------------------------


def any_target(k: ItemKind, t: Target, c: CssLib) -> bool:
    return True


def target_is(*targets: Target) -> Callable[[ItemKind, Target, CssLib], bool]:
    ts = set(targets)
    return lambda k, t, c: t in ts


def kind_is(*kinds: ItemKind) -> Callable[[ItemKind, Target, CssLib], bool]:
    ks = set(kinds)
    return lambda k, t, c: k in ks


def kind_target(
    kinds: Iterable[ItemKind], targets: Iterable[Target]
) -> Callable[[ItemKind, Target, CssLib], bool]:
    ks, ts = set(kinds), set(targets)
    return lambda k, t, c: k in ks and t in ts


def tsx_only(k: ItemKind, t: Target, c: CssLib) -> bool:
    return t in (Target.tsx, Target.react)


def framework_only(k: ItemKind, t: Target, c: CssLib) -> bool:
    """Applies to every UI framework target — not vanilla util code."""
    return t in (Target.tsx, Target.react, Target.vue, Target.svelte)


# ---------------------------------------------------------------------------
# Template helpers — small composable fragments shared across targets.
# ---------------------------------------------------------------------------


_CAMEL = re.compile(r"[^a-zA-Z0-9]+")


def _class_name(name: str) -> str:
    """'fleet view' -> 'FleetView' (PascalCase), stable enough for exports."""
    return "".join(w[:1].upper() + w[1:] for w in _CAMEL.split(name) if w)


def _css_block(item: Item, lines: list[str]) -> str:
    """Render a CSS-block for the item's css lib (used by style rules)."""
    cls = _class_name(item.name)
    if item.css == CssLib.css_modules:
        return "\n".join(f".{cls} {{\n  {ln}\n}}" for ln in lines)
    if item.css == CssLib.styled_components:
        return f"const {cls} = styled.div`\n" + "\n".join(f"  {ln}" for ln in lines) + "\n`;"
    # vanilla / none — a plain class selector
    return "\n".join(f".{cls} {{\n  {ln}\n}}" for ln in lines)


# ---------------------------------------------------------------------------
# The built-in dictionary. Appending a rule here expands the store. The
# templates are real and target-specific — this is what makes one item emit
# React in one tab and SwiftUI in another.
# ---------------------------------------------------------------------------


def _foundation_header(item: Item) -> str:
    cls = _class_name(item.name)
    return (
        f"// {cls}\n"
        f"// target: {item.target.value} · css: {item.css.value}\n"
        f"// intent: {item.intent.strip() or '(none)'}\n"
    )


def _tsx_imports(item: Item) -> str:
    cls = _class_name(item.name)
    head = [f'import React from "react";']
    if item.kind.value == "store":
        head.append('import { create } from "zustand";')
    if item.css == CssLib.css_modules:
        head.append(f'import styles from "./{cls}.module.css";')
    return "\n".join(head) + "\n"


def _vue_imports(item: Item) -> str:
    if item.kind.value == "store":
        return 'import { defineStore } from "pinia";\n'
    return 'import { defineComponent } from "vue";\n'


def _svelte_imports(item: Item) -> str:
    if item.kind.value == "store":
        return 'import { writable } from "svelte/store";\n'
    return ""


def _swift_imports(item: Item) -> str:
    return "import SwiftUI\n"


def _reflex_imports(item: Item) -> str:
    return "import reflex as rx\n"


def _vanilla_imports(item: Item) -> str:
    return ""


def _rule_foundation_header() -> Rule:
    return Rule(
        id="foundation.header",
        name="File Header",
        description="Target + intent comment block.",
        order=0,
        applies=any_target,
        group="Foundation",
        build=lambda t: _foundation_header,
    )


def _rule_imports() -> Rule:
    _map: dict[Target, TemplateFn] = {
        Target.tsx: _tsx_imports,
        Target.react: _tsx_imports,
        Target.vue: _vue_imports,
        Target.svelte: _svelte_imports,
        Target.swift: _swift_imports,
        Target.reflex: _reflex_imports,
        Target.vanilla: _vanilla_imports,
    }

    def build(t: Target) -> TemplateFn:
        fn = _map.get(t, lambda item: "")

        def gen(item: Item) -> str:
            return fn(item)

        return gen

    return Rule(
        id="foundation.imports",
        name="Imports",
        description="Framework-appropriate import block.",
        order=10,
        applies=any_target,
        group="Foundation",
        build=build,
    )


def _rule_component_body() -> Rule:
    """The actual component body — the meat. Per-target real source."""

    def build(t: Target) -> TemplateFn:
        cls = _class_name  # closure helper

        def tsx(item: Item) -> str:
            name = cls(item.name)
            fields = item.props.get("fields", ["title", "status"])
            rows = "\n      ".join(f"<li key={{i}}>{{{f}}}</li>" for f in fields)
            cls_expr = f'className={{{cls(item.name)}Styles}}' if item.css == CssLib.css_modules else 'className="space-y-2"'
            return (
                f"export default function {name}() {{\n"
                f"  const items: string[] = [];\n"
                f"  return (\n"
                f"    <ul {cls_expr}>\n"
                f"      {rows}\n"
                f"    </ul>\n"
                f"  );\n"
                f"}}\n"
            )

        def vue(item: Item) -> str:
            name = cls(item.name)
            return (
                f"<script setup lang=\"ts\">\n"
                f"definePage({{ name: \"{name}\" }});\n"
                f"</script>\n"
                f"<template>\n"
                f"  <ul class=\"space-y-2\">\n"
                f"    <li v-for=\"(f, i) in fields\" :key=\"i\">{{ f }}</li>\n"
                f"  </ul>\n"
                f"</template>\n"
            )

        def svelte(item: Item) -> str:
            name = cls(item.name)
            return (
                f"<script lang=\"ts\">\n"
                f"  let fields: string[] = [];\n"
                f"</script>\n"
                f"<ul class=\"space-y-2\">\n"
                f"  {{#each fields as f, i}}\n"
                f"    <li>{{ f }}</li>\n"
                f"  {{/each}}\n"
                f"</ul>\n"
            )

        def swift(item: Item) -> str:
            name = cls(item.name)
            return (
                f"struct {name}: View {{\n"
                f"  @State private var items: [String] = []\n"
                f"  var body: some View {{\n"
                f"    List(items, id: \\.self) {{ Text($0) }}\n"
                f"      .listStyle(.plain)\n"
                f"  }}\n"
                f"}}\n"
            )

        def reflex(item: Item) -> str:
            name = cls(item.name)
            return (
                f"class {name}State(rx.State):\n"
                f"    items: list[str] = []\n\n"
                f"def {name.lower()}_view() -> rx.Component:\n"
                f"    return rx.foreach({name}State.items, lambda t: rx.text(t))\n"
            )

        def vanilla(item: Item) -> str:
            name = cls(item.name)
            return (
                f"export function render{name}(root: HTMLElement, items: string[]) {{\n"
                f"  root.innerHTML = `<ul>${{items.map((s) => `<li>${{s}}</li>`).join(\"\")}}</ul>`;\n"
                f"}}\n"
            )

        _by_target = {
            Target.tsx: tsx,
            Target.react: tsx,
            Target.vue: vue,
            Target.svelte: svelte,
            Target.swift: swift,
            Target.reflex: reflex,
            Target.vanilla: vanilla,
        }
        fn = _by_target.get(t, tsx)

        def gen(item: Item) -> str:
            return fn(item)

        return gen

    return Rule(
        id="component.body",
        name="Component Body",
        description="The framework-specific component implementation.",
        order=50,
        applies=lambda k, t, c: k == ItemKind.component,
        group="Structure",
        build=build,
    )


def _rule_store_body() -> Rule:
    def build(t: Target) -> TemplateFn:
        cls = _class_name

        def tsx(item: Item) -> str:
            name = cls(item.name)
            return (
                f"interface {name}State {{\n"
                f"  items: string[];\n"
                f"  setItems: (next: string[]) => void;\n"
                f"}}\n\n"
                f"export const use{name} = create<{name}State>((set) => ({{\n"
                f"  items: [],\n"
                f"  setItems: (next) => set({{ items: next }}),\n"
                f"}}));\n"
            )

        def vue(item: Item) -> str:
            name = cls(item.name)
            return (
                f"export const use{name} = defineStore('{name.lower()}', {{\n"
                f"  state: () => ({ items: [] as string[] }),\n"
                f"  actions: {{\n"
                f"    setItems(next: string[]) {{ this.items = next; }},\n"
                f"  }},\n"
                f"}});\n"
            )

        def svelte(item: Item) -> str:
            name = cls(item.name)
            return (
                f"function create{name}() {{\n"
                f"  const items = writable<string[]>([]);\n"
                f"  return {{ items, setItems: (n: string[]) => items.set(n) }};\n"
                f"}}\n\n"
                f"export const {name.lower()} = create{name}();\n"
            )

        def swift(item: Item) -> str:
            name = cls(item.name)
            return (
                f"@Main\n"
                f"struct {name}: App {{\n"
                f"  @StateObject private var store = {name}Store()\n"
                f"  var body: some Scene {{\n"
                f"    WindowGroup {{ ContentView() }}\n"
                f"  }}\n"
                f"}}\n\n"
                f"class {name}Store: ObservableObject {{\n"
                f"  @Published var items: [String] = []\n"
                f"}}\n"
            )

        def reflex(item: Item) -> str:
            name = cls(item.name)
            return (
                f"class {name}(rx.State):\n"
                f"    items: list[str] = []\n\n"
                f"    def set_items(self, next: list[str]) -> None:\n"
                f"        self.items = next\n"
            )

        def vanilla(item: Item) -> str:
            name = cls(item.name)
            return (
                f"function create{name}Store() {{\n"
                f"  let items: string[] = [];\n"
                f"  const listeners = new Set<() => void>();\n"
                f"  return {{\n"
                f"    get items() {{ return items; }},\n"
                f"    setItems(n: string[]) {{ items = n; listeners.forEach((l) => l()); }},\n"
                f"    subscribe(l: () => void) {{ listeners.add(l); return () => listeners.delete(l); }},\n"
                f"  }};\n"
                f"}}\n"
            )

        _by_target = {
            Target.tsx: tsx,
            Target.react: tsx,
            Target.vue: vue,
            Target.svelte: svelte,
            Target.swift: swift,
            Target.reflex: reflex,
            Target.vanilla: vanilla,
        }
        fn = _by_target.get(t, tsx)

        def gen(item: Item) -> str:
            return fn(item)

        return gen

    return Rule(
        id="store.body",
        name="Store Body",
        description="A framework-specific state store.",
        order=50,
        applies=lambda k, t, c: k == ItemKind.store,
        group="Structure",
        build=build,
    )


def _rule_style_block() -> Rule:
    def build(t: Target) -> TemplateFn:
        def gen(item: Item) -> str:
            cls = _class_name(item.name)
            if item.css == CssLib.tailwind:
                return f"/* tailwind: apply `space-y-2 p-4 rounded-lg border` to root */\n"
            if item.css == CssLib.unocss:
                return f"/* unocss: `flex flex-col gap-2 p-4 rd-lg b-1` */\n"
            if item.css == CssLib.pico:
                return f"/* pico: wrap root in <article> for card styling */\n"
            return _css_block(item, ["display: flex; flex-direction: column; gap: 8px;"])

        return gen

    return Rule(
        id="style.block",
        name="Style Block",
        description="CSS output keyed to the item's css library.",
        order=80,
        applies=lambda k, t, c: c != CssLib.none,
        group="Style",
        build=build,
    )


def _rule_export_footer() -> Rule:
    def build(t: Target) -> TemplateFn:
        def gen(item: Item) -> str:
            cls = _class_name(item.name)
            if t in (Target.tsx, Target.react, Target.vanilla):
                return f"\nexport default {cls};\n"
            return ""

        return gen

    return Rule(
        id="foundation.export",
        name="Export",
        description="Final export statement where the target uses one.",
        order=100,
        applies=lambda k, t, c: t in (Target.tsx, Target.react, Target.vanilla),
        group="Foundation",
        build=build,
    )


# The canonical built-in rule set. The dictionary UI lists these; the generator
# selects from them. APPEND to expand the store.
_BUILTINS: list[Rule] = [
    _rule_foundation_header(),
    _rule_imports(),
    _rule_component_body(),
    _rule_store_body(),
    _rule_style_block(),
    _rule_export_footer(),
]


# ---------------------------------------------------------------------------
# Selection + composition.
# ---------------------------------------------------------------------------


def select_rules(
    item: Item, rules_iter: Iterable[Rule] | None = None
) -> list[Rule]:
    """Filter + order the dictionary for an item's (kind, target, css)."""
    pool = rules_iter if rules_iter is not None else _BUILTINS
    matched = [r for r in pool if r.applies(item.kind, item.target, item.css)]
    return sorted(matched, key=lambda r: r.order)


def compose(item: Item, rules_iter: list[Rule] | None = None) -> tuple[str, list[RuleId]]:
    """Compose an item's selected rules into source.

    Returns (code, rules_used). Each rule is built for the item's target and
    resolved against the item's context. Empty fragments are skipped so adding
    an inapplicable rule is harmless.
    """
    selected = rules_iter if rules_iter is not None else select_rules(item)
    parts: list[str] = []
    used: list[RuleId] = []
    for rule in selected:
        try:
            fragment = rule.build(item.target)(item)
        except Exception as exc:  # a broken rule must never kill generation
            fragment = f"// rule `{rule.id}` failed: {exc}\n"
        if fragment == "":
            continue
        parts.append(fragment)
        used.append(rule.id)
    return "\n".join(parts), used


def builtin_rules() -> list[Rule]:
    """Return a shallow copy of the built-in rule set (for UIs / extension)."""
    return list(_BUILTINS)


def rule_by_id(rule_id: str) -> Rule | None:
    for r in _BUILTINS:
        if r.id == rule_id:
            return r
    return None
