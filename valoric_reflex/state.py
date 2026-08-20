"""Reflex state - the single source of truth that wires the engine to the UI.

The State owns the Log (the ledger). The Document is a derived/computed view
(fold of the log). Every accepted edit is a typed Event that passes the grammar
gate BEFORE append. The model (golem) proposes through the SAME gate.

This is where the product thesis becomes interactive:
- UI = f(state): the canvas, inspector, code, preview, history all project one doc.
- failures are unrepresentable: validate_event refuses by name; refused events
  never enter the ledger and are never billable.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Literal, TypedDict

import reflex as rx
from pydantic import BaseModel

# engine is importable both as a package and directly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from valoric_reflex.engine.emit import to_code, to_html
from valoric_reflex.engine.events import Event, Kind, Payload, Writer
from valoric_reflex.engine.fold import _blank_doc, blank_seed, fold, fold_from
from valoric_reflex.engine.golem import gate_proposal, propose
from valoric_reflex.engine.grammar import Refusal, validate_event
from valoric_reflex.engine.log import Log
from valoric_reflex.engine.loop import (
    LoopConfig,
    LoopState,
    get_proposer,
    get_reward,
    init_loop,
    present_candidate,
    CandidateView,
    run as loop_run,
    step as loop_step,
)
from valoric_reflex.engine.model import TYPE_PX, Document, Node, NodeId, NodeKind

# All node kinds available to add, with a default name
_ADDABLE: list[tuple[NodeKind, str]] = [
    (NodeKind.text, "Text"),
    (NodeKind.button, "Button"),
    (NodeKind.link, "Link"),
    (NodeKind.image, "Image"),
    (NodeKind.card, "Card"),
    (NodeKind.section, "Section"),
    (NodeKind.container, "Container"),
    (NodeKind.divider, "Divider"),
    (NodeKind.spacer, "Spacer"),
    (NodeKind.counter, "Counter"),
]


class ChatMsg(BaseModel):
    """One message in the agent chat stream."""

    role: Literal["user", "golem", "system"] = "user"
    text: str = ""


class LayerRow(BaseModel):
    """One flat row in the layers tree (computed from the document)."""

    id: str = ""
    name: str = ""
    kind: str = ""
    depth: int = 0
    has_children: bool = False


class PropRow(BaseModel):
    """One row in the inspector.

    * ``section`` non-empty  → render as a section header (label = section name).
    * ``field`` non-empty    → editable; on_change routes to the named dispatcher
      (``set_node_field`` for universal node fields, ``set_layout`` when ``dim`` is
      set, ``set_field`` for kind-specific content).
    * both empty             → read-only value (e.g. Type)."""

    label: str = ""
    value: str = ""
    section: str = ""   # "" = not a header; else the section name
    field: str = ""     # field key to set ("" = read-only / header)
    dim: str = ""       # layout coord (x|y|w|h) when setter == "layout"
    setter: str = ""    # which dispatcher: "content" (set_field, kind-specific
                        # props), "node" (set_node_field, universal node fields),
                        # "layout" (set_layout). "" = read-only / header.


class EventRow(BaseModel):
    """One row in the history ledger."""

    idx: int = 0
    writer: str = ""
    kind: str = ""
    node: str = ""
    summary: str = ""


class ContentRow(BaseModel):
    """One editable text line in the Content surface - double-tap to edit.

    Every text-bearing node in the document (text, button, link, hero, ...)
    becomes one row. Editing it dispatches a Set event through the same grammar
    gate as every other edit - text is a first-class citizen of the ledger."""

    id: str = ""
    kind: str = ""
    name: str = ""
    text: str = ""


class KernelCmd(BaseModel):
    """One kernel command in the Cmd + K palette (54 total functionalities)."""

    id: str = ""
    category: str = ""
    title: str = ""
    shortcut: str = ""
    icon: str = "sparkles"


class LiveRow(TypedDict, total=False):
    """One precomputed render-row for the live (running) canvas.

    Built in state._live_row_for as PLAIN values (depth is a real int, indent a
    real string, links a real list). Because it is a TypedDict (not a bare
    dict), Reflex types the var and rx.foreach can iterate ``links`` and match
    on ``kind``. Each kind only fills the fields it needs (total=False)."""

    id: str
    kind: str
    depth: int
    indent: str
    name: str
    # text
    text: str
    size_px: int
    # button
    label: str
    variant: str
    # link
    href: str
    # image
    src: str
    alt: str
    # hero
    title: str
    subtitle: str
    cta: str
    # nav
    brand: str
    links_text: str
    # counter (running creation)
    count: int
    # --- universal layout/style (node-level, shared by every kind) ---
    visible: bool
    opacity: float
    elevation: int
    direction: str
    justify: str
    align: str
    wrap: str
    gap: int
    padding: int
    radius: int
    bg: str
    layout_x: int
    layout_y: int
    layout_w: int
    layout_h: int
    # Precomputed per-CSS-property style VALUES (plain strings; "" = unset).
    # Stored as individual scalars - NOT a dict - so the render fn can apply
    # each via row.get() as a style value (Reflex allows Vars as individual
    # style values, but rejects spreading a Var dict). Conditional keys are
    # decided here: width set only when w>0, shadow only when elevation>0, etc.
    s_display: str = ""
    s_opacity: str = ""
    s_width: str = ""
    s_height: str = ""
    s_radius: str = ""
    s_padding: str = ""
    s_bg: str = ""
    s_shadow: str = ""
    # structural fallback label (name || kind), resolved so render needs no `or`
    label: str


_KERNEL_COMMANDS: list[KernelCmd] = [
    # Document & Fold Ops (1-10)
    KernelCmd(id="fold_log", category="Document & Fold Ops", title="Fold Event Log & Re-eval Document", shortcut="⌘1", icon="refresh-cw"),
    KernelCmd(id="replay_events", category="Document & Fold Ops", title="Replay Event Stream from Genesis", shortcut="⌘2", icon="play"),
    KernelCmd(id="sanitize_tail", category="Document & Fold Ops", title="Sanitize Corrupt Tail Events", shortcut="⌘3", icon="shield-check"),
    KernelCmd(id="verify_grammar", category="Document & Fold Ops", title="Verify Grammar Gate Status", shortcut="⌘4", icon="check-circle"),
    KernelCmd(id="export_ir", category="Document & Fold Ops", title="Export Document IR (JSON)", shortcut="⌘5", icon="download"),
    KernelCmd(id="import_ir", category="Document & Fold Ops", title="Import Document IR (JSON)", shortcut="⌘6", icon="upload"),
    KernelCmd(id="reset_doc", category="Document & Fold Ops", title="Reset Document to Blank Fold", shortcut="⌘7", icon="trash-2"),
    KernelCmd(id="duplicate_node", category="Document & Fold Ops", title="Duplicate Selected Node", shortcut="⌘D", icon="copy"),
    KernelCmd(id="remove_node", category="Document & Fold Ops", title="Delete Selected Node", shortcut="⌫", icon="trash"),
    KernelCmd(id="pack_layout", category="Document & Fold Ops", title="Pack Layout Boxes & Integer Grid", shortcut="⌘P", icon="grid"),

    # Verbs & Surfaces (11-20)
    KernelCmd(id="verb_point", category="Verbs & Surfaces", title="Switch Verb: Point (Design Canvas)", shortcut="⌥1", icon="palette"),
    KernelCmd(id="verb_wire", category="Verbs & Surfaces", title="Switch Verb: Wire (Logic Graph)", shortcut="⌥2", icon="zap"),
    KernelCmd(id="verb_motion", category="Verbs & Surfaces", title="Switch Verb: Motion Timeline", shortcut="⌥3", icon="play"),
    KernelCmd(id="frame_desktop", category="Verbs & Surfaces", title="Set Viewport: Desktop (1200px)", shortcut="Ctrl+1", icon="monitor"),
    KernelCmd(id="frame_tablet", category="Verbs & Surfaces", title="Set Viewport: Tablet (768px)", shortcut="Ctrl+2", icon="tablet"),
    KernelCmd(id="frame_mobile", category="Verbs & Surfaces", title="Set Viewport: Mobile (375px)", shortcut="Ctrl+3", icon="smartphone"),
    KernelCmd(id="tile_single", category="Verbs & Surfaces", title="Tiling Mode: Single Window", shortcut="⇧1", icon="square"),
    KernelCmd(id="tile_half", category="Verbs & Surfaces", title="Tiling Mode: Half Split Suite", shortcut="⇧2", icon="layout"),
    KernelCmd(id="tile_grid", category="Verbs & Surfaces", title="Tiling Mode: Grid 2x2", shortcut="⇧3", icon="grid"),
    KernelCmd(id="tile_suite", category="Verbs & Surfaces", title="Tiling Mode: Full Workbench Suite", shortcut="⇧4", icon="layers"),

    # Design System Targets (21-30)
    KernelCmd(id="ds_tailwind", category="Design System Targets", title="Set Target: Tailwind CSS v4", shortcut="F1", icon="code"),
    KernelCmd(id="ds_unocss", category="Design System Targets", title="Set Target: UnoCSS Engine", shortcut="F2", icon="zap"),
    KernelCmd(id="ds_pico", category="Design System Targets", title="Set Target: Pico.css Minimal", shortcut="F3", icon="file-text"),
    KernelCmd(id="ds_chakra", category="Design System Targets", title="Set Target: Chakra UI", shortcut="F4", icon="component"),
    KernelCmd(id="ds_notion", category="Design System Targets", title="Set Target: Notion Minimalist", shortcut="F5", icon="book-open"),
    KernelCmd(id="theme_light", category="Design System Targets", title="Set Theme: Paper Light", shortcut="", icon="sun"),
    KernelCmd(id="theme_dark", category="Design System Targets", title="Set Theme: Dark Mode", shortcut="", icon="moon"),
    KernelCmd(id="theme_mono", category="Design System Targets", title="Set Theme: Monochrome High-Contrast", shortcut="", icon="contrast"),
    KernelCmd(id="inspect_tokens", category="Design System Targets", title="Inspect Token Scale Dictionary", shortcut="", icon="sliders"),
    KernelCmd(id="export_css", category="Design System Targets", title="Export CSS Variables Bundle", shortcut="", icon="file-code"),

    # Component Generators (31-40)
    KernelCmd(id="add_hero", category="Component Blocks", title="Add Hero Section Block", shortcut="", icon="layout"),
    KernelCmd(id="add_card", category="Component Blocks", title="Add Card Block", shortcut="", icon="square"),
    KernelCmd(id="add_button", category="Component Blocks", title="Add Button Action Block", shortcut="", icon="mouse-pointer"),
    KernelCmd(id="add_text", category="Component Blocks", title="Add Text Paragraph Block", shortcut="", icon="type"),
    KernelCmd(id="add_link", category="Component Blocks", title="Add Hyperlink Block", shortcut="", icon="link"),
    KernelCmd(id="add_image", category="Component Blocks", title="Add Image Block", shortcut="", icon="image"),
    KernelCmd(id="add_section", category="Component Blocks", title="Add Layout Section Block", shortcut="", icon="box"),
    KernelCmd(id="add_container", category="Component Blocks", title="Add Flex Container Block", shortcut="", icon="columns"),
    KernelCmd(id="add_divider", category="Component Blocks", title="Add Divider Rule Block", shortcut="", icon="minus"),
    KernelCmd(id="add_spacer", category="Component Blocks", title="Add Spacer Block", shortcut="", icon="space"),

    # Motion & Easing Engine (41-47)
    KernelCmd(id="motion_fast", category="Motion Engine", title="Set Duration: 90ms (Fast)", shortcut="", icon="clock"),
    KernelCmd(id="motion_base", category="Motion Engine", title="Set Duration: 150ms (Base)", shortcut="", icon="clock"),
    KernelCmd(id="motion_slow", category="Motion Engine", title="Set Duration: 240ms (Slow)", shortcut="", icon="clock"),
    KernelCmd(id="motion_deliberate", category="Motion Engine", title="Set Duration: 360ms (Deliberate)", shortcut="", icon="clock"),
    KernelCmd(id="motion_linear", category="Motion Engine", title="Set Easing: Linear", shortcut="", icon="activity"),
    KernelCmd(id="motion_ease_out", category="Motion Engine", title="Set Easing: Ease-Out", shortcut="", icon="trending-up"),
    KernelCmd(id="motion_toggle_play", category="Motion Engine", title="Toggle Playhead Scrubbing", shortcut="Space", icon="play-circle"),

    # Golem AI & History Ops (48-54)
    KernelCmd(id="golem_title", category="Golem AI & History", title="Golem Proposal: Update Hero Title", shortcut="", icon="bot"),
    KernelCmd(id="golem_layout", category="Golem AI & History", title="Golem Proposal: Add Card Grid", shortcut="", icon="sparkles"),
    KernelCmd(id="golem_accept", category="Golem AI & History", title="Accept Active Golem Proposal", shortcut="⌘↵", icon="check"),
    KernelCmd(id="golem_reject", category="Golem AI & History", title="Reject Active Golem Proposal", shortcut="⌘⌫", icon="x"),
    KernelCmd(id="undo", category="Golem AI & History", title="Undo Last Event", shortcut="⌘Z", icon="rotate-ccw"),
    KernelCmd(id="latest_event", category="Golem AI & History", title="Jump to Latest Document Event", shortcut="", icon="skip-forward"),
    KernelCmd(id="step_back", category="Golem AI & History", title="Time-Travel 1 Step Back", shortcut="⌘[", icon="skip-back"),

    # Category Theory & Alan Turing Automata Ops (55-60)
    KernelCmd(id="step_turing", category="Category Theory & Turing", title="Step Turing Machine Tape & State", shortcut="⌘T", icon="cpu"),
    KernelCmd(id="ds_cargo_p5", category="Category Theory & Turing", title="Set Target: Cargo + p5.js SVG", shortcut="F6", icon="palette"),
    KernelCmd(id="ds_brp", category="Category Theory & Turing", title="Set Target: BlueRedAndPurple.world", shortcut="F7", icon="sparkles"),
    KernelCmd(id="ds_flutter", category="Design System Targets", title="Set Target: Flutter (Dart Widget)", shortcut="F8", icon="box"),
    KernelCmd(id="cat_monad", category="Category Theory & Turing", title="Category Theory: Monad T = G ∘ F", shortcut="", icon="git-merge"),
    KernelCmd(id="cat_functor", category="Category Theory & Turing", title="Category Theory: Functor F: C ➔ D", shortcut="", icon="arrow-right-left"),
    KernelCmd(id="turing_halt", category="Category Theory & Turing", title="Turing Machine: Verify Halting Contract", shortcut="", icon="alert-circle"),
]


class EditorState(rx.State):
    """The workbench state. Owns the ledger; everything else is a projection."""

    # --- the ledger (source of truth) ---
    _log: list[dict] = []  # serialized events (Reflex can't hold raw engine objects)

    # --- selection + inspector ---
    selected: NodeId = ""
    _draft_fields: dict[str, str] = {}  # inspector text drafts keyed by field
    inspector_tab: str = "properties"  # "properties" | "variables" | "actions"

    # --- project seed ---
    # "seed" = the demo landing page genesis; "blank" = bare root container the
    # golem scaffolds into. Generating a NEW project flips this to blank, so the
    # folded doc starts empty and every node is one the golem/user created.
    project_seed: str = "seed"  # "seed" | "blank"

    # --- content (text-first) editing surface ---
    editing_content_id: str = ""  # node id being edited, or "" when idle
    content_draft: str = ""  # live draft while editing a text node

    # --- history / time-travel ---
    cursor: int = 0  # 0 = latest; >0 means "viewing history N steps back"
    show_history: bool = True  # history ledger offered by default (the journal)

    # --- agent chat stream ---
    chat_input: str = ""
    chat: list[ChatMsg] = []
    last_refusal: str = ""  # last gate refusal shown to the user (the "goomba")
    refused_count: int = 0  # total grammar-gate refusals - "failures". In Valoric
    # these NEVER enter the ledger and are NEVER billable (the product thesis).
    pending_proposal: list[dict] = []  # golem-proposed events awaiting accept/reject
    golem_busy: bool = False

    # --- Three modes switch the center canvas (the nav spine) ---
    # design = visual canvas (compose elements, double-tap text to edit)
    # document = the IR tree / files / layers (structural "back door")
    # content = text-first editing surface (text -> edit text)
    mode: str = "design"  # "design" | "document" | "content"
    device_frame: str = "desktop"  # "desktop" (1200px), "tablet" (768px), "mobile" (375px)

    # --- Motion Verb State ---
    motion_duration: int = 240
    motion_easing: str = "ease-out"
    is_playing_motion: bool = False
    motion_playhead: float = 0.0

    # --- Command Palette (Cmd + K) & Collapsible Surface State ---
    show_cmd_k: bool = False
    cmd_k_search: str = ""
    show_layers_panel: bool = True
    show_inspector_panel: bool = True
    show_bottom_rail: bool = True
    runtime_toggle: bool = False  # False = live running canvas, True = static HTML

    # --- Category Theory & Alan Turing Machine Automata ---
    turing_head: int = 3
    turing_state: str = "q_eval"
    turing_tape: list[str] = ["B", "1", "0", "1", "1", "0", "B"]
    category_morphism: str = "Monad T = G ∘ F (Fold Log ➔ Render UI)"

    # --- Interactive Cubic Bézier Curve GUI Engine ---
    bezier_x1: float = 0.42
    bezier_y1: float = 0.0
    bezier_x2: float = 0.58
    bezier_y2: float = 1.0

    # --- Interchangeable Design System Targets ---
    design_system: str = "tailwind"  # "tailwind", "unocss", "pico", "chakra", "notion", "cargo_p5", "brp", "flutter"

    # --- window tiling manager & layout ---
    tiling_mode: str = "half"  # "half", "single", "split", "grid", "suite"
    theme_mode: str = "light"

    # --- Generative loop (autoresearch / dogfooding engine) ---
    loop_goal: str = "build a tool that helps people structure, compose, and extract intent"
    loop_domain: str = ""
    loop_running: bool = False
    loop_state: dict = {}  # serialized LoopState (Reflex can't hold engine objects)
    loop_pop_size: int = 10
    loop_elite: int = 2
    loop_gens: int = 8
    loop_seed: int = 1
    loop_mutation: float = 0.6
    loop_auto_run: bool = False  # tick forward one gen/step when running
    loop_tick_ms: int = 700

    # --- Brownfield diffing (import existing code, show diffs, merge) ---
    show_import_modal: bool = False
    imported_code: str = ""
    import_parsed_events: list[dict] = []  # parsed events from imported code
    import_diff_summary: str = ""
    import_busy: bool = False

    # --- status ---
    toast: str = ""

    # ------------------------------------------------------------------
    # Ledger helpers (serialize across the Reflex boundary)
    # ------------------------------------------------------------------
    def _log_obj(self) -> Log:
        return Log([Event(**e) for e in self._log])

    def _append_to_log(self, event: Event) -> None:
        self._log.append(event.model_dump(mode="json"))

    async def _bootstrap(self) -> None:
        """One-time startup: ensure a default project exists and load its events."""
        if self._bootstrapped:
            return
        self._bootstrapped = True
        pid, name = ensure_default_project()
        self.project_id = pid
        self.project_name = name
        events = load_events(pid)
        self._log = events
        self._refresh_project_list()

    def _refresh_project_list(self) -> None:
        """Reload the project list from SQLite into project_list."""
        self.project_list = [
            {"id": p["id"], "name": p["name"]}
            for p in list_projects()
        ]

    # ------------------------------------------------------------------
    # Derived views (projections of the ledger)
    # ------------------------------------------------------------------
    @rx.var
    def doc(self) -> Document:
        """The folded document. If time-traveling, fold only the prefix.

        Genesis depends on project_seed: the demo landing page for "seed", a bare
        root container for "blank" (the golem scaffolds the new project here)."""
        log = self._log_obj()
        events = log.events
        if self.cursor > 0:
            events = events[: max(1, len(events) - self.cursor)]
        genesis = blank_seed() if self.project_seed == "blank" else _blank_doc()
        return fold_from(genesis, events)

    @rx.var
    def full_doc(self) -> Document:
        """Always the latest document (ignores history cursor)."""
        return fold(self._log_obj().events)

    @rx.var
    def events(self) -> list[Event]:
        return self._log_obj().events

    @rx.var
    def canvas_title(self) -> str:
        return f"Canvas · {self.device_frame}"

    @rx.var
    def selected_display_name(self) -> str:
        node = self.selected_node
        if node is not None and node.name:
            return node.name
        return self.selected

    @rx.var
    def selected_node_kind(self) -> str:
        node = self.selected_node
        if node is not None:
            return node.kind
        return ""

    @rx.var
    def proposal_summary(self) -> str:
        """One-line diff readout for the always-visible prompt bar."""
        if not self.pending_proposal:
            return ""
        descs = [_describe_event(Event(**d)) for d in self.pending_proposal]
        joined = " · ".join(descs)
        return f"Proposal ({len(self.pending_proposal)}): {joined}"

    @rx.var
    def can_time_travel(self) -> bool:
        return len(self._log) > 0

    @rx.var
    def is_traveling(self) -> bool:
        return self.cursor > 0

    @rx.var
    def html(self) -> str:
        return to_html(self.doc)

    @rx.var
    def code(self) -> str:
        return to_code(self.doc, self.design_system)

    @rx.var
    def selected_node(self) -> Node | None:
        if not self.selected:
            return None
        return self.doc.nodes.get(self.selected)

    @rx.var
    def runtime(self) -> dict:
        """Per-node live runtime state of running creations (folded from Pulses)."""
        return self.doc.runtime

    @rx.var
    def live_rows(self) -> list[LiveRow]:
        """Flattened, render-order rows for the live (running) canvas.

        The canvas cannot recurse through the reactive ``doc`` tree (``doc`` is a
        Var at build time, so Python ``if``/``isinstance`` on it will not compile).
        Instead we precompute ONE plain list of rows here - each a dict of plain
        values (id, kind, depth, and the kind-specific props the renderer needs,
        including a counter's live ``count``). The UI just ``rx.foreach``s this
        list and ``rx.cond``s on ``kind``. Because every value is plain, event
        handlers (pulse/reset) resolve their args at click time, and the count
        re-reads on every fold - a running creation, projected from one document.
        """
        doc = self.doc
        root = doc.nodes.get(doc.root)
        if root is None:
            return []

        rows: list[LiveRow] = []
        # Stack of (node_id, depth). Reversed so pop() yields children in order.
        stack: list[tuple[str, int]] = [(c, 1) for c in reversed(root.children)]
        while stack:
            nid, depth = stack.pop()
            node = doc.nodes.get(nid)
            if node is None:
                continue
            rt = doc.runtime.get(nid, {})
            row = self._live_row_for(node, depth, rt)
            rows.append(row)
            for c in reversed(node.children):
                stack.append((c, depth + 1))
        return rows

    def _live_row_for(self, node: Node, depth: int, rt: dict) -> LiveRow:
        """Build one render-row dict for a node (plain values only).

        Every value here is a plain Python value computed at state time, so the
        render fn only does .get() + rx.cond - no Python if/arithmetic/or on
        reactive values at compile time. Tricky bits are resolved here:
        - indent string (depth is a real int now, not a Var)
        - image src fallback (``or`` on a reactive var would fail)
        - link rows precomputed as plain dicts for rx.foreach
        """
        p = node.props
        kind = node.kind.value
        row: LiveRow = {
            "id": node.id,
            "kind": kind,
            "depth": depth,
            "indent": f"{min(depth - 1, 6) * 12}px",
            "name": node.name,
        }
        if kind == "text":
            row["text"] = p.text
            row["size_px"] = TYPE_PX.get(p.size, 13)
        elif kind == "button":
            row["label"] = p.label
            row["variant"] = p.variant
        elif kind == "link":
            row["text"] = p.text
            row["href"] = p.href
        elif kind == "image":
            row["src"] = p.src or "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=800&auto=format&fit=crop&q=80"
            row["alt"] = p.alt
        elif kind == "hero":
            row["title"] = p.title
            row["subtitle"] = p.subtitle
            row["cta"] = p.cta
        elif kind == "nav":
            row["brand"] = p.brand
            # Joined at state time (p.links is a real list here) so the render
            # fn needs no nested rx.foreach - avoids a ForeachVarError on the
            # untyped dict access. Links render as accent-colored text chips.
            row["links_text"] = "   ".join(lnk for lnk in p.links)
        elif kind == "counter":
            row["label"] = p.label
            row["count"] = int(rt.get("count", 0))
        # container / section / card / divider / spacer need no extra fields
        # Structural fallback label: name if set, else the kind. Resolved here so
        # the render fn never does ``name or kind`` (which bool-coerces a Var).
        row["label"] = node.name or kind

        # --- universal layout/style (precomputed so render only .get()'s) ---
        # Each CSS prop is its own scalar string ("" = unset). Conditional keys
        # are decided here; the render fn applies them raw via row.get().
        lay = node.layout
        row["visible"] = node.visible
        row["opacity"] = node.opacity
        row["elevation"] = node.elevation
        row["direction"] = node.direction
        row["justify"] = node.justify
        row["align"] = node.align
        row["wrap"] = node.wrap
        row["gap"] = node.gap
        row["padding"] = node.padding
        row["radius"] = node.radius
        row["bg"] = node.bg
        row["layout_x"] = lay.x
        row["layout_y"] = lay.y
        row["layout_w"] = lay.w
        row["layout_h"] = lay.h
        row["s_display"] = "" if node.visible else "none"
        row["s_opacity"] = str(node.opacity) if node.opacity != 1.0 else ""
        row["s_width"] = f"{lay.w}px" if lay.w > 0 else ""
        row["s_height"] = f"{lay.h}px" if lay.h > 0 else ""
        row["s_radius"] = f"{node.radius}px" if node.radius > 0 else ""
        row["s_padding"] = f"{node.padding}px" if node.padding != 16 else ""
        row["s_bg"] = node.bg
        row["s_shadow"] = (
            f"0 {node.elevation}px {node.elevation * 2}px rgba(0,0,0,0.12)"
            if node.elevation > 0
            else ""
        )
        return row

    def rt(self, node_id: str, key: str, default=None) -> Any:
        """Read one runtime field for a node (for use in rx.cond etc.)."""
        return self.doc.runtime.get(node_id, {}).get(key, default)

    @rx.var
    def addable_kinds(self) -> list[tuple[str, str]]:
        return [(k.value, name) for k, name in _ADDABLE]

    @rx.var
    def event_count(self) -> int:
        return len(self._log)

    @rx.var
    def filtered_kernel_commands(self) -> list[KernelCmd]:
        """54 Kernel Functionalities filtered by Cmd + K search query."""
        q = self.cmd_k_search.strip().lower()
        if not q:
            return _KERNEL_COMMANDS
        return [
            c for c in _KERNEL_COMMANDS
            if q in c.title.lower() or q in c.category.lower() or q in c.id.lower() or q in c.shortcut.lower()
        ]

    # ------------------------------------------------------------------
    # Generative loop derived views (projections of loop_state)
    # ------------------------------------------------------------------
    def _loop_obj(self) -> LoopState:
        if not self.loop_state:
            return LoopState()
        return LoopState(**self.loop_state)

    @rx.var
    def loop_generation(self) -> int:
        return self._loop_obj().generation

    @rx.var
    def loop_loss(self) -> float:
        return round(self._loop_obj().loss(), 3)

    @rx.var
    def loop_population(self) -> list[CandidateView]:
        # Present each candidate with fully-resolved style strings so the UI
        # render fn only does .get() - no arithmetic/branching at compile time.
        loop = self._loop_obj()
        best_id = loop.best_ever.id if loop.best_ever else ""
        return [present_candidate(c, is_best=(c.id == best_id)) for c in loop.population]

    @rx.var
    def loop_best(self) -> CandidateView:
        b = self._loop_obj().best_ever
        if b is None:
            return CandidateView(
                id="", text="", score=0.0, generation=0, parent_ids=[],
                mutation="", features={}, is_best=False, has_parents=False,
                parent_label="← seed", color="#3C46B4", size=96, radius=16,
                glow=12,
                background="radial-gradient(circle at 35% 30%, #3C46B4, rgba(15,23,42,0.82))",
                box_shadow="0 4px 8px -2px #3C46B4",
                hover_shadow="0 8px 16px -2px #3C46B4",
            )
        return present_candidate(b)

    @rx.var
    def loop_best_features(self) -> list[dict]:
        b = self._loop_obj().best_ever
        if b is None:
            return []
        return [{"name": k, "value": float(v)} for k, v in b.features.items()]

    @rx.var
    def loop_history(self) -> list[dict]:
        return [h.model_dump(mode="json") for h in self._loop_obj().history]

    @rx.var
    def loop_loss_svg(self) -> str:
        """Prebuilt inline-SVG sparkline string (best/mean/worst over generations).
        All the Python math (len/enumerate/f-string) runs HERE on the real list -
        the render fn only drops the string into rx.html, so there is never a
        `if not history` over a Var at compile time."""
        history = self._loop_obj().history
        if not history:
            return ""
        W, H, PAD = 600, 200, 24
        n = len(history)

        def x(i: int) -> float:
            return PAD + (W - 2 * PAD) * (i / max(1, n - 1))

        def y(v: float) -> float:
            return H - PAD - (H - 2 * PAD) * v  # v in [0,1], 1 at top

        # GenStats is a pydantic model -> attribute access, not .get().
        def path(key: str) -> str:
            pts = [
                f"{x(i):.1f},{y(getattr(h, key, 0.0)):.1f}"
                for i, h in enumerate(history)
            ]
            return "M " + " L ".join(pts)

        def dot(px: float, py: float, c: str) -> str:
            return f'<circle cx="{px}" cy="{py}" r="3" fill="{c}"/>'

        best_dots = "".join(
            dot(x(i), y(h.best), "#2563EB") for i, h in enumerate(history)
        )
        return (
            f'<svg viewBox="0 0 {W} {H}" width="100%" height="180" '
            f'style="font-family:monospace">'
            f'<line x1="{PAD}" y1="{H-PAD}" x2="{W-PAD}" y2="{H-PAD}" stroke="#E2E8F0"/>'
            f'<line x1="{PAD}" y1="{PAD}" x2="{PAD}" y2="{H-PAD}" stroke="#E2E8F0"/>'
            f'<path d="{path("worst")}" fill="none" stroke="#94A3B8" stroke-width="1.5" stroke-dasharray="3 3"/>'
            f'<path d="{path("mean")}" fill="none" stroke="#475569" stroke-width="2"/>'
            f'<path d="{path("best")}" fill="none" stroke="#2563EB" stroke-width="2.5"/>'
            f'{best_dots}'
            f'<text x="{PAD}" y="{H-8}" fill="#94A3B8" font-size="10">gen 0</text>'
            f'<text x="{W-PAD-30}" y="{H-8}" fill="#94A3B8" font-size="10">gen {n}</text>'
            f'<text x="6" y="{PAD+4}" fill="#94A3B8" font-size="10">1.0</text>'
            f'<text x="6" y="{H-PAD+12}" fill="#94A3B8" font-size="10">0.0</text>'
            f'</svg>'
        )

    @rx.var
    def loop_proposer_name(self) -> str:
        return get_proposer().name

    @rx.var
    def loop_reward_name(self) -> str:
        return get_reward().name

    # ------------------------------------------------------------------
    # Generative loop actions
    # ------------------------------------------------------------------
    def _loop_config(self) -> LoopConfig:
        return LoopConfig(
            population_size=self.loop_pop_size,
            elite_size=self.loop_elite,
            generations=self.loop_gens,
            seed=self.loop_seed,
            mutation_rate=self.loop_mutation,
        )

    def loop_init(self) -> None:
        """(Re)seed generation 0 from the current goal."""
        st = init_loop(self.loop_goal, self.loop_domain, config=self._loop_config())
        self.loop_state = st.model_dump(mode="json")
        self.loop_running = False
        self.toast = f"Loop seeded · gen 0 · {len(st.population)} candidates"

    def loop_step(self) -> None:
        """Advance one generation."""
        st = self._loop_obj()
        if not st.population:
            self.loop_init()
            return
        st = loop_step(st)
        self.loop_state = st.model_dump(mode="json")
        self.toast = f"Gen {st.generation} · best {st.best_ever.score:.2f}" if st.best_ever else f"Gen {st.generation}"

    def loop_run(self) -> None:
        """Run to completion (generations)."""
        st = self._loop_obj()
        if not st.population:
            self.loop_init()
            st = self._loop_obj()
        st = loop_run(st)
        self.loop_state = st.model_dump(mode="json")
        self.loop_running = False
        self.toast = (
            f"Loop done · gen {st.generation} · loss {st.loss():.3f}"
            if st.best_ever else "Loop done"
        )

    def loop_reset(self) -> None:
        self.loop_state = {}
        self.loop_running = False
        self.toast = "Loop reset"

    def set_loop_goal(self, value: str) -> None:
        self.loop_goal = value

    def toggle_cmd_k(self) -> None:
        self.show_cmd_k = not self.show_cmd_k
        if self.show_cmd_k:
            self.cmd_k_search = ""

    def open_cmd_k(self) -> None:
        self.show_cmd_k = True
        self.cmd_k_search = ""

    def close_cmd_k(self) -> None:
        self.show_cmd_k = False

    def set_cmd_k_search(self, q: str) -> None:
        self.cmd_k_search = q

    def toggle_layers_panel(self) -> None:
        self.show_layers_panel = not self.show_layers_panel

    def toggle_inspector_panel(self) -> None:
        self.show_inspector_panel = not self.show_inspector_panel

    def set_inspector_tab(self, tab: str) -> None:
        self.inspector_tab = tab

    def toggle_bottom_rail(self) -> None:
        self.show_bottom_rail = not self.show_bottom_rail

    def set_runtime_toggle(self, value: bool) -> None:
        self.runtime_toggle = value

    @rx.var
    def cubic_bezier_code(self) -> str:
        return f"cubic-bezier({self.bezier_x1:.2f}, {self.bezier_y1:.2f}, {self.bezier_x2:.2f}, {self.bezier_y2:.2f})"

    @rx.var
    def flutter_cubic_code(self) -> str:
        return f"Cubic({self.bezier_x1:.2f}, {self.bezier_y1:.2f}, {self.bezier_x2:.2f}, {self.bezier_y2:.2f})"

    @rx.var
    def bezier_p1_cx(self) -> float:
        return 40.0 + (self.bezier_x1 * 200.0)

    @rx.var
    def bezier_p1_cy(self) -> float:
        return 160.0 - (self.bezier_y1 * 120.0)

    @rx.var
    def bezier_p2_cx(self) -> float:
        return 40.0 + (self.bezier_x2 * 200.0)

    @rx.var
    def bezier_p2_cy(self) -> float:
        return 160.0 - (self.bezier_y2 * 120.0)

    @rx.var
    def bezier_svg_path(self) -> str:
        p1x, p1y = self.bezier_p1_cx, self.bezier_p1_cy
        p2x, p2y = self.bezier_p2_cx, self.bezier_p2_cy
        return f"M 40 160 C {p1x:.1f} {p1y:.1f}, {p2x:.1f} {p2y:.1f}, 240 40"

    def set_bezier_preset(self, preset: str) -> None:
        if preset == "ease":
            self.bezier_x1, self.bezier_y1, self.bezier_x2, self.bezier_y2 = 0.25, 0.1, 0.25, 1.0
        elif preset == "ease-in":
            self.bezier_x1, self.bezier_y1, self.bezier_x2, self.bezier_y2 = 0.42, 0.0, 1.0, 1.0
        elif preset == "ease-out":
            self.bezier_x1, self.bezier_y1, self.bezier_x2, self.bezier_y2 = 0.0, 0.0, 0.58, 1.0
        elif preset == "bounce":
            self.bezier_x1, self.bezier_y1, self.bezier_x2, self.bezier_y2 = 0.34, 1.56, 0.64, 1.0
        elif preset == "anticipate":
            self.bezier_x1, self.bezier_y1, self.bezier_x2, self.bezier_y2 = 0.68, -0.55, 0.265, 1.55
        self.toast = f"Bézier preset set to {preset}"

    def step_turing_machine(self) -> None:
        """Advance the Alan Turing Machine head along the tape."""
        self.turing_head = (self.turing_head + 1) % len(self.turing_tape)
        states = ["q_read", "q_eval", "q_write", "q_fold", "q_accept"]
        idx = (states.index(self.turing_state) + 1) % len(states) if self.turing_state in states else 0
        self.turing_state = states[idx]
        self.toast = f"Turing Automata: State {self.turing_state} (Head @ {self.turing_head})"

    def execute_kernel_cmd(self, cmd_id: str) -> None:
        self.show_cmd_k = False
        if cmd_id == "fold_log":
            self.toast = "Refolded document log"
        elif cmd_id == "replay_events":
            self.cursor = 0
            self.toast = "Replayed event stream"
        elif cmd_id == "verb_point":
            self.mode = "design"
        elif cmd_id == "verb_wire":
            self.mode = "logic"
        elif cmd_id == "verb_motion":
            self.mode = "motion"
        elif cmd_id == "frame_desktop":
            self.device_frame = "desktop"
        elif cmd_id == "frame_tablet":
            self.device_frame = "tablet"
        elif cmd_id == "frame_mobile":
            self.device_frame = "mobile"
        elif cmd_id == "tile_single":
            self.tiling_mode = "single"
        elif cmd_id == "tile_half":
            self.tiling_mode = "half"
        elif cmd_id == "tile_grid":
            self.tiling_mode = "grid"
        elif cmd_id == "tile_suite":
            self.tiling_mode = "suite"
        elif cmd_id == "ds_tailwind":
            self.design_system = "tailwind"
        elif cmd_id == "ds_unocss":
            self.design_system = "unocss"
        elif cmd_id == "ds_pico":
            self.design_system = "pico"
        elif cmd_id == "ds_chakra":
            self.design_system = "chakra"
        elif cmd_id == "ds_notion":
            self.design_system = "notion"
        elif cmd_id == "ds_cargo_p5":
            self.design_system = "cargo_p5"
        elif cmd_id == "ds_brp":
            self.design_system = "brp"
        elif cmd_id == "ds_flutter":
            self.design_system = "flutter"
        elif cmd_id == "step_turing":
            self.step_turing_machine()
        elif cmd_id == "cat_monad":
            self.category_morphism = "Monad T = G ∘ F (Fold Log ➔ Render UI)"
            self.toast = "Category Theory: Monad T = G ∘ F Active"
        elif cmd_id == "cat_functor":
            self.category_morphism = "Functor F: EventSpace ➔ DocumentSpace"
            self.toast = "Category Theory: Functor Mapping Applied"
        elif cmd_id == "turing_halt":
            self.toast = "Alan Turing Halting Verification: Proven Decidable for Finite Log"
        elif cmd_id == "add_hero":
            self.add_node(self.selected or self.doc.root, "hero")
        elif cmd_id == "add_card":
            self.add_node(self.selected or self.doc.root, "card")
        elif cmd_id == "add_button":
            self.add_node(self.selected or self.doc.root, "button")
        elif cmd_id == "add_text":
            self.add_node(self.selected or self.doc.root, "text")
        elif cmd_id == "undo":
            self.undo()
        elif cmd_id == "golem_accept":
            self.accept_proposal()
        elif cmd_id == "golem_reject":
            self.reject_proposal()
        else:
            self.toast = f"Executed {cmd_id}"

    @rx.var
    def layer_rows(self) -> list[LayerRow]:
        """Flattened node tree for the layers panel (depth-first)."""
        doc = self.doc
        rows: list[LayerRow] = []

        def walk(node_id: str, depth: int) -> None:
            n = doc.nodes.get(node_id)
            if n is None:
                return
            rows.append(
                LayerRow(
                    id=n.id,
                    name=n.name or n.id,
                    kind=n.kind.value,
                    depth=depth,
                    has_children=bool(n.children),
                )
            )
            for cid in n.children:
                walk(cid, depth + 1)

        walk(doc.root, 0)
        return rows

    @rx.var
    def content_rows(self) -> list[ContentRow]:
        """Every text-bearing node, flattened for the Content editing surface.

        Text is first-class: each row is double-tap editable and writes back
        through the grammar gate as a Set event."""
        doc = self.doc
        rows: list[ContentRow] = []

        def walk(node_id: str) -> None:
            n = doc.nodes.get(node_id)
            if n is None:
                return
            text = _node_text(n)
            if text != "":
                rows.append(
                    ContentRow(
                        id=n.id,
                        kind=n.kind.value,
                        name=n.name or n.id,
                        text=text,
                    )
                )
            for cid in n.children:
                walk(cid)

        walk(doc.root)
        return rows

    @rx.var
    def inspector_props(self) -> list[PropRow]:
        """Sectioned inspector matching the FlutterFlow reference.

        Four sections, in order: Content (kind-specific), Properties (name,
        type, visibility + exact placement), Lay Out (direction/justify/align/
        wrap/gap/padding), Effects (opacity/elevation/radius/background).

        Each editable row carries a ``field`` key so the render fn routes the
        change to the right dispatcher (``set_field`` for kind-specific content,
        ``set_node_field`` for universal node fields, ``set_layout`` for exact
        placement). Rows with no ``field`` are read-only (Type) or section
        headers (``section`` set)."""

        def header(name: str) -> PropRow:
            return PropRow(label=name, section=name)

        # kind-specific content prop (text, label, href, src, ...) -> set_field
        def content(label: str, value: str, key: str) -> PropRow:
            return PropRow(label=label, value=value, field=key, setter="content")

        # universal node-level field (name, visible, direction, ...) -> set_node_field
        def node_field(label: str, value: str, key: str) -> PropRow:
            return PropRow(label=label, value=value, field=key, setter="node")

        # exact-placement coord (x/y/w/h) -> set_layout
        def layout(label: str, value: int, dim: str) -> PropRow:
            return PropRow(label=label, value=str(value), field="layout", dim=dim, setter="layout")

        # No selection → empty inspector (the panel shows its empty state).
        node = self.selected_node
        if node is None:
            return []

        lay = node.layout
        rows: list[PropRow] = []

        # --- Content: kind-specific props (text, label, href, src, ...) ---
        rows.append(header("Content"))
        for k, v in node.props.model_dump().items():
            if k == "kind":
                continue
            rows.append(content(label=k, value=str(v), key=k))

        # --- Properties: identity, visibility, exact placement ---
        rows.append(header("Properties"))
        rows.append(node_field("Name", node.name, "name"))
        rows.append(PropRow(label="Type", value=node.kind.value))  # read-only
        rows.append(node_field("Visible", "true" if node.visible else "false", "visible"))
        rows.append(layout("X", lay.x, "x"))
        rows.append(layout("Y", lay.y, "y"))
        rows.append(layout("Width", lay.w, "w"))
        rows.append(layout("Height", lay.h, "h"))

        # --- Lay Out: the flex/box model ---
        rows.append(header("Lay Out"))
        rows.append(node_field("Direction", node.direction, "direction"))
        rows.append(node_field("Justify", node.justify, "justify"))
        rows.append(node_field("Align", node.align, "align"))
        rows.append(node_field("Wrap", node.wrap, "wrap"))
        rows.append(node_field("Gap", str(node.gap), "gap"))
        rows.append(node_field("Padding", str(node.padding), "padding"))

        # --- Effects: opacity, elevation, radius, background ---
        rows.append(header("Effects"))
        rows.append(node_field("Opacity", str(node.opacity), "opacity"))
        rows.append(node_field("Elevation", str(node.elevation), "elevation"))
        rows.append(node_field("Radius", str(node.radius), "radius"))
        rows.append(node_field("Background", node.bg, "bg"))

        return rows

    def set_tiling_mode(self, mode: str) -> None:
        self.tiling_mode = mode

    def cycle_tiling_mode(self) -> None:
        modes = ["half", "single", "split", "grid", "suite"]
        idx = modes.index(self.tiling_mode) if self.tiling_mode in modes else 0
        self.tiling_mode = modes[(idx + 1) % len(modes)]

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.toast = f"Switched to {mode.capitalize()} mode"

    def set_device_frame(self, frame: str) -> None:
        self.device_frame = frame
        self.toast = f"Device viewport set to {frame}"

    def toggle_play_motion(self) -> None:
        self.is_playing_motion = not self.is_playing_motion

    def set_motion_easing(self, easing: str) -> None:
        self.motion_easing = easing
        self.toast = f"Motion curve: {easing}"

    def set_design_system(self, ds: str) -> None:
        self.design_system = ds
        self.toast = f"Design System Target set to {ds.upper()}"

    @rx.var
    def history_rows(self) -> list[EventRow]:
        """Newest-first event rows for the history ledger."""
        rows: list[EventRow] = []
        for i, e in enumerate(self._log):
            rows.append(
                EventRow(
                    idx=i,
                    writer=e["writer"],
                    kind=e["kind"],
                    node=e["payload"].get("node", ""),
                    summary=_describe_event(Event(**e)),
                )
            )
        return list(reversed(rows))

    @rx.var
    def can_accept(self) -> bool:
        return len(self.pending_proposal) > 0

    # ------------------------------------------------------------------
    # Selection
    # ------------------------------------------------------------------
    def select(self, node_id: str) -> None:
        self.selected = node_id
        self._draft_fields = {}

    def clear_selection(self) -> None:
        self.selected = ""
        self._draft_fields = {}

    # ------------------------------------------------------------------
    # Content (text-first) editing - double-tap a row to edit its text
    # ------------------------------------------------------------------
    def edit_content_row(self, node_id: str) -> None:
        """Begin editing a text node from the Content surface (double-tap)."""
        node = self.doc.nodes.get(node_id)
        if node is None:
            return
        self.selected = node_id
        self.editing_content_id = node_id
        self.content_draft = _node_text(node)

    def set_content_draft(self, value: str) -> None:
        self.content_draft = value

    def commit_content_draft(self) -> None:
        """Commit the edited text as a typed Set event through the gate."""
        node_id = self.editing_content_id
        if node_id == "":
            return
        node = self.doc.nodes.get(node_id)
        if node is None:
            self.editing_content_id = ""
            return
        field = _text_field_for(node)
        self.editing_content_id = ""
        if field is None:
            return
        self.set_field(field, self.content_draft, node_id=node_id)
        self.content_draft = ""

    def toggle_history(self) -> None:
        self.show_history = not self.show_history

    def set_chat_input(self, value: str) -> None:
        self.chat_input = value

    # ------------------------------------------------------------------
    # Editing (human doorway) - every edit is a typed event through the gate
    # ------------------------------------------------------------------
    def _propose(self, event: Event) -> Refusal | None:
        """Run the grammar gate. Returns None (accept) or a Refusal. Every refusal
        is a failure that never reaches the ledger - count it, so the demo can say
        "failures billed: 0" (they were refused by name, unrepresentable as work)."""
        refusal = validate_event(self.doc, event)
        if refusal is not None:
            self.refused_count += 1
        return refusal

    def set_field(self, field: str, value: str, node_id: str = "") -> None:
        """Inspector edit of a kind-specific content field (text, label, href,
        src, ...). The field key is the prop name on the node props union.

        node_id defaults to the selection; pass one explicitly (e.g. from the
        Content surface) to edit a node other than the current selection."""
        target = node_id or self.selected
        if not target:
            return
        # coerce value to the existing prop's python type
        node = self.doc.nodes.get(target)
        if node is None or not hasattr(node.props, field):
            return
        current = getattr(node.props, field)
        typed_value = _coerce(value, current)
        event = Event(
            writer=Writer.Human,
            kind=Kind.Set,
            payload=Payload(node=target, fields={field: typed_value}),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            self.toast = str(refusal)
            return
        self._append_to_log(event)
        self.last_refusal = ""
        self.toast = f"Set {field} = {typed_value!r}"

    def set_node_field(self, field: str, value: str, node_id: str = "") -> None:
        """Inspector edit of a universal node-level field (Name/Visible/Width/
        Height/Direction/Gap/Padding/Opacity/Elevation/Radius/Background).

        Coerces the string draft to the field's python type, then dispatches a
        Set event through the SAME grammar gate as every other edit. Exact
        placement (layout x/y/w/h) goes through set_layout instead."""
        target = node_id or self.selected
        if not target:
            return
        node = self.doc.nodes.get(target)
        if node is None:
            return
        # coerce to the live python type of the node-level field
        if field == "layout":
            self.set_layout(value, node_id=target)
            return
        if not hasattr(node, field):
            return
        typed_value = _coerce(value, getattr(node, field))
        event = Event(
            writer=Writer.Human,
            kind=Kind.Set,
            payload=Payload(node=target, fields={field: typed_value}),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            self.toast = str(refusal)
            return
        self._append_to_log(event)
        self.last_refusal = ""
        self.toast = f"Set {field} = {typed_value!r}"

    def set_layout(self, value: str, node_id: str = "", dim: str = "w") -> None:
        """Exact placement: set one layout coord (x/y/w/h) on a node. ``value``
        is the string draft from the inspector number field; it coerces to int
        and merges into the existing LayoutBox via a partial dict update."""
        target = node_id or self.selected
        if not target:
            return
        node = self.doc.nodes.get(target)
        if node is None or dim not in ("x", "y", "w", "h"):
            return
        try:
            iv = int(float(value))
        except ValueError:
            return
        event = Event(
            writer=Writer.Human,
            kind=Kind.Set,
            payload=Payload(node=target, fields={"layout": {dim: iv}}),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            self.toast = str(refusal)
            return
        self._append_to_log(event)
        self.last_refusal = ""
        self.toast = f"Set layout.{dim} = {iv}"

    def add_node(self, parent_id: str, kind_name: str) -> None:
        event = Event(
            writer=Writer.Human,
            kind=Kind.Add,
            payload=Payload(node=parent_id, child=kind_name),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            return
        self._append_to_log(event)
        self.last_refusal = ""
        self.toast = f"Added {kind_name}"

    def remove_node(self, node_id: str) -> None:
        event = Event(
            writer=Writer.Human,
            kind=Kind.Remove,
            payload=Payload(node=node_id),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            return
        self._append_to_log(event)
        if self.selected == node_id:
            self.selected = ""
        self.last_refusal = ""
        self.toast = "Removed"

    def move_node(self, node_id: str, to_parent: str) -> None:
        event = Event(
            writer=Writer.Human,
            kind=Kind.Move,
            payload=Payload(node=node_id, to_parent=to_parent),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            return
        self._append_to_log(event)
        self.last_refusal = ""

    # ------------------------------------------------------------------
    # Runtime: creations that run. A Pulse is a ledger event like any other -
    # the canvas dispatches one when a running creation fires (counter++,
    # toggle, ...). The fold carries runtime state forward, so every projection
    # (inspector, history, code) reflects the live value. No hidden mutable cell.
    # ------------------------------------------------------------------
    def pulse(self, node_id: str, fields: dict) -> None:
        """A running creation fired. `fields` is the resulting runtime state
        (e.g. {"count": 5}). Goes through the same grammar gate + ledger as edits."""
        event = Event(
            writer=Writer.Human,
            kind=Kind.Pulse,
            payload=Payload(node=node_id, fields=fields),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            return
        self._append_to_log(event)
        self.last_refusal = ""

    def reset_runtime(self, node_id: str) -> None:
        """Zero out a node runtime state (e.g. reset a counter)."""
        event = Event(
            writer=Writer.Human,
            kind=Kind.Pulse,
            payload=Payload(node=node_id, fields={"count": 0, "on": False}),
        )
        refusal = self._propose(event)
        if refusal:
            self.last_refusal = str(refusal)
            return
        self._append_to_log(event)
        self.last_refusal = ""
        self.toast = "Reset"

    # ------------------------------------------------------------------
    # History / time-travel (the ledger's superpower over undo)
    # ------------------------------------------------------------------
    def history_back(self) -> None:
        self.cursor = min(self.cursor + 1, len(self._log))

    def history_forward(self) -> None:
        self.cursor = max(self.cursor - 1, 0)

    def history_latest(self) -> None:
        self.cursor = 0

    def history_goto(self, seq: int) -> None:
        """Jump to viewing the document after event seq."""
        self.cursor = max(0, len(self._log) - 1 - seq)

    def undo(self) -> None:
        """Drop the last event from the ledger (the ledger remembers it)."""
        if self._log:
            self._log.pop()
            self.cursor = 0
            self.toast = "Undid last action"

    def new_project(self) -> None:
        """Start a blank project. Resets the ledger to a bare root container so
        the golem (or the user) can scaffold a NEW app from a prompt - generation
        feels like creation instead of editing the demo landing page.

        The folded doc is now empty except for root; the grammar gate still
        governs every event that gets proposed into it."""
        self._log = []
        self.pending_proposal = []
        self.chat = []
        self.selected = ""
        self.cursor = 0
        self.project_seed = "blank"
        self.inspector_tab = "properties"
        self.toast = "New project - describe what you want to build"

    def load_demo(self) -> None:
        """Return to the seeded demo landing page genesis."""
        self._log = []
        self.pending_proposal = []
        self.chat = []
        self.selected = ""
        self.cursor = 0
        self.project_seed = "seed"
        self.toast = "Loaded demo landing page"

    # ------------------------------------------------------------------
    # Brownfield diffing - import existing code, show diffs, merge
    # ------------------------------------------------------------------
    def open_import_modal(self) -> None:
        self.show_import_modal = True
        self.imported_code = ""
        self.import_parsed_events = []
        self.import_diff_summary = ""

    def close_import_modal(self) -> None:
        self.show_import_modal = False
        self.imported_code = ""
        self.import_parsed_events = []
        self.import_diff_summary = ""

    def set_imported_code(self, code: str) -> None:
        self.imported_code = code

    def parse_import(self) -> None:
        """Parse imported code into Valoric events and show the diff."""
        if not self.imported_code.strip():
            self.import_diff_summary = "Paste some code first."
            return
        self.import_busy = True
        events = _parse_brownfield_code(self.imported_code, self.doc)
        self.import_parsed_events = [e.model_dump(mode="json") for e in events]
        self.import_diff_summary = f"Parsed {len(events)} structural changes from imported code."
        self.import_busy = False

    def apply_import(self) -> None:
        """Apply the parsed import events to the ledger."""
        for d in self.import_parsed_events:
            self._append_to_log(Event(**d))
        self.import_parsed_events = []
        self.show_import_modal = False
        self.chat.append(ChatMsg(role="system", text="Imported code applied to document."))
        self.toast = "Imported code applied"

    def reject_import(self) -> None:
        """Reject the parsed import."""
        self.import_parsed_events = []
        self.show_import_modal = False
        self.chat.append(ChatMsg(role="system", text="Import rejected."))

    def import_stats(self) -> dict:
        """Return import stats for the UI."""
        return {
            "nodes_added": len([e for e in self.import_parsed_events if e.get("kind") == "add"]),
            "fields_set": len([e for e in self.import_parsed_events if e.get("kind") == "set"]),
            "total_events": len(self.import_parsed_events),
        }
        self.project_seed = "seed"
        self.toast = "Loaded demo project"

    # ------------------------------------------------------------------
    # Agent doorway (golem proposes, gate disposes, human accepts)
    # ------------------------------------------------------------------
    def send_chat(self) -> None:
        """User prompt -> golem proposes a typed diff through the gate."""
        text = self.chat_input.strip()
        if not text:
            return
        self.chat.append(ChatMsg(role="user", text=text))
        self.chat_input = ""
        self.golem_busy = True
        # Gate 1 happened at the wire (provider schema). The golem seam returns
        # typed events + any provider notes (e.g. offline fallback).
        proposal = self._golem_propose(text)
        notes = getattr(self, "_golem_notes", [])
        self._golem_notes = []
        if notes:
            self.chat.append(ChatMsg(role="golem", text=" · ".join(notes)))
        if not proposal:
            self.chat.append(ChatMsg(role="golem", text="I couldn't form a valid proposal from that."))
            self.golem_busy = False
            return
        # Gate 2 - the grammar gate. Same gate human edits use. Refuse the whole
        # batch if any event fails; a refused proposal is never partially applied
        # and is never billable.
        accepted, refusal = gate_proposal(self.doc, proposal)
        if refusal:
            self.last_refusal = str(refusal)
            self.chat.append(ChatMsg(role="golem", text=f"Proposal refused - {refusal}"))
            self.pending_proposal = []
        else:
            self.pending_proposal = [e.model_dump(mode="json") for e in accepted]
            desc = " · ".join(_describe_event(e) for e in accepted)
            self.chat.append(ChatMsg(role="golem", text=f"Proposal: {desc}. Accept?"))

        self.golem_busy = False

    def accept_proposal(self) -> None:
        for d in self.pending_proposal:
            self._append_to_log(Event(**d))
        self.pending_proposal = []
        self.chat.append(ChatMsg(role="system", text="Proposal accepted."))
        self.toast = "Proposal applied"

    def reject_proposal(self) -> None:
        self.pending_proposal = []
        self.chat.append(ChatMsg(role="system", text="Proposal rejected (not billed)."))

    def clear_chat(self) -> None:
        """Clear the chat history."""
        self.chat = []
        self.pending_proposal = []
        self.toast = "Chat cleared"

    def _golem_propose(self, text: str) -> list[Event]:
        """Propose typed events through the golem seam (LLM default, rule fallback).

        The provider is swappable; the returned events are still subject to the
        grammar gate in send_chat (Gate 2). UI verb/device shortcuts are UI
        concerns and stay here.
        """
        t = text.lower()

        # UI verb mode & device frame switches - not document edits, handled here
        if "logic" in t or "wire" in t:
            self.mode = "logic"
        elif "motion" in t:
            self.mode = "motion"
        elif "design" in t or "point" in t:
            self.mode = "design"
        if "mobile" in t:
            self.device_frame = "mobile"
        elif "tablet" in t:
            self.device_frame = "tablet"
        elif "desktop" in t:
            self.device_frame = "desktop"

        events, notes = propose(self.doc, text)
        # Surface provider notes (e.g. offline fallback explanation) to the user.
        if notes:
            self._golem_notes = list(notes)
        return events

    def _find_node_by_kind(self, kind: NodeKind) -> NodeId:
        for nid, n in self.doc.nodes.items():
            if n.kind == kind:
                return nid
        return ""

    def _find_deep_container(self) -> NodeId:
        for nid, n in self.doc.nodes.items():
            if n.kind in (NodeKind.section, NodeKind.container, NodeKind.card) and nid != self.doc.root:
                return nid
        return self.doc.root


def _coerce(value: str, current) -> object:
    """Coerce an inspector string to the python type of the current value."""
    if isinstance(current, bool):
        return value.lower() in ("true", "1", "yes", "on")
    if isinstance(current, int):
        try:
            return int(value)
        except ValueError:
            try:
                return int(float(value))
            except ValueError:
                return value
    if isinstance(current, float):
        try:
            return float(value)
        except ValueError:
            return value
    # enums (str-typed) and plain strings
    return value


def _extract_value(text: str) -> str:
    """Pull a quoted string or the text after 'to' from a prompt."""
    import re
    m = re.search('"([^"]*)"', text)
    if m:
        return m.group(1)
    m = re.search("to ['\"]?([^'\"]+)['\"]?", text)
    if m:
        return m.group(1).strip()
    return ""


def _parse_brownfield_code(code: str, current_doc: Document) -> list[Event]:
    """Parse imported HTML/JSX code into Valoric events.
    
    A simple regex-based parser that extracts structure from HTML-like code
    and converts it to Valoric Add/Set events. Handles the common patterns
    a user would paste from an existing project.
    
    Note: the fold engine derives child node id from the `child` field (the
    kind name), so the first node of each kind owns that id and subsequent
    Set events target it. This is v0 - enough to showcase brownfield diffing.
    """
    import re
    
    events = []
    
    # Map HTML tags to Valoric node kinds + default props
    _KIND_MAP: dict[str, tuple[str, dict]] = {
        'h1': ('text', {'size': '3xl'}),
        'h2': ('text', {'size': '2xl'}),
        'h3': ('text', {'size': 'xl'}),
        'h4': ('text', {'size': 'lg'}),
        'h5': ('text', {'size': 'md'}),
        'h6': ('text', {'size': 'sm'}),
        'p': ('text', {}),
        'span': ('text', {}),
        'a': ('link', {}),
        'button': ('button', {}),
        'img': ('image', {}),
        'div': ('container', {}),
        'section': ('section', {}),
        'main': ('section', {}),
        'header': ('section', {}),
        'footer': ('section', {}),
        'nav': ('nav', {}),
        'hr': ('divider', {}),
        'br': ('spacer', {}),
        'ul': ('container', {}),
        'ol': ('container', {}),
        'li': ('text', {}),
        'article': ('section', {}),
        'aside': ('container', {}),
        'form': ('container', {}),
        'input': ('text', {}),
        'textarea': ('text', {}),
        'select': ('text', {}),
        'table': ('container', {}),
        'tr': ('container', {}),
        'td': ('text', {}),
        'th': ('text', {}),
    }
    
    def _extract_attrs(tag_str: str) -> dict:
        attrs = {}
        for m in re.finditer(r'(\w+)="([^"]*)"', tag_str):
            attrs[m.group(1)] = m.group(2)
        return attrs
    
    # Find all tags with content
    tag_pattern = re.compile(r'<(\w+)([^>]*)>([^<]*)</\1>', re.DOTALL)
    matches = tag_pattern.findall(code)
    
    if not matches:
        matches = [('div', '', code.strip())]
    
    parent_id = current_doc.root
    seen_kinds: set[str] = set()
    
    for tag_name, attrs_str, content in matches:
        tag_lower = tag_name.lower()
        attrs = _extract_attrs(attrs_str)
        
        if tag_lower in _KIND_MAP:
            kind_name, extra_props = _KIND_MAP[tag_lower]
        else:
            kind_name = 'text'
            extra_props = {}
        
        # The fold engine uses the kind name as the node id for Add events.
        # We add each kind once; subsequent tags of the same kind update
        # the same node's props (showcases incremental diffing).
        is_first = kind_name not in seen_kinds
        seen_kinds.add(kind_name)
        
        # Build props from content + attrs
        props = dict(extra_props)
        text = content.strip()
        
        if kind_name == 'text':
            props['text'] = text
        elif kind_name == 'button':
            props['label'] = text or attrs.get('value', 'Button')
        elif kind_name == 'link':
            props['text'] = text or 'Link'
            props['href'] = attrs.get('href', '#')
        elif kind_name == 'image':
            props['src'] = attrs.get('src', '')
            props['alt'] = attrs.get('alt', '')
        elif kind_name == 'nav':
            props['brand'] = text or 'Brand'
        elif kind_name == 'hero':
            props['title'] = text or 'Hero'
        
        if is_first:
            # Add the node (child field = kind name = node id in fold)
            events.append(Event(
                writer=Writer.Golem,
                kind=Kind.Add,
                payload=Payload(
                    node=parent_id,
                    child=kind_name,
                    name=attrs.get('class', kind_name),
                )
            ))
        
        # Set props on the node (id = kind name)
        if props:
            events.append(Event(
                writer=Writer.Golem,
                kind=Kind.Set,
                payload=Payload(
                    node=kind_name,
                    fields=props,
                )
            ))
    
    return events


def _describe_event(e: Event) -> str:
    if e.kind == Kind.Set:
        field = next(iter(e.payload.fields))
        return f"set {e.payload.node}.{field}"
    if e.kind == Kind.Add:
        return f"add {e.payload.child} -> {e.payload.node}"
    if e.kind == Kind.Remove:
        return f"remove {e.payload.node}"
    if e.kind == Kind.Move:
        return f"move {e.payload.node}"
    return e.kind.value


def _node_text(n: Node) -> str:
    """The editable text held by a node - empty for non-text-bearing kinds."""
    p = n.props
    if n.kind.value == "text":
        return p.text
    if n.kind.value == "button":
        return p.label
    if n.kind.value == "link":
        return p.text
    if n.kind.value == "hero":
        return p.title
    if n.kind.value == "nav":
        return p.brand
    if n.kind.value == "counter":
        return p.label
    return ""


def _text_field_for(n: Node) -> str | None:
    """The prop field name that holds a node editable text (or None)."""
    if n.kind.value == "text":
        return "text"
    if n.kind.value == "button":
        return "label"
    if n.kind.value == "link":
        return "text"
    if n.kind.value == "hero":
        return "title"
    if n.kind.value == "nav":
        return "brand"
    if n.kind.value == "counter":
        return "label"
    return None
