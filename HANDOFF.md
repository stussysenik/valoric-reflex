# Valoric Reflex — Handoff

*2026-08-12 — built while s3nik was away. App compiles and runs clean.*

## Current state

The workbench app **runs end-to-end**:

- **Frontend** `http://localhost:3000` → 200, real Reflex SPA (client-hydrated).
- **Backend** `http://localhost:8000` → `/ping`→"pong", `/_health`→200, `/publish`→200.
- **Compile log clean** — no traceback, no page-evaluation error.
- **Engine tests** `tests/test_engine.py` + `tests/test_loop.py` → **39/39 pass**.

Start it: `.venv/bin/reflex run` (from repo root). It picks free ports; log goes to stdout.

## What's in this checkout

Valoric is a Karpathy-style **autoresearch dogfooding system**: a loss/reward
generative loop (propose → score → select → mutate → repeat) that evolves toward
the best questions to ask. One product, dual surface (hood open for researchers,
sealed for end users). Output = a full product ready to be packaged as boxed
software (the `/publish` endpoint downloads a `reflex export` frontend zip).

### The generative loop engine — `valoric_reflex/engine/`

- `loop.py` — pure transition `step(state) -> state`, seeded RNG (deterministic).
  `init_loop`, `step`, `run`. Two-seam: Proposer + RewardFn, each with an offline
  fallback (`RuleQuestionProposer` / `HeuristicReward`) selected when no API key.
- `present_candidate(c, is_best)` — enriches a candidate into the 17-key
  `CandidateView` TypedDict (color/size/glow/radius + finalized `background`,
  `box_shadow`, `hover_shadow`, `is_best`, `has_parents`, `parent_label`). ALL
  computation happens here on real Python floats/bools; the UI render fns only do
  `.get()`. This is the load-bearing Reflex pattern.
- `fold.py` — pure `fold(Log) -> Document`; `fold_from` incremental.
- `model.py`, `events.py` — Pydantic IR, typed event ledger, grammar gate.

### The UI surface — `valoric_reflex/ui.py`

- **Loop panel** (`loop_panel`): the headline feature. 5 full-viewport
  **scroll-snap** sections, each with a sticky header — Goal & Controls →
  Population (SDF geometric nodes, size & glow = score) → Best Spotlight → Loss
  Curve (inline SVG) → Lineage. Scroll switches views; headers stick.
- **Wound panel** (`wound_panel`): the investable thesis — incumbent (red, bills
  for every failure) vs. Valoric (green, failures refused by name so billed: 0).
- Plus: canvas, inspector, layers, logic, motion, code projection, history, agent
  chat, golem, Cmd-K kernel palette (54 commands), live counter (Pulse events).

### State — `valoric_reflex/state.py`

`EditorState(rx.State)` — the document, the ledger, and all the loop readouts.
Every loop var (`loop_population`, `loop_best`, `loop_best_features`,
`loop_loss_svg`, `loop_history`, `loop_generation`, `loop_loss`) precomputes in
`@rx.var` from real Python values; render does `.get()` + `rx.cond`/`rx.foreach`
only. Event handlers (`loop_init`/`loop_step`/`loop_run`/`loop_reset`) dispatch
to the pure engine.

## Two fixes made this session

1. **`valoric_reflex/valoric_reflex.py`** — the `/publish` endpoint.
   - `from fastapi.responses import FileResponse` → `from starlette.responses
     import FileResponse` (fastapi isn't a dep; FileResponse is starlette's).
   - `@app.api.get("/publish")` → `app._api.add_route("/publish", publish,
     methods=["GET"])` (`rx.App` has no public `api` in Reflex 0.9; the underlying
     Starlette app is `app._api`).

2. **Stale-worker trap** — a leftover granian worker from a prior session held
   port 8000 and served a 2h-old `ui.py`, so the page-evaluation kept failing on
   already-fixed code. Fix: `pkill -f granian` + clear `__pycache__`, then
   relaunch. If you see an error pointing at line numbers that don't match the
   current file, it's this — kill and rebuild.

## The Reflex pattern (don't unlearn this)

`rx.foreach`/`rx.cond` invoke their render fns at **compile time** with a
reactive var, not a real value. So render fns CANNOT do `if`/`or`/`not`/compare/
`len()`/arithmetic on a value from `.get()` or a state method. They may ONLY:
`.get()`/property access, `rx.cond`, `rx.foreach` over state-derived lists.
**Precompute everything in `@rx.var`.** Every compile error in this codebase has
been a violation of that rule; every fix moved the work into the state var.

## What's verified vs. not

- Verified: engine purity/determinism/elitism/selection (unit tests), the
  init→step→run→present→SVG path (scripted), `CandidateView` key alignment, clean
  compile, frontend 200 + backend health, `/publish` 200, **Socket.IO transport**
  (raw `ws://localhost:8000/_event` → `101 Switching Protocols` + real engine.io
  session handshake with sid — the frontend uses `transport: "websocket"`, not
  polling, so the earlier `400 "Invalid transport"` on `/socket.io` was a red
  herring from probing the wrong transport).
- The static HTML contains a `Connection Error: ` div, but that's the Radix
  toast placeholder (height:0, empty message) — pre-hydration boilerplate, not an
  active failure. The WS bridge is proven up to the handshake.
- **Browser render verified (200k-session follow-up, 2026-08-12):** screenshot +
  a11y-tree snapshot pass confirmed every surface paints:
  - **Loop mode** — all 5 snap views render (Goal & Controls, Population, Best
    Question, Loss Curve, Lineage) with honest empty states. Seeded Gen 0 → 10
    population questions painted; ran to GEN 8/8 with LOSS dropping 0.557→0.08;
    Best Question spotlight populated (score 0.92, feature breakdown); Loss Curve
    axis (gen 0→8) rendered; Lineage shows real breeding (mutate / crossover /
    clone). The generative loop is **end-to-end functional in-browser**.
  - **Wound mode** — incumbent-vs-Valoric split renders.
  - **Motion mode** (default) — Bézier engine, inspector (Axis/Gap/Items/Fill/
    Ink/Rule/Tint/Shadow/Measure/Align/Size/Family/Weight/Track/Pad/Radius/
    Motion), history ledger, golem chat, code projection (CARGO_P5 output).
  - Counter, inspector fields, layers panel, DS target switcher all present.
  - **Known divergence to resolve:** the UI currently uses a light paper/ink theme
    while `DESIGN.md` specifies dark-first tokens — a visual unification remains.

## Where to go next

Visual verification is complete; the remaining gap is a **finish pass** to the
stated "Steve Jobs / Ivan Zhao would both approve" bar. That means: unify the
visual design to the dark-first token system in `DESIGN.md`, tighten every surface
to "flavorless tools" (minimal chrome, tool-first), and confirm the single-IR-
document projection coherence (canvas/inspector/code/history/golem all reflect
one typed document). Then re-run the 39 tests + a screenshot regression to lock
it. The engine is proven; this is a design-polish + coherence pass, not new
architecture.
