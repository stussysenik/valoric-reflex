# Valoric Reflex

A Redis-shared ledger keeps every Reflex tab on the same folded state.

**Reviewed 2026-11-27** · 2026-08-12 → 2026-11-16 · 8 commits

- **What it is** — Python workbench with a layers canvas, inspector, history, chat panel, and brownfield import modal.
- **Focus** — Keeps concurrent edits convergent when several clients act on the same document at once.
- **Learning outcome** — Edit in one browser tab and read the same folded state, presence, and event history in another.
- **Innovation** — Events live in a Redis-shared ledger and broadcast over pub/sub, so convergence comes from folding one ordered log rather than swapping snapshots.
- **Build** — 96 days, 8 commits

## Screenshots / evidence

![Workbench canvas with layers, inspector, and history](.claude/screenshots/wb_gen.png)

Captured workbench surface: layer tree, desktop canvas, inspector, and history strip.

## Run

```bash
uv run reflex run
```

Open http://localhost:3000
