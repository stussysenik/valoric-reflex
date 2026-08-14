"""The generator: item + dictionary + prompt -> Generation.

Pure and deterministic given its inputs (the prompt is recorded but the
code comes from rule composition, so generation is reproducible and testable —
no hidden model call inside the engine). A thin ``LlmProposer`` seam is left
for an optional model-backed rewrite; without it the store runs entirely
offline, which is the honest default.
"""

from __future__ import annotations

import datetime as _dt
import uuid
from typing import Iterable, Optional

from . import diff as _diff
from .model import (
    CssLib,
    Generation,
    Item,
    ItemId,
    Log,
    RuleId,
    Target,
)
from .rules import Rule, compose, select_rules


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def _new_id(prefix: str = "gen") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class LlmProposer:
    """Optional seam for a model-backed rewrite of composed code.

    The engine never *requires* an LLM: ``generate`` works fully offline by
    composing rules. If a proposer is supplied and ``use_llm`` is set on the
    call, the composed source is handed to ``rewrite`` for a target-aware
    polish; any failure falls back to the composed code so generation always
    produces output. This keeps the store honest — it demos and tests without a
    key — while leaving the generative door open.
    """

    def rewrite(self, item: Item, code: str, prompt: str) -> str:  # pragma: no cover
        return code


# Module-level default (None = offline). Tests can swap this.
_proposer: Optional[LlmProposer] = None


def set_proposer(p: Optional[LlmProposer]) -> None:
    global _proposer
    _proposer = p


def generate(
    item: Item,
    *,
    prompt: str = "",
    prev_code: str = "",
    seq: int = 1,
    rules_iter: Iterable[Rule] | None = None,
    use_llm: bool = False,
    generation_id: str = "",
) -> Generation:
    """Generate one snapshot of ``item``.

    Composition selects the dictionary rules matching the item's
    (kind, target, css), resolves each against the item's context, and joins
    them. The diff vs ``prev_code`` is computed here so the result is a
    complete, immutable ``Generation`` ready to store and render.
    """
    code, used = compose(item, list(rules_iter) if rules_iter else None)

    if use_llm and _proposer is not None:
        try:
            code = _proposer.rewrite(item, code, prompt)
        except Exception as exc:  # never let an optional LLM break generation
            code = code + f"\n// (llm rewrite failed, kept composed output: {exc})\n"

    d = _diff.diff(prev_code, code)
    return Generation(
        id=generation_id or _new_id("gen"),
        item_id=item.id,
        prompt=prompt,
        code=code,
        target=item.target,
        css=item.css,
        rules_used=used,
        diff_vs_prev=d,
        accepted=True,
        created_at=_now_iso(),
        seq=seq,
    )


def explain_rules(item: Item, rules_iter: Iterable[Rule] | None = None) -> list[dict]:
    """Human-readable list of the rules that would fire for an item.

    Used by the generation side-panel so the user sees *why* the code looks
    the way it does — the dictionary made legible.
    """
    pool = list(rules_iter) if rules_iter is not None else None
    selected = select_rules(item, pool)
    eligible = select_rules(item, pool)
    # Also report the full dictionary with applied/missed for transparency.
    full = list(pool) if pool is not None else selected
    out: list[dict] = []
    applied_ids = {r.id for r in eligible}
    for r in full:
        out.append(
            {
                "id": r.id,
                "name": r.name,
                "group": r.group,
                "applied": r.id in applied_ids,
                "description": r.description,
                "order": r.order,
            }
        )
    return out


def make_log(generation: Generation, level: str, message: str, **meta) -> Log:
    return Log(
        id=_new_id("log"),
        generation_id=generation.id,
        level=level,
        message=message,
        meta=meta,
    )


# Kept for potential callers; ItemId is the canonical type alias.
ItemId = ItemId
