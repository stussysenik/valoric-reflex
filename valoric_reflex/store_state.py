"""Reflex state for the generative store.

Wires the pure engine (rules/generate/diff) to PocketBase and the UI. The
State keeps only serializable caches (``_items``/``_generations``/``_logs``/
``_dictionary``); every PocketBase client is created + closed inside a single
handler so nothing un-serializable crosses the Reflex boundary.

The surface demonstrates two theses:
  - **Neutrality** — the same item spec emits genuinely different source per
    target, because a target is just an enum value and every rule carries a
    per-target template. The engine never special-cases a framework.
  - **The dictionary is the thing you expand** — code is *composed* from rules,
    so adding a rule changes output without touching the engine. The chat prompt
    is recorded for provenance but never alters the composed code (honest,
    offline default — no hidden model call). To change the output, expand the
    dictionary.
"""

from __future__ import annotations

import os
from typing import Any

import reflex as rx

from valoric_reflex.store import diff as _diff
from valoric_reflex.store import generate as _generate
from valoric_reflex.store import rules as _rules
from valoric_reflex.store.model import CssLib, Item, ItemKind, Target
from valoric_reflex.store import pb as _pb_mod

# Anchor the auth token next to pb.py so the client resolves it regardless of cwd.
_PB_TOKEN_FILE = os.path.join(os.path.dirname(_pb_mod.__file__), ".pb_token")

# Target badge accent colors (the only spot color in the neutral chrome).
_TARGET_COLOR: dict[str, str] = {
    "tsx": "#3178C6",
    "react": "#61DAFB",
    "vue": "#42B883",
    "svelte": "#FF3E00",
    "swift": "#F05138",
    "reflex": "#D76893",
    "vanilla": "#8C8C8C",
}


def _pb() -> _pb_mod.PocketBase:
    """Build an authenticated client with the token anchored to the store pkg."""
    token = ""
    if os.path.exists(_PB_TOKEN_FILE):
        token = open(_PB_TOKEN_FILE).read().strip()
    return _pb_mod.PocketBase(base=_pb_mod.BASE, token=token)


class StoreState(rx.State):
    """Generative-store state: library + chat + generation + history + logs."""

    # --- library ---
    _items: list[dict] = []
    library_query: str = ""
    selected_key: str = ""

    # --- chat / generation proposal ---
    chat_input: str = ""
    chat: list[dict] = []
    pending_generation: dict | None = None
    golem_busy: bool = False

    # --- stored records for the selected item ---
    _generations: list[dict] = []
    _logs: list[dict] = []
    _dictionary: list[dict] = []
    selected_gen_key: str = ""  # "" = live/current; else viewing a stored snapshot

    # --- surface tabs ---
    bottom_tab: str = "history"  # "history" | "logs"

    # --- status ---
    toast: str = ""

    # ------------------------------------------------------------------
    # Bootstrap + PocketBase refresh (one client per call, closed after).
    # ------------------------------------------------------------------
    def _pb_call(self, fn):
        pb = _pb()
        try:
            return fn(pb)
        finally:
            pb.close()

    def _bootstrap(self) -> None:
        self._refresh_library()
        self._refresh_dictionary()
        if self._items and not self.selected_key:
            self.selected_key = self._items[0].get("key", "")
        self._refresh_generations()
        self._refresh_logs()

    def _refresh_library(self) -> None:
        try:
            self._items = self._pb_call(lambda p: p.list(_pb_mod.ITEMS, sort="name"))
        except Exception as exc:  # noqa: BLE001 — surface, never crash
            self.toast = f"PocketBase unreachable: {exc}"

    def _refresh_generations(self) -> None:
        if not self.selected_key:
            self._generations = []
            return
        try:
            self._generations = self._pb_call(
                lambda p: p.get_generations(self.selected_key)
            )
        except Exception as exc:  # noqa: BLE001
            self.toast = f"Could not load generations: {exc}"

    def _refresh_dictionary(self) -> None:
        try:
            self._dictionary = self._pb_call(lambda p: p.get_dictionary())
        except Exception:  # dictionary metadata is non-critical
            self._dictionary = []

    def _refresh_logs(self) -> None:
        key = self.selected_gen_key
        if not key:
            key = (self._generations[-1].get("key") if self._generations else "")
        if not key:
            self._logs = []
            return
        try:
            self._logs = self._pb_call(lambda p: p.get_logs(key))
        except Exception as exc:  # noqa: BLE001
            self.toast = f"Could not load logs: {exc}"

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _item_obj(self, d: dict) -> Item:
        return Item(
            id=d["key"],
            name=d["name"],
            kind=ItemKind(d["kind"]),
            target=Target(d["target"]),
            css=CssLib(d["css"]),
            intent=d.get("intent", ""),
            props=d.get("props", {}),
            version=d.get("version", 0),
        )

    @property
    def selected_item(self) -> dict | None:
        for i in self._items:
            if i.get("key") == self.selected_key:
                return i
        return None

    def _latest_code(self) -> str:
        return (self._generations[-1].get("code", "")) if self._generations else ""

    def _next_seq(self) -> int:
        return (max((g.get("seq", 0) for g in self._generations), default=0) + 1)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    # --- explicit setters (auto-setters are deprecated + import-order fragile) ---
    def set_library_query(self, value: str) -> None:
        self.library_query = value

    def set_chat_input(self, value: str) -> None:
        self.chat_input = value

    def select_item(self, key: str) -> None:
        self.selected_key = key
        self.selected_gen_key = ""
        self.pending_generation = None
        self.chat = []
        self._refresh_generations()
        self._refresh_logs()

    def set_bottom_tab(self, tab: str) -> None:
        self.bottom_tab = tab

    def select_history(self, gen_key: str) -> None:
        """Toggle a stored generation snapshot in the code panel."""
        self.selected_gen_key = gen_key if self.selected_gen_key != gen_key else ""
        self._refresh_logs()

    def propose(self) -> None:
        """Compose the selected item and stage a generation proposal."""
        item = self.selected_item
        if not item:
            return
        obj = self._item_obj(item)
        prompt = self.chat_input.strip() or "regenerate"
        gen = _generate.generate(
            obj, prompt=prompt, prev_code=self._latest_code(), seq=self._next_seq()
        )
        rules = _rules.explain_rules(obj)
        self.pending_generation = {
            "code": gen.code,
            "prompt": prompt,
            "rules_used": gen.rules_used,
            "diff": gen.diff_vs_prev,
            "rules": rules,
            "target": obj.target.value,
            "css": obj.css.value,
            "seq": gen.seq,
        }
        self.chat.append({"role": "user", "text": prompt})
        fired = [r["name"] for r in rules if r["applied"]]
        missed = [r["name"] for r in rules if not r["applied"]]
        d = gen.diff_vs_prev
        msg = (
            f"This {obj.target.value} {obj.kind.value} composes {len(fired)} rules: "
            f"{', '.join(fired)}. +{d['additions']}/-{d['deletions']} lines vs the "
            f"previous generation."
        )
        if missed:
            msg += f" Not firing: {', '.join(missed)} — add a rule matching this target/kind to expand the output."
        msg += " Accept to save this snapshot."
        self.chat.append({"role": "golem", "text": msg})
        self.chat_input = ""

    def accept_generation(self) -> None:
        p = self.pending_generation
        item = self.selected_item
        if not p or not item:
            return
        gen_key = _pb_mod._new_gen_key(item["key"])
        pb = _pb()
        try:
            pb.create(
                _pb_mod.GENERATIONS,
                gen_key,
                {
                    "item_key": item["key"],
                    "prompt": p["prompt"],
                    "code": p["code"],
                    "target": p["target"],
                    "css": p["css"],
                    "rules_used": p["rules_used"],
                    "diff_vs_prev": p["diff"],
                    "seq": p["seq"],
                },
            )
            pb.create(
                _pb_mod.LOGS,
                _pb_mod._new_log_key(),
                {
                    "generation_key": gen_key,
                    "level": "info",
                    "message": (
                        f"Generation {p['seq']} accepted "
                        f"(+{p['diff']['additions']}/-{p['diff']['deletions']})"
                    ),
                },
            )
        finally:
            pb.close()
        self.pending_generation = None
        self.selected_gen_key = gen_key
        self.chat.append({"role": "system", "text": f"Generation {p['seq']} saved."})
        self._refresh_generations()
        self._refresh_logs()
        self.toast = f"Generation {p['seq']} saved"

    def reject_generation(self) -> None:
        self.pending_generation = None
        self.chat.append({"role": "system", "text": "Proposal discarded."})

    # ------------------------------------------------------------------
    # Derived views (plain values only — render reads these via .get()).
    # ------------------------------------------------------------------
    @rx.var
    def library_rows(self) -> list[dict]:
        """Flat, render-order rows for the item library — section headers and
        item rows interleaved. A flat list means ONE ``rx.foreach`` and no
        nested-foreach ``Any`` typing problem."""
        q = self.library_query.strip().lower()
        items = self._items
        if q:
            items = [
                i
                for i in items
                if q in i.get("name", "").lower() or q in i.get("key", "").lower()
            ]
        grouped: dict[str, list[dict]] = {}
        order: list[str] = []
        for i in items:
            k = i.get("kind", "component")
            grouped.setdefault(k, []).append(i)
            if k not in order:
                order.append(k)
        rows: list[dict] = []
        for k in order:
            rows.append({"kind": "header", "header": f"{k.capitalize()}s"})
            for i in grouped[k]:
                rows.append({"kind": "item", **i})
        return rows

    @rx.var
    def library_count(self) -> int:
        return len(self._items)

    @rx.var
    def has_pending(self) -> bool:
        return self.pending_generation is not None

    @rx.var
    def selected_generation(self) -> dict | None:
        key = self.selected_gen_key
        if not key:
            return None
        for g in self._generations:
            if g.get("key") == key:
                return g
        return None

    @rx.var
    def code(self) -> str:
        gen = self.selected_generation
        if gen:
            return gen.get("code", "")
        item = self.selected_item
        if not item:
            return ""
        return _generate.generate(self._item_obj(item), prev_code=self._latest_code()).code

    @rx.var
    def gen_rules_fired(self) -> list[dict]:
        item = self.selected_item
        if not item:
            return []
        sel = _rules.select_rules(self._item_obj(item))
        return [{"id": r.id, "name": r.name, "group": r.group} for r in sel]

    @rx.var
    def diff_summary(self) -> str:
        gen = self.selected_generation
        if gen:
            return _diff.summary(gen.get("diff_vs_prev", {}))
        item = self.selected_item
        if not item:
            return ""
        g = _generate.generate(self._item_obj(item), prev_code=self._latest_code())
        return _diff.summary(g.diff_vs_prev)

    @rx.var
    def diff_counts(self) -> dict:
        gen = self.selected_generation
        d = gen.get("diff_vs_prev", {}) if gen else {}
        if d:
            return d
        item = self.selected_item
        if not item:
            return {"additions": 0, "deletions": 0, "cur_lines": 0}
        return _generate.generate(self._item_obj(item), prev_code=self._latest_code()).diff_vs_prev

    @rx.var
    def dictionary_rows(self) -> list[dict]:
        item = self.selected_item
        if not item:
            return []
        return _rules.explain_rules(self._item_obj(item))

    @rx.var
    def history_rows(self) -> list[dict]:
        rows: list[dict] = []
        for g in self._generations:
            rows.append(
                {
                    "key": g.get("key", ""),
                    "seq": g.get("seq", 0),
                    "prompt": g.get("prompt", ""),
                    "target": g.get("target", ""),
                    "summary": _diff.summary(g.get("diff_vs_prev", {})),
                    "created_at": g.get("created_at", ""),
                }
            )
        return rows

    @rx.var
    def log_rows(self) -> list[dict]:
        return self._logs
