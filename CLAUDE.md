@AGENTS.md

# Valoric Workbench — project notes

A FlutterFlow-style visual builder (the "VM" / visual manager) for the
Valoric document IR. One typed document, every surface a projection of it.

## Navigation spine (confirmed)

Three modes switch the **center canvas**; a **bottom bar** is always visible.

| Mode      | Center canvas                              | Icon            |
|-----------|--------------------------------------------|-----------------|
| Design    | Visual canvas — live device-frame preview  | `paintbrush`    |
| Document  | Structural "back door" — IR tree, layers   | `folder_tree`   |
| Content   | Text-first list — double-tap any row to edit its text | `text_cursor_input` |

**Bottom bar** (always visible, below the preview):
- Toggleable history strip (ledger of accepted events).
- **Diff strip** — when the golem has proposed typed edits, they surface here
  as a one-line summary with explicit **Accept / Reject**. Nothing is applied
  until accepted. This is where generation + diffing is *showcased*.
- **Prompt input** (primary action) — describe the change; the golem proposes
  typed edits through the grammar gate.

Layout: left **Layers** (240px) | center canvas (fluid) | right **Inspector**
(260px), with the bottom bar spanning full width. Match the FlutterFlow
reference screenshot (`~/Downloads/SCR-20260812-ublj.png`).

## Editing surfaces (text is first-class)

Every textual change is a typed event through the grammar gate. Three ways in:

1. **Content mode** — double-tap a row → inline edit → the edit dispatches a
   typed `Set` event for the right field (`text` / `label` / `title` / `brand`).
2. **Inspector** — edit a selected node's props; each field is a typed setter.
3. **Prompt** — natural language → golem proposes typed edits → diff strip →
   Accept/Reject.

## Canvas interaction (composing)

The live canvas (`_live_canvas` → `_live_row`) renders the document inside a
device frame. Each rendered element is wrapped (`_selectable_row`) so **tapping
it selects it** — accent left-border + surface-2 fill — which populates the
inspector. That tap-to-select is the "composing" gesture. Elements are added
from the Layers panel's "Add Component" grid (`add_node`).

## Architecture

- Engine: typed Event ledger → grammar gate (`validate_event`) → `fold(Log)` →
  `Document` → projections (`UI = f(state)`).
- `EditorState` owns the ledger; `Doc` is a derived fold. State precomputes
  plain-value rows (`live_rows`, `layer_rows`, `content_rows`) so render fns
  only `.get()` + `rx.cond` / `rx.foreach` — **no Python `if`/`or`/arithmetic
  on reactive Vars at compile time** (Reflex limitation → `VarTypeError`).
- Node model: discriminated union on `kind`; flat node map keyed by `NodeId`.

## Design rules

- Minimalist essentialist monochrome (like `~/Desktop/valoric`). Apple UI
  language, 60/30/10, native/iOS feel on web.
- **Symbols must be real** — proper minus `-`, colon `:`, typographic quotes.
  No vibe-coded dots, no substitute glyphs. If a glyph isn't in the font, fix
  the source, don't swap in a lookalike.
- Verify icon tags against `reflex_components_lucide/icon.py`'s
  `LUCIDE_ICON_LIST` — invalid tags throw at compile time.

## Ports

Reflex adapts when 3000/3001/8000 are taken (currently frontend 3002, backend
8001). Build: `.venv/bin/reflex run`.
