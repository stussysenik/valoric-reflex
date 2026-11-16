"""Constraint-driven spatial layout — the "valoric" creative engine.

Composes the generative CONTENT system (which blocks, what text) with a
generative SPATIAL system (where, how big).  Blocks are *grown* from a set of
weighted constraints, not hand-placed: a generator proposes candidate
arrangements, each is scored by the constraint suite, and the highest-scoring
one wins.  Tune the constraint weights -> the same blocks re-compose into a
different layout.  That re-composition under taste is the valoric idea.

Pure logic lives in ``_Engine``/constraints/generators (no Reflex); the
``render_canvas`` function at the bottom is the only rendering seam.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

# ---------------------------------------------------------------------------
# Spatial primitives
# ---------------------------------------------------------------------------

CANVAS_W, CANVAS_H = 1000.0, 700.0


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    @property
    def area(self) -> float:
        return self.w * self.h

    def overlaps(self, other: Rect) -> bool:
        return not (
            self.x + self.w <= other.x
            or other.x + other.w <= self.x
            or self.y + self.h <= other.y
            or other.y + other.h <= self.y
        )


# ---------------------------------------------------------------------------
# Deterministic RNG (reproducible layouts from a seed)
# ---------------------------------------------------------------------------


class RNG:
    """Tiny LCG — reproducible candidates from a seed."""

    def __init__(self, seed: int):
        self.state = seed & 0xFFFFFFFF

    def random(self) -> float:
        self.state = (1103515245 * self.state + 12345) & 0x7FFFFFFF
        return self.state / 0x7FFFFFFF


# ---------------------------------------------------------------------------
# Generators — propose candidate spatial arrangements
# ---------------------------------------------------------------------------


def _treemap(importance: list[float], rng: RNG) -> list[Rect]:
    """Recursive bisection: area ∝ importance, order shuffled by seed."""
    order = list(range(len(importance)))
    for i in range(len(order) - 1, 0, -1):
        j = int(rng.random() * (i + 1))
        order[i], order[j] = order[j], order[i]
    out = [None] * len(importance)  # type: list[Rect | None]

    def split(rect: Rect, idxs: list[int]) -> None:
        if len(idxs) == 1:
            out[idxs[0]] = rect
            return
        total = sum(importance[k] for k in idxs)
        acc, cut = 0.0, len(idxs) - 1
        for i, k in enumerate(idxs):
            acc += importance[k]
            if acc >= total / 2:
                cut = i + 1
                break
        cut = max(1, min(cut, len(idxs) - 1))
        left, right = idxs[:cut], idxs[cut:]
        left_w = max(0.05, min(0.95, sum(importance[k] for k in left) / total))
        if rect.w >= rect.h:
            w1 = rect.w * left_w
            split(Rect(rect.x, rect.y, w1, rect.h), left)
            split(Rect(rect.x + w1, rect.y, rect.w - w1, rect.h), right)
        else:
            h1 = rect.h * left_w
            split(Rect(rect.x, rect.y, rect.w, h1), left)
            split(Rect(rect.x, rect.y + h1, rect.w, rect.h - h1), right)

    split(Rect(0, 0, CANVAS_W, CANVAS_H), order)
    return [r for r in out if r is not None]  # type: ignore[return-value]


def _grid(importance: list[float], rng: RNG) -> list[Rect]:
    n = len(importance)
    cols = max(1, round(math.sqrt(n)))
    rows = math.ceil(n / cols)
    cw, ch = CANVAS_W / cols, CANVAS_H / rows
    rects = []
    for i in range(n):
        row, col = divmod(i, cols)
        span = 2 if importance[i] > 1.5 / n and col + 1 < cols else 1
        rects.append(Rect(col * cw + 4, row * ch + 4, cw * span - 8, ch - 8))
    return rects


def _golden(importance: list[float], rng: RNG) -> list[Rect]:
    phi = (1 + math.sqrt(5)) / 2
    x, y = 0.0, 0.0
    rects = []
    for imp in sorted(importance, reverse=True):
        area = imp * CANVAS_W * CANVAS_H * 0.9
        w = math.sqrt(area * phi)
        h = area / w
        if x + w > CANVAS_W:
            x, y = 0.0, y + h
        rects.append(Rect(x, y, w - 6, h - 6))
        x += w
    return rects


def _radial(importance: list[float], rng: RNG) -> list[Rect]:
    cx, cy = CANVAS_W / 2, CANVAS_H / 2
    rects = []
    for i, imp in enumerate(sorted(importance, reverse=True)):
        w = h = math.sqrt(imp * CANVAS_W * CANVAS_H * 0.8)
        if i == 0:
            x, y = cx - w / 2, cy - h / 2
        else:
            angle = i * 2.399963  # golden angle
            radius = 60 + i * 40
            x = cx + math.cos(angle) * radius - w / 2
            y = cy + math.sin(angle) * radius - h / 2
        rects.append(Rect(x, y, w, h))
    return rects


GENERATORS: dict[str, Callable[[list[float], RNG], list[Rect]]] = {
    "treemap": _treemap,
    "grid": _grid,
    "golden": _golden,
    "radial": _radial,
}

# ---------------------------------------------------------------------------
# Constraints — score an arrangement 0..1 (1 = perfectly satisfied)
# ---------------------------------------------------------------------------


def c_balance(rects: list[Rect]) -> float:
    mass = sum(r.area for r in rects) or 1.0
    com_x = sum(r.cx * r.area for r in rects) / mass
    com_y = sum(r.cy * r.area for r in rects) / mass
    dx = (com_x - CANVAS_W / 2) / (CANVAS_W / 2)
    dy = (com_y - CANVAS_H / 2) / (CANVAS_H / 2)
    return max(0.0, 1.0 - math.sqrt(dx * dx + dy * dy))


def c_density(rects: list[Rect], target: float = 0.6) -> float:
    ratio = sum(r.area for r in rects) / (CANVAS_W * CANVAS_H)
    return max(0.0, 1.0 - abs(ratio - target) / max(target, 1 - target))


def c_whitespace(rects: list[Rect]) -> float:
    penalty = sum(
        0.3
        for i, a in enumerate(rects)
        for b in rects[i + 1 :]
        if a.overlaps(b)
    )
    return max(0.0, 1.0 - penalty)


def c_rhythm(rects: list[Rect]) -> float:
    if len(rects) < 2:
        return 1.0
    xs = sorted({r.x for r in rects} | {r.x + r.w for r in rects})
    if len(xs) < 2:
        return 1.0
    gaps = [xs[i + 1] - xs[i] for i in range(len(xs) - 1)]
    mean = sum(gaps) / len(gaps) or 1.0
    var = sum((g - mean) ** 2 for g in gaps) / len(gaps)
    return max(0.0, 1.0 - math.sqrt(var) / mean)


def c_proportion(rects: list[Rect]) -> float:
    if not rects:
        return 0.0
    score = 0.0
    for r in rects:
        ratio = max(r.w, r.h) / (min(r.w, r.h) or 1)
        score += min(1.0, max(0.0, 1.0 - (ratio - 1.618) / 4))
    return score / len(rects)


CONSTRAINTS: dict[str, Callable[[list[Rect]], float]] = {
    "balance": c_balance,
    "density": c_density,
    "whitespace": c_whitespace,
    "rhythm": c_rhythm,
    "proportion": c_proportion,
}

# ---------------------------------------------------------------------------
# Engine — generate -> score -> select
# ---------------------------------------------------------------------------


@dataclass
class SpatialEngine:
    """Weights = the engine's taste.  Explore candidates, return the best."""

    weights: dict[str, float] = field(
        default_factory=lambda: {k: 1.0 for k in CONSTRAINTS}
    )
    restarts: int = 20

    def _score(self, rects: list[Rect]) -> tuple[float, dict[str, float]]:
        breakdown = {name: fn(rects) for name, fn in CONSTRAINTS.items()}
        denom = sum(self.weights.get(k, 0) for k in breakdown) or 1.0
        total = sum(self.weights.get(k, 0) * v for k, v in breakdown.items())
        return total / denom, breakdown

    def generate(
        self, importance: list[float], seed: int, strategy: str = "best"
    ) -> tuple[list[Rect], float, dict[str, float]]:
        strategies = [strategy] if strategy != "best" else list(GENERATORS)
        best_rects: list[Rect] = []
        best_score = -1.0
        best_breakdown: dict[str, float] = {}
        for r in range(self.restarts):
            rng = RNG(seed + r * 2654435761)
            gen = GENERATORS[strategies[r % len(strategies)]]
            rects = gen(list(importance), rng)
            sc, br = self._score(rects)
            if sc > best_score:
                best_score, best_rects, best_breakdown = sc, rects, br
        return best_rects, best_score, best_breakdown


# ---------------------------------------------------------------------------
# Block-kind -> importance + hue (semantic weight for spatial composition)
# ---------------------------------------------------------------------------

_KIND_IMPORTANCE = {
    "hero": 0.30, "cta": 0.18, "feature_card": 0.12, "pricing_tier": 0.12,
    "testimonial": 0.08, "stat": 0.10, "metric": 0.10, "chart": 0.10,
    "table": 0.10, "form": 0.10, "form_field": 0.06, "nav": 0.05, "footer": 0.04,
}
_KIND_HUE = {
    "hero": 210, "cta": 25, "feature_card": 140, "pricing_tier": 280,
    "testimonial": 50, "stat": 320, "metric": 180, "chart": 90,
    "table": 260, "form": 0, "form_field": 0, "nav": 0, "footer": 0,
}


def blocks_to_importance(blocks: list) -> tuple[list[float], list[float]]:
    """Map content blocks to (importance, hue) for spatial composition."""
    raw = [_KIND_IMPORTANCE.get(b.kind, 0.08) for b in blocks]
    hues = [_KIND_HUE.get(b.kind, 200) for b in blocks]
    total = sum(raw) or 1.0
    return [r / total for r in raw], hues


# ---------------------------------------------------------------------------
# Rendering seam — the ONLY place spatial logic touches Reflex.
# Returns precomputed style dicts so the render layer stays dumb (no Var
# arithmetic inside rx.foreach, which the compiler rejects).
# ---------------------------------------------------------------------------


def compute_placements(
    blocks: list, weights: dict[str, float], seed: int, strategy: str = "best",
) -> dict:
    """Pure function: blocks + taste -> positioned rects + score.

    Returns a dict the renderer consumes.  Kept separate from rendering so it
    is unit-testable and so state can hold plain data (no Var math in render).
    """
    importance, hues = blocks_to_importance(blocks)
    engine = SpatialEngine(weights=weights)
    rects, score, breakdown = engine.generate(importance, seed, strategy)
    placements = []
    for b, hue, rect in zip(blocks, hues, rects):
        placements.append(
            {
                "kind": b.kind,
                "label": _label_for(b),
                "hue": hue,
                "left": f"{rect.x / CANVAS_W * 100}%",
                "top": f"{rect.y / CANVAS_H * 100}%",
                "width": f"{rect.w / CANVAS_W * 100}%",
                "height": f"{rect.h / CANVAS_H * 100}%",
            }
        )
    return {
        "placements": placements,
        "score": round(score, 3),
        "breakdown": {k: round(v, 2) for k, v in breakdown.items()},
    }


def _label_for(b) -> str:
    """A short human label for a block (kind-specific headline field)."""
    for attr in ("title", "headline", "name", "label", "brand"):
        val = getattr(b, attr, None)
        if val:
            return str(val)
    return b.kind
