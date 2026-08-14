"""Engine tests for the generative store.

Proves the thesis: the store is *neutral* (a target is just an enum value and
the engine emits real, different source per target) and the dictionary is the
thing you *expand* (adding a rule changes output without touching the engine).
"""

from __future__ import annotations

import time

import pytest

from valoric_reflex.store import generate
from valoric_reflex.store.diff import diff, summary
from valoric_reflex.store.model import (
    CssLib,
    Item,
    ItemKind,
    Target,
)
from valoric_reflex.store.rules import (
    Rule,
    any_target,
    builtin_rules,
    compose,
    select_rules,
)


def _item(target: Target = Target.tsx, **kw) -> Item:
    kw.setdefault("kind", ItemKind.component)
    return Item(
        id="fleet_view",
        name="Fleet View",
        target=target,
        css=kw.pop("css", CssLib.tailwind),
        intent="a live fleet map with filters",
        **kw,
    )


# 1. Neutrality: different targets -> genuinely different source.
def test_targets_emit_different_code():
    tsx = generate(_item(Target.tsx)).code
    vue = generate(_item(Target.vue)).code
    svelte = generate(_item(Target.svelte)).code
    swift = generate(_item(Target.swift)).code
    reflex = generate(_item(Target.reflex)).code
    vanilla = generate(_item(Target.vanilla)).code

    # Each framework idiom should appear in its own output and no other's.
    assert "React" in tsx or "react" in tsx
    assert "<template>" in vue and "<template>" not in tsx
    assert "{#each" in svelte and "{#each" not in vue
    assert "View {" in swift and "View {" not in svelte
    assert "rx.State" in reflex and "rx.State" not in vanilla
    assert "innerHTML" in vanilla and "innerHTML" not in tsx

    # And no two framework outputs should be identical.
    codes = [tsx, vue, svelte, swift, reflex, vanilla]
    assert len(set(codes)) == len(codes), "two targets produced identical code"


# 2. The dictionary is the thing you expand: adding a rule changes output.
def test_adding_rule_changes_output():
    item = _item(Target.tsx)
    before, _ = compose(item)

    marker_rule = Rule(
        id="test.marker",
        name="Test Marker",
        description="Appends a sentinel so the test can observe it.",
        order=999,
        applies=any_target,
        group="Test",
        build=lambda t: lambda item: "\n// DICT_RULE_MARKER_V1\n",
    )
    after, used = compose(item, list(builtin_rules()) + [marker_rule])

    assert "DICT_RULE_MARKER_V1" not in before
    assert "DICT_RULE_MARKER_V1" in after
    assert "test.marker" in used


# 3. Selecting rules is keyed to kind (component rules don't fire for stores).
def test_rules_are_kind_selective():
    comp = _item(Target.tsx, kind=ItemKind.component)
    store = _item(Target.tsx, kind=ItemKind.store)
    comp_rules = {r.id for r in select_rules(comp)}
    store_rules = {r.id for r in select_rules(store)}
    assert "component.body" in comp_rules
    assert "store.body" not in comp_rules
    assert "store.body" in store_rules
    assert "component.body" not in store_rules


# 4. Style rule keys off the css library.
def test_css_lib_changes_style_output():
    tw = generate(_item(Target.tsx, css=CssLib.tailwind)).code
    cm = generate(_item(Target.tsx, css=CssLib.css_modules)).code
    none = generate(_item(Target.tsx, css=CssLib.none)).code
    assert "tailwind" in tw
    assert "css-modules" in cm.lower() or "styles" in cm
    # with css=none the style block should be absent
    assert "tailwind" not in none


# 5. Diff counts are sane and summary renders.
def test_diff_counts_and_summary():
    prev = "a\nb\nc\n"
    cur = "a\nx\nc\nd\n"
    d = diff(prev, cur)
    assert d["additions"] == 2  # x, d
    assert d["deletions"] == 1  # b
    assert d["unchanged"] == 2  # a, c
    s = summary(d)
    assert "+2" in s and "-1" in s


def test_diff_first_generation():
    """First generation (no prev) should count every line as added."""
    code = generate(_item(Target.tsx)).code  # prev defaults to ""
    d = diff("", code)
    assert d["additions"] == d["cur_lines"]
    assert d["deletions"] == 0


# 6. Generation records rules used + monotonic seq + is immutable-shaped.
def test_generation_records_rules_and_seq():
    g = generate(_item(Target.tsx), prompt="add dark mode", seq=3)
    assert g.prompt == "add dark mode"
    assert g.seq == 3
    assert "foundation.header" in g.rules_used
    assert g.target == Target.tsx
    assert g.accepted is True
    assert g.created_at  # populated timestamp


# 7. compose skips empty fragments (an inapplicable rule is harmless).
def test_compose_skips_empty_fragments():
    empty_rule = Rule(
        id="test.empty",
        name="Empty",
        description="Yields nothing.",
        order=40,
        applies=any_target,
        group="Test",
        build=lambda t: lambda item: "",
    )
    code, used = compose(_item(Target.tsx), list(builtin_rules()) + [empty_rule])
    assert "test.empty" not in used
    assert code  # other rules still produced output


# 8. Determinism: same input -> same output (no hidden RNG).
def test_generation_is_deterministic():
    a = generate(_item(Target.swift), prompt="p").code
    b = generate(_item(Target.swift), prompt="p").code
    assert a == b


# 9. A broken rule must never kill generation (compose wraps exceptions).
def test_broken_rule_is_isolated():
    bad = Rule(
        id="test.broken",
        name="Broken",
        description="Always raises.",
        order=40,
        applies=any_target,
        group="Test",
        build=lambda t: lambda item: 1 / 0,  # type: ignore[return-value]
    )
    code, used = compose(_item(Target.tsx), list(builtin_rules()) + [bad])
    assert "test.broken" in used
    assert "failed" in code  # the error fragment, not a crash
