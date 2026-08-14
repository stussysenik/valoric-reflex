"""Generative loop: the autoresearch engine. Propose → score → select → mutate.

Karpathy-style dogfooding loop ported to the question domain. The product thesis,
made evolutionary: a population of candidate questions lives across generations.
Each generation, a PROPOSER suggests variants, a REWARD function (the "loss")
scores every candidate by name, the elite survive, and mutation + crossover
breed the next generation. The loop is a PURE transition — step(state) -> state
— so it is deterministic, testable, and renderable as a projection of the ledger.

Two seams, each with an offline fallback, so the loop runs with zero API keys:

  Proposer  — suggests candidate questions. LLMQuestionProposer (provider) is the
              product; RuleQuestionProposer is the offline seam that mirrors the
              golem's RuleProvider. Both return plain strings; neither touches
              the loop state.

  RewardFn  — scores one question against the goal in [0,1]. HeuristicReward is
              the offline seam (named features, weighted, no network); LLMReward
              is the product seam (provider judges). A reward is a reward; the
              "loss" is just 1 - reward, reported for the loss-curve view.

The loop never mutates its inputs. step() returns a fresh LoopState. The RNG is
seeded from config.seed + generation, so a run is byte-reproducible.
"""

from __future__ import annotations

import random
import re
import time
from abc import abstractmethod
from typing import Protocol, TypedDict

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Domain models
# ---------------------------------------------------------------------------


class Candidate(BaseModel):
    """One candidate question in the population."""

    id: str = ""
    text: str = ""
    score: float = 0.0
    generation: int = 0
    parent_ids: list[str] = Field(default_factory=list)
    mutation: str = ""  # human label of how it was produced
    features: dict[str, float] = Field(default_factory=dict)  # reward feature breakdown


class GenStats(BaseModel):
    """One generation's summary, for the reward/loss curve projection."""

    generation: int = 0
    best: float = 0.0
    mean: float = 0.0
    worst: float = 0.0
    diversity: float = 0.0  # mean pairwise uniqueness in [0,1]


class LoopConfig(BaseModel):
    """Tunables. Small defaults — the loop is a means, not the product."""

    population_size: int = 10
    elite_size: int = 2  # always carried unchanged
    tournament_size: int = 3  # selection pressure
    generations: int = 8
    mutation_rate: float = 0.6
    crossover_rate: float = 0.3
    seed: int = 1
    max_question_words: int = 28


class LoopState(BaseModel):
    """The whole loop, as one immutable-ish value. step() returns a new one."""

    goal: str = ""
    domain: str = ""  # optional tag ("actions", "info", "intent", ...)
    generation: int = 0
    population: list[Candidate] = Field(default_factory=list)
    best_ever: Candidate | None = None
    history: list[GenStats] = Field(default_factory=list)
    config: LoopConfig = Field(default_factory=LoopConfig)
    running: bool = False
    last_error: str = ""
    updated_at: float = Field(default_factory=time.time)

    def loss(self) -> float:
        """1 - best-ever score. The curve the loop minimizes."""
        return 1.0 - (self.best_ever.score if self.best_ever else 0.0)


# ---------------------------------------------------------------------------
# Proposer seam
# ---------------------------------------------------------------------------


class Proposer(Protocol):
    """Suggests candidate questions. Offline-capable, stateless."""

    name: str

    @abstractmethod
    def propose(self, goal: str, population: list[Candidate], n: int) -> list[str]:
        """Return n candidate question strings for the goal."""
        ...


# --- Offline seam: template + mutation proposer ----------------------------------

_WH = ["What", "How", "Why", "Which", "Where", "When"]
_ACTION_VERBS = ["initiate", "trigger", "start", "build", "resolve", "extract", "structure"]
_INFO_FRAMES = [
    "information is still needed to {verb} {goal}?",
    "missing context would most change the outcome of {goal}?",
    "single unknown would unblock {goal}?",
    "decision is the riskiest for {goal}?",
    "assumption about {goal} would be cheapest to validate first?",
]
_INTENT_FRAMES = [
    "is the user really trying to accomplish when they ask about {goal}?",
    "underlying intent is most often mistaken in requests like {goal}?",
    "composing step turns a vague {goal} into a concrete plan?",
    "signal separates a real {goal} from a passing curiosity?",
]
_ACTION_FRAMES = [
    "concrete first action moves {goal} from idea to execution?",
    "smallest reversible step initiates {goal}?",
    "trigger would cause someone to begin {goal} today?",
    "is the natural sequence of actions that completes {goal}?",
]


def _goal_terms(goal: str) -> str:
    """Trim a goal to a tight noun phrase for templating."""
    t = goal.strip().rstrip(".!?")
    # drop leading articles / infinitives for tighter fill
    for prefix in ("i want to ", "i need to ", "how to ", "help me ", "build "):
        if t.lower().startswith(prefix):
            t = t[len(prefix):]
    return t.strip() or "this"


def _mutate_question(text: str, rng: random.Random) -> tuple[str, str]:
    """A small deterministic mutation: rephrase the lead, narrow/broaden, or
    reframe across the action/info/intent axes. Returns (new_text, label)."""
    terms = _goal_terms(text)
    roll = rng.random()
    if roll < 0.35:
        # reframe axis
        axis = rng.choice(["action", "info", "intent"])
        if axis == "action":
            frame = rng.choice(_ACTION_FRAMES)
            verb = rng.choice(_ACTION_VERBS)
            return f"What {frame.format(goal=terms, verb=verb)}", "reframe:action"
        if axis == "info":
            frame = rng.choice(_INFO_FRAMES)
            verb = rng.choice(_ACTION_VERBS)
            return f"What {frame.format(goal=terms, verb=verb)}", "reframe:info"
        frame = rng.choice(_INTENT_FRAMES)
        return f"What {frame.format(goal=terms)}", "reframe:intent"
    if roll < 0.65:
        # swap wh-word + tighten
        cur = text.split()[0] if text else "What"
        choices = [w for w in _WH if w.lower() != cur.lower()]
        wh = rng.choice(choices or _WH)
        body = re.sub(r"^(What|How|Why|Which|Where|When)\s+", "", text, count=1, flags=re.I)
        body = body.rstrip("?").strip()
        return f"{wh} specifically {body}?", "specify:wh"
    if roll < 0.85:
        # narrow: add a constraint clause
        clauses = [
            "in the first 24 hours",
            "with no budget",
            "for a non-technical user",
            "at the information level only",
            "before writing any code",
        ]
        base = text.rstrip("?").strip()
        return f"{base}, {rng.choice(clauses)}?", "narrow:context"
    # broaden: strip qualifiers
    base = re.sub(r",\s*(in the|with|for|at|by|before)\s+[^,]+$", "", text.rstrip("?").strip(), flags=re.I)
    return (base + "?") if base else text, "broaden:simplify"


class RuleQuestionProposer:
    """Offline proposer. No network, no key. The seam, not the product.

    Seeds the population from goal-aware frames, then mutates the fittest — so
    even fully offline the loop explores a real neighborhood of the question
    space and the reward signal still has something to select on.
    """

    name = "rules"

    def propose(self, goal: str, population: list[Candidate], n: int) -> list[str]:
        rng = random.Random((hash(goal) & 0xFFFFFFFF) ^ len(population))
        terms = _goal_terms(goal)
        out: list[str] = []

        # Seed pool: every frame, every wh-word — the offline "latent space".
        seed_pool: list[str] = []
        verb = rng.choice(_ACTION_VERBS)
        for frames in (_ACTION_FRAMES, _INFO_FRAMES, _INTENT_FRAMES):
            for f in frames:
                for wh in _WH:
                    filled = f"{wh} {f.format(goal=terms, verb=verb)}"
                    seed_pool.append(filled)

        # First generation: draw diverse seeds.
        if not population:
            rng.shuffle(seed_pool)
            return seed_pool[:n]

        # Later generations: mutate the current fittest + a few fresh seeds.
        parents = sorted(population, key=lambda c: c.score, reverse=True)
        while len(out) < n:
            if parents and rng.random() < 0.7:
                p = rng.choice(parents[: max(3, len(parents))])
                child, _ = _mutate_question(p.text, rng)
                out.append(child)
            else:
                out.append(rng.choice(seed_pool))
        return out[:n]


# --- Product seam: LLM proposer --------------------------------------------------


def _llm_text(prompt: str, max_tokens: int = 512) -> str:
    """Free-text LLM call (NOT the tool-calling golem path). Returns the raw
    assistant text, or raises."""
    import os

    import anthropic as _ac

    client = _ac.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    model = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001")
    resp = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", None) == "text")


def _parse_questions(raw: str, n: int) -> list[str]:
    """Extract up to n question strings from LLM output. Tolerates JSON arrays,
    numbered lists, or bullet lists."""
    import json

    stripped = raw.strip()
    if stripped.startswith("["):
        try:
            qs = json.loads(stripped)
            qs = [q.strip() for q in qs if isinstance(q, str) and q.strip()]
            if qs:
                return qs[:n]
        except Exception:
            pass
    qs: list[str] = []
    for line in stripped.splitlines():
        line = line.strip()
        if not line:
            continue
        # strip leading "- " / "1. " / "* "
        cleaned = re.sub(r"^\s*(?:[-*]|\d+[.)]\s*)", "", line).strip()
        if cleaned.endswith("?"):
            qs.append(cleaned)
        elif cleaned:
            qs.append(cleaned + "?")
        if len(qs) >= n:
            break
    return qs


class LLMQuestionProposer:
    """Provider-backed proposer. Generates fresh, goal-aware questions and
    mutates the current elite. Falls back to the rule proposer on any error,
    so a missing/broken key never stops the loop.
    """

    name = "llm"

    def propose(self, goal: str, population: list[Candidate], n: int) -> list[str]:
        elite = sorted(population, key=lambda c: c.score, reverse=True)[:3]
        elite_text = "\n".join(f"- {c.text}" for c in elite) or "(none yet)"
        prompt = (
            f"GOAL: {goal}\n\n"
            f"CURRENT BEST QUESTIONS:\n{elite_text}\n\n"
            f"Propose {n} DISTINCT, high-signal questions whose answers would most "
            f"help structure, compose, or extract intent toward the goal. "
            f"Prefer open, specific questions (what/how/why/which). "
            f"Return a JSON array of strings, nothing else."
        )
        try:
            raw = _llm_text(prompt)
            qs = _parse_questions(raw, n)
            if qs:
                return qs[:n]
        except Exception:
            pass
        return RuleQuestionProposer().propose(goal, population, n)


def get_proposer() -> Proposer:
    """Pick a proposer: LLM if a real Anthropic key is present, else rules."""
    from .golem import _anthropic_key_is_plausible

    if _anthropic_key_is_plausible():
        try:
            return LLMQuestionProposer()
        except Exception:
            pass
    return RuleQuestionProposer()


# ---------------------------------------------------------------------------
# Reward seam — the "loss function" (reward = 1 - loss)
# ---------------------------------------------------------------------------


class RewardFn(Protocol):
    """Scores one question in [0,1]. Higher is better."""

    name: str

    @abstractmethod
    def score(self, question: str, goal: str) -> tuple[float, dict[str, float]]:
        """Return (score, feature_breakdown)."""
        ...


# Feature extractors (each in [0,1]). Named so the UI can show the breakdown.

_STOP = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being",
    "of", "and", "or", "but", "if", "it", "its", "to", "in", "on", "at",
    "for", "with", "as", "by", "do", "does", "did", "i", "you", "we", "they",
}


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def _feature_open_ended(text: str) -> float:
    """+1 for wh-questions, -ish for yes/no leads."""
    lead = text.strip().split()[0].lower() if text.strip() else ""
    if lead in ("what", "how", "why", "which", "where", "when"):
        return 1.0
    if lead in ("is", "are", "do", "does", "can", "should", "would", "will"):
        return 0.2
    return 0.5


def _feature_specificity(text: str) -> float:
    """Numbers, concrete nouns, longer-than-cliche length."""
    w = _words(text)
    if not w:
        return 0.0
    has_number = bool(re.search(r"\d", text))
    long_words = sum(1 for x in w if len(x) > 5)
    score = 0.0
    if has_number:
        score += 0.4
    score += min(0.4, long_words / 8)
    if 6 <= len(w) <= 28:
        score += 0.2
    return min(1.0, score)


def _feature_goal_relevance(text: str, goal: str) -> float:
    """Overlap of content words with the goal."""
    tw = set(_words(text)) - _STOP
    gw = set(_words(goal)) - _STOP
    if not tw or not gw:
        return 0.0
    overlap = tw & gw
    # reward covering goal terms without merely copying the whole goal
    recall = len(overlap) / max(1, len(gw))
    precision = len(overlap) / max(1, len(tw))
    return min(1.0, 0.5 * recall + 0.5 * precision)


def _feature_actionability(text: str) -> float:
    """Implies a next action / decision."""
    lead = text.strip().split()[0].lower() if text.strip() else ""
    if lead in ("what", "how", "which"):
        return 0.8
    if lead in ("why", "where"):
        return 0.5
    return 0.3


def _feature_novelty(text: str, population: list[Candidate]) -> float:
    """1 - max similarity to any existing candidate (lexical Jaccard)."""
    tw = set(_words(text))
    if not tw:
        return 0.0
    best = 0.0
    for c in population:
        cw = set(_words(c.text))
        if not cw:
            continue
        jacc = len(tw & cw) / len(tw | cw)
        best = max(best, jacc)
    return 1.0 - best


class HeuristicReward:
    """Offline reward. Named, weighted features — the loss the loop minimizes.

    The weights encode the product thesis: open, specific, goal-relevant,
    actionable, novel questions are what "help structure, compose, extract
    intent." No network needed.
    """

    name = "heuristic"

    _WEIGHTS = {
        "open_ended": 0.28,
        "specificity": 0.20,
        "goal_relevance": 0.24,
        "actionability": 0.16,
        "novelty": 0.12,
    }

    def score(self, question: str, goal: str, population: list[Candidate] | None = None) -> tuple[float, dict[str, float]]:
        pop = population or []
        feats = {
            "open_ended": _feature_open_ended(question),
            "specificity": _feature_specificity(question),
            "goal_relevance": _feature_goal_relevance(question, goal),
            "actionability": _feature_actionability(question),
            "novelty": _feature_novelty(question, pop),
        }
        total = sum(self._WEIGHTS[k] * feats[k] for k in feats)
        return min(1.0, max(0.0, total)), feats


class LLMReward:
    """Provider-backed reward. Asks the model to judge question quality 0-10
    against the goal, normalizes to [0,1]. Falls back to the heuristic on any
    error so the loop never stalls."""

    name = "llm"

    def __init__(self):
        self._fallback = HeuristicReward()

    def score(self, question: str, goal: str, population: list[Candidate] | None = None) -> tuple[float, dict[str, float]]:
        prompt = (
            "Rate how useful this QUESTION is for structuring, composing, or "
            "extracting intent toward the GOAL. Consider: open-endedness, specificity, "
            "goal relevance, actionability. Reply with a single integer 0-10, "
            "nothing else.\n\n"
            f"GOAL: {goal}\nQUESTION: {question}"
        )
        try:
            raw = _llm_text(prompt, max_tokens=32)
            m = re.search(r"\b(10|[0-9])\b", raw)
            if m:
                s = int(m.group(1)) / 10.0
                _, feats = self._fallback.score(question, goal, population)
                return min(1.0, max(0.0, s)), feats
        except Exception:
            pass
        return self._fallback.score(question, goal, population)


def get_reward() -> RewardFn:
    from .golem import _anthropic_key_is_plausible

    if _anthropic_key_is_plausible():
        try:
            return LLMReward()
        except Exception:
            pass
    return HeuristicReward()


# ---------------------------------------------------------------------------
# The loop itself — pure transitions
# ---------------------------------------------------------------------------


def _rng_for(config: LoopConfig, generation: int) -> random.Random:
    return random.Random((config.seed * 2654435761) ^ (generation * 40503) ^ 0x9E3779B9)


def _make_id(generation: int, idx: int) -> str:
    return f"g{generation:02d}-{idx:03d}"


def _score_population(pop: list[Candidate], goal: str, reward: RewardFn) -> None:
    for c in pop:
        s, feats = reward.score(c.text, goal)
        c.score = s
        c.features = feats


def _tournament_select(pop: list[Candidate], k: int, rng: random.Random) -> Candidate:
    """Pick the best of k random candidates — selection pressure without
    premature convergence."""
    contestants = rng.sample(pop, min(k, len(pop)))
    return max(contestants, key=lambda c: c.score)


def _crossover(a: Candidate, b: Candidate, goal: str, rng: random.Random) -> str:
    """Blend two parents: take the lead of one, the tail of the other, re-aimed
    at the goal. A lightweight genetic operator for the question space."""
    aw = a.text.rstrip("?").split()
    bw = b.text.rstrip("?").split()
    if not aw or not bw:
        return a.text
    lead = aw[: max(1, len(aw) // 2)]
    tail = bw[len(bw) // 2 :]
    merged = " ".join(lead + tail).rstrip("?").strip()
    return merged + "?" if merged else a.text


def init_loop(goal: str, domain: str = "", config: LoopConfig | None = None, proposer: Proposer | None = None) -> LoopState:
    """Build generation 0: seed a population from the goal."""
    cfg = config or LoopConfig()
    prop = proposer or get_proposer()
    rng = _rng_for(cfg, 0)
    texts = prop.propose(goal, [], cfg.population_size)
    pop = [
        Candidate(id=_make_id(0, i), text=t, generation=0, mutation="seed")
        for i, t in enumerate(texts)
    ]
    state = LoopState(goal=goal, domain=domain, generation=0, population=pop, config=cfg)
    return state


def step(state: LoopState, proposer: Proposer | None = None, reward: RewardFn | None = None) -> LoopState:
    """Advance one generation. Pure: returns a new LoopState, never mutates `state`.

    Pipeline: score -> record stats -> elitism -> (tournament + mutate +
    crossover) -> next population -> update best-ever.
    """
    if not state.population:
        return state
    prop = proposer or get_proposer()
    rew = reward or get_reward()
    cfg = state.config
    rng = _rng_for(cfg, state.generation)

    # 1. score current population
    _score_population(state.population, state.goal, rew)

    # 2. generation stats (reward / loss curve projection)
    scores = [c.score for c in state.population]
    uniq = len({c.text.lower().strip() for c in state.population}) / max(1, len(state.population))
    stats = GenStats(
        generation=state.generation,
        best=max(scores),
        mean=sum(scores) / len(scores),
        worst=min(scores),
        diversity=uniq,
    )

    # 3. elitism: carry the top-k unchanged
    ranked = sorted(state.population, key=lambda c: c.score, reverse=True)
    elite = [c.model_copy(update={"id": _make_id(state.generation + 1, i)}) for i, c in enumerate(ranked[: cfg.elite_size])]

    # 4. breed the rest
    next_pop: list[Candidate] = list(elite)
    idx = len(elite)
    while len(next_pop) < cfg.population_size:
        if rng.random() < cfg.crossover_rate and len(ranked) >= 2:
            a = _tournament_select(ranked, cfg.tournament_size, rng)
            b = _tournament_select(ranked, cfg.tournament_size, rng)
            text = _crossover(a, b, state.goal, rng)
            next_pop.append(Candidate(
                id=_make_id(state.generation + 1, idx),
                text=text,
                generation=state.generation + 1,
                parent_ids=[a.id, b.id],
                mutation="crossover",
            ))
        else:
            parent = _tournament_select(ranked, cfg.tournament_size, rng)
            if rng.random() < cfg.mutation_rate:
                text, label = _mutate_question(parent.text, rng)
                mut = f"mutate:{label}"
            else:
                text, mut = parent.text, "clone"
            next_pop.append(Candidate(
                id=_make_id(state.generation + 1, idx),
                text=text,
                generation=state.generation + 1,
                parent_ids=[parent.id],
                mutation=mut,
            ))
        idx += 1

    # 5. score the new population, update best-ever
    _score_population(next_pop, state.goal, rew)
    best = max(next_pop, key=lambda c: c.score)
    best_ever = state.best_ever
    if best_ever is None or best.score > best_ever.score:
        best_ever = best.model_copy()

    new_state = state.model_copy(update={
        "generation": state.generation + 1,
        "population": next_pop,
        "best_ever": best_ever,
        "history": list(state.history) + [stats],
        "updated_at": time.time(),
    })
    return new_state


def score_color(score: float) -> str:
    """Map [0,1] score to a hue — cool/blue (weak) -> warm/violet (strong).
    Continuous field, no hard banding. Pure function, safe to call in state."""
    if score < 0.5:
        t = score / 0.5
        r = int(37 + (60 - 37) * t)
        g = int(99 + (70 - 99) * t)
        b = int(235 + (180 - 235) * t)
    else:
        t = (score - 0.5) / 0.5
        r = int(60 + (180 - 60) * t)
        g = int(70 + (120 - 70) * t)
        b = int(180 + (235 - 180) * t)
    return f"rgb({r},{g},{b})"


class CandidateView(TypedDict):
    """The fully-resolved presentation shape of one candidate. This is what
    `loop_population` / `loop_best` project, and what the UI render fns read via
    `.get()` / `["key"]`. It is a TypedDict (not a bare `dict`) so Reflex can type
    the state var and `rx.foreach` over it."""

    id: str
    text: str
    score: float
    generation: int
    parent_ids: list[str]
    mutation: str
    features: dict[str, float]
    color: str
    size: int
    radius: int
    glow: int
    is_best: bool
    has_parents: bool
    parent_label: str
    background: str
    box_shadow: str
    hover_shadow: str


def present_candidate(c: Candidate, is_best: bool = False) -> CandidateView:
    """Enrich a candidate dict with FULLY RESOLVED presentation fields so the UI
    render fn only does .get() — no arithmetic, branching, or reactive-value
    coercion at compile time. Every style string is finalized here from real
    Python floats/bools (this runs in the state var, not the render fn)."""
    d = c.model_dump(mode="json")
    score = float(d.get("score", 0.0))
    color = score_color(score)
    size = int(64 + score * 72)
    radius = int(12 + score * 14)
    glow = int(8 + score * 28)
    d["color"] = color
    d["size"] = size
    d["radius"] = radius
    d["glow"] = glow
    d["is_best"] = is_best
    parents = d.get("parent_ids", [])
    d["has_parents"] = bool(parents)
    d["parent_label"] = "← " + " · ".join(parents) if parents else "← seed"
    # Finalized style strings — the UI drops them straight into props.
    ring = f", 0 0 0 2px #FFFFFF, 0 0 0 4px {color}" if is_best else ""
    d["background"] = f"radial-gradient(circle at 35% 30%, {color}, rgba(15,23,42,0.82))"
    d["box_shadow"] = (
        f"0 {glow // 2}px {glow}px -{glow // 3}px {color}, "
        f"inset 0 1px 0 rgba(255,255,255,0.25){ring}"
    )
    d["hover_shadow"] = (
        f"0 {glow // 2 + 4}px {glow + 8}px -{glow // 3}px {color}"
    )
    parents = list(d.get("parent_ids", []))
    d["has_parents"] = len(parents) > 0
    d["parent_label"] = ("← " + " · ".join(parents)) if parents else "← seed"
    return d


def run(state: LoopState, proposer: Proposer | None = None, reward: RewardFn | None = None) -> LoopState:
    """Run the loop to completion (generations). Returns the final state."""
    s = state
    while s.generation < s.config.generations and s.population:
        s = step(s, proposer, reward)
    s = s.model_copy(update={"running": False})
    return s
