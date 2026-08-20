r"""Workbench UI - Complete Ivan Zhao Notion-Grade GUI Suite + 65-Functionality Cmd+K Command Palette + Interactive Bézier Curve GUI + Flutter Output Target.

Features:
- Full Interactive Bézier Curve GUI Canvas with cubic-bezier and Flutter Cubic(x1, y1, x2, y2) outputs.
- One-Click Target Systems: Tailwind v4, UnoCSS, Pico.css, Chakra UI, Notion, Cargo + p5.js, BRP World, Flutter (Dart).
- Alan Turing State Machine Tape & Category Theory Morphism Node Graph ($T = G \circ F$).
- 65 Kernel Functionalities accessible via Cmd + K command palette overlay.
- Strict One-Pager Guarantee (100vh height, zero global scroll leakage).
"""

from __future__ import annotations

import sys
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from valoric_reflex.state import (
    ChatMsg,
    ContentRow,
    EditorState,
    EventRow,
    LayerRow,
    LiveRow,
    PropRow,
)

# ----------------------------------------------------------------------
# Light Theme Design Tokens - canonical ds/tokens.json (Face Law).
# Neutral ink/paper ramp ONLY: tinted neutrals read as a template, so the
# chrome is achromatic and the artboard is the only colour on screen. The
# four crayons (grammar/golem/alive/refusal) mark state and live nowhere else.
# ----------------------------------------------------------------------
# paper ramp (desk -> raised)
BG = "#F5F5F5"          # paper-20  (desk)
SURFACE = "#FFFFFF"     # paper-0   (raised / panel)
SURFACE_2 = "#EBEBEB"   # paper-30
SURFACE_3 = "#E0E0E0"   # paper-40
BORDER = "#E0E0E0"      # paper-40  (hairline)
BORDER_SUBTLE = "#EBEBEB"
CANVAS_BG = "#FCFCFC"   # paper-10
# ink ramp (text)
TEXT = "#141414"        # ink-100
TEXT_DIM = "#575757"    # ink-70
TEXT_FAINT = "#8C8C8C"  # ink-50
# four crayons
ACCENT = "#0D82F5"      # blue-60   grammar
ACCENT_LIGHT = "#EDF5FF"  # blue-10 grammar-soft
GOLEM = "#E8A200"       # amber-60
ALIVE = "#14AE5C"       # green-60
DANGER = "#E5484D"      # red-60    refusal
# closed radius token (px): none=0, s=2, m=4, l=6, full=999
R_NONE = "0"
R_S = "2px"
R_M = "4px"
R_L = "6px"
R_FULL = "999px"

PANEL = {
    "background_color": SURFACE,
    "border_radius": "8px",
    "border": f"1px solid {BORDER}",
    "box_shadow": "0 1px 3px 0 rgba(0, 0, 0, 0.04)",
}

BUTTON_SMALL = {
    "background_color": SURFACE,
    "color": TEXT,
    "border": f"1px solid {BORDER}",
    "border_radius": "6px",
    "padding": "4px 10px",
    "font_size": "12px",
    "font_weight": "500",
    "cursor": "pointer",
    "display": "flex",
    "align_items": "center",
    "gap": "6px",
    "_hover": {"background_color": SURFACE_2},
}

BUTTON_ACCENT = {
    "background_color": ACCENT,
    "color": "#FFFFFF",
    "border_radius": "6px",
    "padding": "5px 14px",
    "font_size": "12px",
    "font_weight": "600",
    "cursor": "pointer",
    "border": "none",
    "display": "flex",
    "align_items": "center",
    "gap": "6px",
    "box_shadow": "0 1px 2px 0 rgba(37, 99, 235, 0.2)",
    "_hover": {"background_color": "#1D4ED8"},
}


# ----------------------------------------------------------------------
# 65-Functionality Cmd + K Command Palette Overlay
# ----------------------------------------------------------------------
# ----------------------------------------------------------------------
# Top Toolbar - monochrome, Apple-grade. Three modes switch the center
# canvas; the bottom bar is always the prompt+diff surface. No Cmd+K, no
# DS pills jammed in here - the DS target lives in the inspector."""
# ----------------------------------------------------------------------
def _mode_btn(label: str, icon: str, value: str) -> rx.Component:
    active = EditorState.mode == value
    return rx.button(
        rx.icon(tag=icon, size=13),
        label,
        style=BUTTON_SMALL,
        background_color=rx.cond(active, TEXT, SURFACE),
        color=rx.cond(active, SURFACE, TEXT_DIM),
        border_color=rx.cond(active, TEXT, BORDER),
        font_weight=rx.cond(active, "600", "500"),
        on_click=EditorState.set_mode(value),
    )


def toolbar() -> rx.Component:
    return rx.hstack(
        # Brand
        rx.hstack(
            rx.heading("valoric", size="3", color=TEXT, font_weight="700"),
            rx.badge("CANONICAL", color_scheme="gray", variant="surface"),
            spacing="2",
            align_items="center",
        ),
        rx.spacer(),
        # Three-mode switcher (the nav spine) - segmented, monochrome
        rx.hstack(
            _mode_btn("Design", "paintbrush", "design"),
            _mode_btn("Document", "folder_tree", "document"),
            _mode_btn("Content", "text_cursor_input", "content"),
            spacing="1",
            background_color=SURFACE_2,
            padding="3px",
            border_radius="6px",
            border=f"1px solid {BORDER}",
        ),
        rx.spacer(),
        # New project - blank canvas the golem scaffolds into
        rx.button(
            rx.icon(tag="file_plus_2", size=14),
            "New",
            style=BUTTON_SMALL,
            on_click=EditorState.new_project,
        ),
        # Import existing code - brownfield diffing
        rx.button(
            rx.icon(tag="file_code_2", size=14),
            "Import",
            style=BUTTON_SMALL,
            on_click=EditorState.open_import_modal,
        ),
        rx.spacer(),
        # Device frame + history + publish
        rx.hstack(
            rx.button(
                rx.icon(tag="monitor", size=14),
                style=BUTTON_SMALL,
                background_color=rx.cond(EditorState.device_frame == "desktop", SURFACE_2, SURFACE),
                on_click=EditorState.set_device_frame("desktop"),
            ),
            rx.button(
                rx.icon(tag="tablet", size=14),
                style=BUTTON_SMALL,
                background_color=rx.cond(EditorState.device_frame == "tablet", SURFACE_2, SURFACE),
                on_click=EditorState.set_device_frame("tablet"),
            ),
            rx.button(
                rx.icon(tag="smartphone", size=14),
                style=BUTTON_SMALL,
                background_color=rx.cond(EditorState.device_frame == "mobile", SURFACE_2, SURFACE),
                on_click=EditorState.set_device_frame("mobile"),
            ),
            rx.button(rx.icon(tag="history", size=14), style=BUTTON_SMALL, on_click=EditorState.toggle_history),
            rx.button(
                rx.icon(tag="arrow_up_right", size=14),
                "Publish",
                style=BUTTON_ACCENT,
                on_click=rx.download(url="/publish"),
            ),
            spacing="2",
        ),
        width="100%",
        padding="8px 16px",
        background_color=SURFACE,
        border_bottom=f"1px solid {BORDER}",
        align_items="center",
    )


# ----------------------------------------------------------------------
# Layers Panel (Tree with Lucide Icons + Panel Collapse Button)
# ----------------------------------------------------------------------
def _layer_item(row: LayerRow) -> rx.Component:
    is_selected = EditorState.selected == row.id
    return rx.hstack(
        rx.cond(
            row.has_children,
            rx.icon(tag="chevron_down", size=12, color=TEXT_FAINT),
            rx.icon(tag="circle", size=6, color=TEXT_FAINT),
        ),
        rx.text(row.kind, size="1", color=rx.cond(is_selected, ACCENT, TEXT_DIM), font_family="monospace"),
        rx.text(row.name, size="1", color=rx.cond(is_selected, TEXT, TEXT_DIM)),
        spacing="2",
        padding_left=f"{row.depth * 12 + 6}px",
        padding_y="4px",
        width="100%",
        background_color=rx.cond(is_selected, SURFACE_2, "transparent"),
        border_left=rx.cond(is_selected, f"2.5px solid {ACCENT}", "2.5px solid transparent"),
        on_click=EditorState.select(row.id),
        cursor="pointer",
        align_items="center",
        _hover={"background_color": SURFACE_2},
    )


def _addable_button(item: tuple[str, str]) -> rx.Component:
    parent = rx.cond(EditorState.selected, EditorState.selected, EditorState.doc.root)
    return rx.button(
        item[1],
        style=BUTTON_SMALL,
        on_click=EditorState.add_node(parent, item[0]),
        width="100%",
    )


def _content_row(row: ContentRow) -> rx.Component:
    """One editable text line. Double-tap to edit - the edit writes back as a
    typed Set event through the grammar gate (text is first-class)."""
    is_selected = EditorState.selected == row.id
    return rx.cond(
        EditorState.editing_content_id == row.id,
        rx.hstack(
            rx.text(row.kind, size="1", color=TEXT_FAINT, font_family="monospace", width="64px"),
            rx.input(
                value=EditorState.content_draft,
                on_change=EditorState.set_content_draft,
                on_blur=EditorState.commit_content_draft,
                background_color=SURFACE,
                border=f"1px solid {ACCENT}",
                color=TEXT,
                font_size="12px",
                padding="3px 8px",
                border_radius="4px",
                flex="1",
                auto_focus=True,
            ),
            spacing="2",
            padding="4px 12px",
            width="100%",
            align_items="center",
        ),
        rx.hstack(
            rx.text(row.kind, size="1", color=TEXT_FAINT, font_family="monospace", width="64px"),
            rx.text(row.name, size="1", color=TEXT_DIM, width="120px"),
            rx.text(row.text, size="1", color=rx.cond(is_selected, TEXT, TEXT_DIM), flex="1"),
            spacing="2",
            padding="6px 12px",
            width="100%",
            background_color=rx.cond(is_selected, SURFACE_2, "transparent"),
            border_left=rx.cond(is_selected, f"2.5px solid {ACCENT}", "2.5px solid transparent"),
            on_click=EditorState.edit_content_row(row.id),
            cursor="pointer",
            align_items="center",
            _hover={"background_color": SURFACE_2},
        ),
    )


def layers_panel() -> rx.Component:
    return rx.cond(
        EditorState.show_layers_panel,
        rx.vstack(
            rx.hstack(
                rx.icon(tag="layers", size=16, color=ACCENT),
                rx.text("Layers", size="2", color=TEXT, font_weight="600"),
                rx.spacer(),
                rx.button(
                    rx.icon(tag="chevron_left", size=14),
                    style=BUTTON_SMALL,
                    on_click=EditorState.toggle_layers_panel,
                ),
                width="100%",
                padding="10px 12px",
                border_bottom=f"1px solid {BORDER}",
                align_items="center",
            ),
            rx.scroll_area(
                rx.vstack(
                    rx.foreach(EditorState.layer_rows, _layer_item),
                    align_items="start",
                    width="100%",
                    spacing="0",
                ),
                height="100%",
                padding="4px",
            ),
            rx.divider(border_color=BORDER),
            rx.hstack(
                rx.icon(tag="plus", size=14, color=TEXT_FAINT),
                rx.text("Add Component", size="1", color=TEXT_FAINT, font_weight="500"),
                spacing="1",
                padding="8px 12px 2px 12px",
                align_items="center",
            ),
            rx.grid(
                rx.foreach(
                    EditorState.addable_kinds,
                    _addable_button,
                ),
                columns="3",
                spacing="1",
                padding="8px 12px 12px 12px",
                width="100%",
            ),
            style=PANEL,
            height="100%",
            align_items="start",
            spacing="0",
        ),
        # Collapsed Bar
        rx.box(
            rx.button(
                rx.icon(tag="chevron_right", size=14),
                style=BUTTON_SMALL,
                on_click=EditorState.toggle_layers_panel,
                margin="8px auto",
            ),
            style=PANEL,
            width="36px",
            height="100%",
            display="flex",
            justify_content="center",
        ),
    )


# ----------------------------------------------------------------------
# Inspector Panel (Matching reference image SCR-20260812-dxgv.png + Collapsible)
# ----------------------------------------------------------------------
def _prop_editor(row: PropRow) -> rx.Component:
    # ``row`` is a Var-wrapped PropRow (rx.foreach passes a Var), so this fn
    # must use rx.cond + .get() only - never Python ``if`` on a field. Three
    # cases: section header (section set), editable field (field set), read-only
    # (neither - e.g. Type). Dispatcher is chosen per-branch via a closed on_change.
    return rx.cond(
        row.section != "",
        # --- section header: a labeled divider spanning the column ---
        rx.vstack(
            rx.text(
                row.label.upper(),
                size="1",
                color=TEXT_FAINT,
                font_weight="600",
                letter_spacing="0.06em",
                padding_top="10px",
                padding_bottom="2px",
            ),
            rx.divider(border_color=BORDER),
            width="100%",
        ),
        # not a header → field or read-only. Branch on setter (NOT field name):
        # the same field name could live on node or on props, so the discriminator
        # is which dispatcher owns it, stamped by inspector_props.
        rx.cond(
            row.setter != "",
            # --- editable field ---
            rx.cond(
                row.setter == "layout",
                _prop_input(row, on_change=lambda v: EditorState.set_layout(v, dim=row.dim)),
                rx.cond(
                    row.setter == "content",
                    _prop_input(row, on_change=lambda v: EditorState.set_field(row.field, v)),
                    # setter == "node" (universal node-level fields)
                    _prop_input(row, on_change=lambda v: EditorState.set_node_field(row.field, v)),
                ),
            ),
            # --- read-only (Type): plain label + value, no input ---
            rx.hstack(
                rx.text(row.label, size="1", color=TEXT_DIM, font_weight="500", width="80px"),
                rx.spacer(),
                rx.text(row.value, size="1", color=TEXT, font_family="monospace"),
                width="100%",
                align_items="center",
                padding_y="3px",
            ),
        ),
    )


def _prop_input(row: PropRow, on_change) -> rx.Component:
    """Label + input for one editable prop row. ``on_change`` is the dispatcher
    closure (set_layout / set_node_field / set_field) chosen by the caller."""
    return rx.hstack(
        rx.text(row.label, size="1", color=TEXT_DIM, font_weight="500", width="80px"),
        rx.spacer(),
        rx.input(
            value=row.value,
            on_change=on_change,
            background_color=SURFACE,
            border=f"1px solid {BORDER}",
            color=TEXT,
            font_family="monospace",
            font_size="12px",
            padding="2px 10px",
            border_radius="6px",
            text_align="center",
            width="140px",
            height="28px",
            _focus={"border_color": ACCENT, "outline": "none"},
        ),
        width="100%",
        align_items="center",
        padding_y="3px",
    )


def _inspector_tab_btn(label: str, tab: str) -> rx.Component:
    """One tab in the inspector tab bar. Active tab is filled; others ghost."""
    active = EditorState.inspector_tab == tab
    return rx.button(
        label,
        style={
            **BUTTON_SMALL,
            "padding": "4px 12px",
            "font_size": "11px",
            "background_color": rx.cond(active, ACCENT, "transparent"),
            "color": rx.cond(active, "#FFFFFF", TEXT_DIM),
            "border_color": rx.cond(active, ACCENT, "transparent"),
        },
        on_click=EditorState.set_inspector_tab(tab),
    )


def _variables_tab() -> rx.Component:
    """Live design-system readout: the active DS target + the token scale it emits."""
    return rx.vstack(
        rx.hstack(
            rx.text("Target", size="1", color=TEXT_DIM, font_weight="600"),
            rx.spacer(),
            rx.badge(EditorState.design_system.upper(), color_scheme="blue", variant="soft"),
            width="100%",
            padding="4px 0",
        ),
        rx.divider(border_color=BORDER),
        rx.text("Emits a token-resolved stylesheet for the selected target.", size="1", color=TEXT_DIM),
        rx.text("Code projection updates live →", size="1", color=ACCENT, font_weight="500"),
        rx.grid(
            rx.badge("paper/ink ramp", color_scheme="gray", variant="surface"),
            rx.badge("8-pt grid", color_scheme="gray", variant="surface"),
            rx.badge("type scale", color_scheme="gray", variant="surface"),
            rx.badge("radius/space", color_scheme="gray", variant="surface"),
            rx.badge("motion", color_scheme="gray", variant="surface"),
            columns="2",
            spacing="1",
            padding="4px 0",
        ),
        rx.cond(
            EditorState.design_system == "flutter",
            rx.text("Cubic Bézier → Cubic(x1,y1,x2,y2)", size="1", color=GOLEM, font_weight="500"),
        ),
        spacing="2",
        padding="12px",
        width="100%",
        align_items="start",
    )


def _actions_tab() -> rx.Component:
    """Quick actions for the selected node (the tools inspector)."""
    return rx.vstack(
        rx.cond(
            EditorState.selected != "",
            rx.vstack(
                rx.text(EditorState.selected_display_name, size="1", color=TEXT, font_weight="600"),
                rx.text(EditorState.selected_node_kind, size="1", color=TEXT_FAINT, font_family="monospace"),
                rx.divider(border_color=BORDER),
                rx.button("Duplicate Node", rx.icon(tag="copy", size=12), style={**BUTTON_SMALL, "width": "100%", "justify_content": "flex-start"}, on_click=EditorState.execute_kernel_cmd("duplicate_node")),
                rx.button("Delete Node", rx.icon(tag="trash", size=12), style={**BUTTON_SMALL, "width": "100%", "justify_content": "flex-start", "color": DANGER}, on_click=EditorState.remove_node(EditorState.selected)),
                spacing="1",
                padding="12px",
                width="100%",
                align_items="start",
            ),
            rx.vstack(
                rx.text("No node selected", size="1", color=TEXT_DIM, font_weight="600"),
                rx.text("Tap a layer or canvas element to inspect it.", size="1", color=TEXT_FAINT),
                spacing="2",
                padding="12px",
                width="100%",
                align_items="start",
            ),
        ),
        _import_modal(),
        width="100%",
        align_items="start",
    )


def inspector_panel() -> rx.Component:
    return rx.cond(
        EditorState.show_inspector_panel,
        rx.vstack(
            rx.hstack(
                rx.hstack(
                    rx.icon(tag="sliders_horizontal", size=15, color=ACCENT),
                    rx.text("INSPECTOR", size="1", color=TEXT_DIM, font_weight="700", letter_spacing="0.05em"),
                    spacing="2",
                    align_items="center",
                ),
                rx.spacer(),
                rx.button(
                    rx.icon(tag="chevron_right", size=14),
                    style=BUTTON_SMALL,
                    on_click=EditorState.toggle_inspector_panel,
                ),
                width="100%",
                padding="8px 12px 4px 12px",
                align_items="center",
            ),
            # tab bar
            rx.hstack(
                _inspector_tab_btn("Properties", "properties"),
                _inspector_tab_btn("Variables", "variables"),
                _inspector_tab_btn("Actions", "actions"),
                spacing="1",
                padding="0 12px 6px 12px",
                width="100%",
            ),
            rx.divider(border_color=BORDER),
            rx.scroll_area(
                rx.cond(
                    EditorState.inspector_tab == "properties",
                    rx.vstack(
                        rx.foreach(EditorState.inspector_props, _prop_editor),
                        spacing="2",
                        padding="12px",
                        width="100%",
                    ),
                    rx.cond(
                        EditorState.inspector_tab == "variables",
                        _variables_tab(),
                        _actions_tab(),
                    ),
                ),
                height="100%",
                width="100%",
            ),
            style=PANEL,
            height="100%",
            spacing="0",
            align_items="start",
        ),
        # Collapsed Bar
        rx.box(
            rx.button(
                rx.icon(tag="chevron_left", size=14),
                style=BUTTON_SMALL,
                on_click=EditorState.toggle_inspector_panel,
                margin="8px auto",
            ),
            style=PANEL,
            width="36px",
            height="100%",
            display="flex",
            justify_content="center",
        ),
    )


# ----------------------------------------------------------------------
# Desktop Canvas & Rulers (Point Verb - Design Surface)
# ----------------------------------------------------------------------
def top_ruler() -> rx.Component:
    labels = ["0", "80", "160", "240", "320", "400", "480", "560", "640"]
    return rx.hstack(
        rx.box(width="24px", height="20px", border_right=f"1px solid {BORDER}", border_bottom=f"1px solid {BORDER}", background_color=SURFACE_2),
        rx.hstack(
            *[
                rx.box(
                    rx.text(lbl, size="1", color=TEXT_FAINT, font_size="10px", font_family="monospace"),
                    width="80px",
                    height="20px",
                    border_right=f"1px solid {BORDER}",
                    border_bottom=f"1px solid {BORDER}",
                    padding_left="2px",
                )
                for lbl in labels
            ],
            spacing="0",
            flex="1",
        ),
        width="100%",
        height="20px",
        background_color=SURFACE,
        spacing="0",
    )


def left_ruler() -> rx.Component:
    labels = ["0", "80", "160", "240", "320", "400"]
    return rx.vstack(
        *[
            rx.box(
                rx.text(lbl, size="1", color=TEXT_FAINT, font_size="10px", font_family="monospace"),
                height="80px",
                width="24px",
                border_bottom=f"1px solid {BORDER}",
                border_right=f"1px solid {BORDER}",
                padding_top="2px",
                padding_left="2px",
            )
            for lbl in labels
        ],
        spacing="0",
        width="24px",
        background_color=SURFACE,
    )


def canvas_selection_box() -> rx.Component:
    handle_style = {
        "width": "8px",
        "height": "8px",
        "background_color": SURFACE,
        "border": f"1.5px solid {ACCENT}",
        "position": "absolute",
        "border_radius": "2px",
        "z_index": "10",
    }
    return rx.box(
        # 8 resize handle square pills matching reference image SCR-20260812-dxgv.png
        rx.box(style={**handle_style, "top": "-4px", "left": "-4px"}),
        rx.box(style={**handle_style, "top": "-4px", "left": "calc(50% - 4px)"}),
        rx.box(style={**handle_style, "top": "-4px", "right": "-4px"}),
        rx.box(style={**handle_style, "top": "calc(50% - 4px)", "right": "-4px"}),
        rx.box(style={**handle_style, "bottom": "-4px", "right": "-4px"}),
        rx.box(style={**handle_style, "bottom": "-4px", "left": "calc(50% - 4px)"}),
        rx.box(style={**handle_style, "bottom": "-4px", "left": "-4px"}),
        rx.box(style={**handle_style, "top": "calc(50% - 4px)", "left": "-4px"}),
        # LIVE running projection of the document - creations dispatch Pulse events
        # back through the ledger (the 'mushroom' moment). Toggle to HTML below.
        rx.box(
            rx.cond(
                EditorState.runtime_toggle,
                rx.html(EditorState.html),
                _live_canvas(),
            ),
            width="100%",
            height="100%",
            overflow="auto",
        ),
        width=rx.cond(
            EditorState.device_frame == "mobile",
            "375px",
            rx.cond(EditorState.device_frame == "tablet", "768px", "88%"),
        ),
        height="80%",
        margin="20px auto",
        background_color=ACCENT_LIGHT,
        border=f"1.5px solid {ACCENT}",
        border_radius="6px",
        position="relative",
        box_shadow="0 4px 12px rgba(37, 99, 235, 0.08)",
        transition="width 0.2s ease-in-out",
    )


def _device_screen() -> rx.Component:
    """The document rendered inside a device's screen - white surface, scrollable."""
    return rx.box(
        rx.cond(
            EditorState.runtime_toggle,
            rx.html(EditorState.html),
            _live_canvas(),
        ),
        width="100%",
        height="100%",
        overflow="auto",
        background_color="#FFFFFF",
    )


def _device_frame() -> rx.Component:
    """Live canvas wrapped in a device bezel (desktop window / tablet / phone).

    Matches the FlutterFlow-style preview in the reference screenshot: the
    document renders inside a centered, native-looking device that switches
    with the toolbar's device-frame buttons. Desktop fills the canvas width
    (a monitor); tablet and phone are fixed portrait slabs centered on the
    dot grid. Bezel colors/radii track the valoric workbench tokens."""
    return rx.flex(
        rx.cond(
            EditorState.device_frame == "desktop",
            rx.vstack(
                # macOS-style title bar with traffic lights + slim address chip
                rx.hstack(
                    rx.box(width="9px", height="9px", border_radius="50%", background_color="#FF5F57"),
                    rx.box(width="9px", height="9px", border_radius="50%", background_color="#FEBC2E"),
                    rx.box(width="9px", height="9px", border_radius="50%", background_color="#28C840"),
                    rx.spacer(),
                    rx.box(
                        rx.text(EditorState.device_frame.upper(), size="1", color="#8C8C8C", font_family="monospace"),
                        padding="2px 12px",
                        border_radius="4px",
                        background_color="#E0E0E0",
                    ),
                    rx.spacer(),
                    spacing="2",
                    width="100%",
                    padding="8px 12px",
                    background_color="#ECECED",
                    border_radius="8px 8px 0 0",
                    align_items="center",
                ),
                rx.box(_device_screen(), width="100%", flex="1", border_radius="0 0 8px 8px"),
                width="100%",
                height="100%",
                spacing="0",
            ),
            rx.cond(
                EditorState.device_frame == "tablet",
                rx.box(
                    rx.box(
                        _device_screen(),
                        width="520px",
                        height="700px",
                        border="10px solid #2C2C35",
                        border_radius="18px",
                        overflow="hidden",
                        box_shadow="0 12px 40px rgba(0,0,0,0.18)",
                    ),
                    width="100%", height="100%", display="flex",
                    align_items="center", justify_content="center",
                ),
                # phone
                rx.box(
                    rx.box(
                        rx.box(width="40%", height="22px", background_color="#141414",
                               border_radius="0 0 12px 12px", margin="0 auto"),
                        _device_screen(),
                        rx.box(width="30%", height="4px", background_color="#3A3A45",
                               border_radius="4px", margin="6px auto"),
                        width="290px",
                        height="600px",
                        border="10px solid #141414",
                        border_radius="28px",
                        overflow="hidden",
                        display="flex",
                        flex_direction="column",
                        background_color="#FFFFFF",
                        box_shadow="0 12px 40px rgba(0,0,0,0.22)",
                    ),
                    width="100%", height="100%", display="flex",
                    align_items="center", justify_content="center",
                ),
            ),
        ),
        width="100%",
        height="100%",
        align_items="center",
        justify_content="center",
        overflow="auto",
    )


def _live_counter(row: LiveRow) -> rx.Component:
    """A running counter rendered as a live creation. Clicking +/- dispatches a
    Pulse event through the ledger; the count is a fold product, reflected in
    every projection. This is the 'mushroom' moment - the creation runs.

    We read ``count`` straight off the precomputed row dict (a plain value the
    state folded from the ledger) and do Var arithmetic on it - NEVER call
    ``EditorState.rt`` here, because a state *method* in render context is an
    EventSpec and does not support ``-``/``+``."""
    node_id = row.get("id", "")
    count = row.get("count", 0)
    return rx.vstack(
        rx.text(f"Count: {count}", size="2", color=ACCENT, font_weight="700"),
        rx.hstack(
            rx.button(
                "-",
                on_click=EditorState.pulse(node_id, {"count": count - 1}),
                size="1",
                style=BUTTON_SMALL,
            ),
            rx.button(
                "+",
                on_click=EditorState.pulse(node_id, {"count": count + 1}),
                size="1",
                style=BUTTON_ACCENT,
            ),
            rx.button(
                "reset",
                on_click=EditorState.reset_runtime(node_id),
                size="1",
                style=BUTTON_SMALL,
            ),
            spacing="2",
        ),
        spacing="2",
        align_items="center",
        padding="8px",
        border_radius="6px",
        border=f"1px solid {BORDER}",
        background_color=SURFACE,
    )


def _live_canvas() -> rx.Component:
    """The live, running projection of the document (replaces static HTML).

    `doc` is reactive state, so we never snapshot it into Python. The state
    precomputes ``live_rows`` - one flat list of plain-value dicts in render
    order - and we ``rx.foreach`` it, ``rx.cond`` on ``kind``. All reactive,
    no Python ``if`` over a Var. Running creations (the counter) re-read their
    count on every fold, so the live canvas is a projection of one document.

    Each row is wrapped in a selectable box: tapping an element on the canvas
    selects it (accent left-border + surface-2 fill), which populates the
    inspector - this is the "composing" interaction FlutterFlow gives you."""
    return rx.flex(
        rx.foreach(EditorState.live_rows, _selectable_row),
        direction="column",
        gap="2px",
        padding="16px",
        width="100%",
        min_height="100%",
    )


def _selectable_row(row: LiveRow) -> rx.Component:
    """Wrap one live row so it can be selected by tapping it on the canvas.

    ``row`` is a plain-value dict (built in state._live_row_for), including the
    node ``id``, so the click handler and selected-state test resolve at render
    time with no Python ``if`` over a reactive Var. Selected = accent left border
    + surface-2 background, mirroring the Content row pattern."""
    node_id = row.get("id", "")
    is_selected = EditorState.selected == node_id
    # The node's own layout/style, precomputed in state as per-prop scalar
    # strings ("" = unset). Applied here so an inspector edit (width/height/
    # opacity/radius/background/elevation/visibility) re-renders the canvas
    # live. Each is a row.get() Var - Reflex allows Vars as individual style
    # values. Selection chrome (border_left/background_color) is layered on top
    # so the accent left-border + surface-2 fill always win when selected.
    return rx.box(
        _live_row(row),
        on_click=EditorState.select(node_id),
        cursor="pointer",
        display=row.get("s_display"),
        opacity=row.get("s_opacity"),
        width=row.get("s_width"),
        height=row.get("s_height"),
        border_radius=row.get("s_radius"),
        padding=row.get("s_padding"),
        # selection chrome wins: selected -> surface-2; else the node's own bg
        # (which is "" when unset, leaving the canvas background showing).
        background_color=rx.cond(is_selected, SURFACE_2, row.get("s_bg")),
        box_shadow=row.get("s_shadow"),
        border_left=rx.cond(is_selected, f"2.5px solid {ACCENT}", "2.5px solid transparent"),
        _hover={"background_color": rx.cond(is_selected, SURFACE_2, "#F8FAFC")},
    )


def _live_row(row: LiveRow) -> rx.Component:
    """Render one precomputed live-row. ``rx.cond`` on ``kind`` picks the visual.

    ``row`` is a dict of PLAIN values (built in state._live_row_for), so this
    function only does .get() + rx.cond - no Python ``if``/arithmetic/``or`` on
    reactive values at compile time."""
    indent = row.get("indent", "0px")
    kind = row.get("kind", "")

    # --- running creation: the counter (the "mushroom" moment) ---
    # All other kinds are picked by rx.cond on the plain string ``kind``.
    return rx.cond(
        kind == "text",
        rx.box(
            rx.text(row.get("text", ""), size="2", color=TEXT, font_weight="400"),
            margin_left=indent,
        ),
        rx.cond(
            kind == "button",
            rx.box(
                rx.button(row.get("label", ""), style=BUTTON_ACCENT, size="1"),
                margin_left=indent,
                padding="2px 0",
            ),
            rx.cond(
                kind == "link",
                rx.box(
                    rx.link(row.get("text", ""), href=row.get("href", "#"), color=ACCENT, font_size="13px"),
                    margin_left=indent,
                ),
                rx.cond(
                    kind == "image",
                    rx.box(
                        rx.image(src=row.get("src", ""), alt=row.get("alt", ""), border_radius="6px", width="100%"),
                        margin_left=indent,
                        padding="2px 0",
                    ),
                    rx.cond(
                        kind == "hero",
                        rx.vstack(
                            rx.text(row.get("title", ""), size="6", color=TEXT, font_weight="700"),
                            rx.text(row.get("subtitle", ""), size="3", color=TEXT_DIM),
                            rx.button(row.get("cta", ""), style=BUTTON_ACCENT, size="2"),
                            spacing="3",
                            align_items="flex-start",
                            padding="24px 8px",
                            margin_left=indent,
                        ),
                        rx.cond(
                            kind == "nav",
                            rx.hstack(
                                rx.text(row.get("brand", ""), size="3", color=TEXT, font_weight="700"),
                                rx.text(row.get("links_text", ""), size="2", color=ACCENT, font_size="12px"),
                                justify_content="space-between",
                                padding="12px 16px",
                                background_color=SURFACE,
                                border_bottom=f"1px solid {BORDER}",
                                margin_left=indent,
                            ),
                            rx.cond(
                                kind == "divider",
                                rx.divider(border_color=BORDER, margin=f"8px 0 8px {indent}"),
                                rx.cond(
                                    kind == "spacer",
                                    rx.spacer(),
                                    rx.cond(
                                        kind == "counter",
                                        rx.box(
                                            _live_counter(row),
                                            margin_left=indent,
                                            padding="2px 0",
                                        ),
                                        # container / section / card: labeled structural block
                                        rx.box(
                                            rx.text(row.get("label", ""), size="1", color=TEXT_FAINT, font_weight="600"),
                                            margin_left=indent,
                                            padding="2px 0",
                                        ),
                                    ),
                                ),
                            ),
                        ),
                    ),
                ),
            ),
        ),
    )


def canvas_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="smartphone", size=16, color=ACCENT),
            rx.text(EditorState.canvas_title, size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            rx.badge(EditorState.device_frame, color_scheme="blue", variant="surface"),
            # Live <-> HTML projection toggle. Live = running creations that
            # dispatch Pulse events through the ledger; HTML = static artifact.
            rx.cond(
                EditorState.runtime_toggle,
                rx.button(
                    rx.icon(tag="code", size=12),
                    "HTML",
                    on_click=EditorState.set_runtime_toggle(False),
                    size="1",
                    style=BUTTON_SMALL,
                ),
                rx.button(
                    rx.icon(tag="play", size=12),
                    "Live",
                    on_click=EditorState.set_runtime_toggle(True),
                    size="1",
                    style=BUTTON_ACCENT,
                ),
            ),
            rx.cond(
                EditorState.is_traveling,
                rx.text(
                    EditorState.cursor,
                    size="1",
                    color=ACCENT,
                    font_weight="600",
                ),
                rx.badge("Live Fold", color_scheme="green", variant="soft"),
            ),
            width="100%",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            background_color=SURFACE,
            align_items="center",
        ),
        rx.box(
            _device_frame(),
            flex="1",
            width="100%",
            height="100%",
            background_color=CANVAS_BG,
            background_image="radial-gradient(#CBD5E1 1.2px, transparent 1.2px)",
            background_size="20px 20px",
            overflow="auto",
            padding="12px",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
    )


# ----------------------------------------------------------------------
# Document Surface (structural "back door" - IR tree, files, layers)
# ----------------------------------------------------------------------
def document_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="folder_tree", size=16, color=ACCENT),
            rx.text("Document", size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            rx.badge("IR", color_scheme="gray", variant="surface"),
            rx.text(EditorState.event_count, size="1", color=TEXT_FAINT, font_family="monospace"),
            width="100%",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            background_color=SURFACE,
            align_items="center",
        ),
        rx.scroll_area(
            rx.vstack(
                # Node tree / layers
                rx.text("LAYERS", size="1", color=TEXT_FAINT, font_weight="700", letter_spacing="0.05em", padding="8px 12px 2px 12px"),
                rx.foreach(EditorState.layer_rows, _layer_item),
                rx.divider(border_color=BORDER, margin="8px 0"),
                # Code projection (the fold -> target DS)
                rx.hstack(
                    rx.text("CODE", size="1", color=TEXT_FAINT, font_weight="700", letter_spacing="0.05em"),
                    rx.spacer(),
                    rx.badge(EditorState.design_system.upper(), color_scheme="gray", variant="surface"),
                    width="100%",
                    padding="4px 12px",
                ),
                rx.text(
                    EditorState.code,
                    size="1",
                    color=TEXT_DIM,
                    font_family="monospace",
                    white_space="pre",
                    padding="0 12px 12px 12px",
                ),
                align_items="start",
                width="100%",
                spacing="0",
            ),
            height="100%",
            padding="4px",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
    )


# ----------------------------------------------------------------------
# Content Surface (text-first - double-tap any text to edit it here)
# ----------------------------------------------------------------------
def content_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="text_cursor_input", size=16, color=ACCENT),
            rx.text("Content", size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            rx.badge("Text", color_scheme="gray", variant="surface"),
            width="100%",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            background_color=SURFACE,
            align_items="center",
        ),
        rx.scroll_area(
            rx.vstack(
                rx.foreach(
                    EditorState.content_rows,
                    _content_row,
                ),
                align_items="start",
                width="100%",
                spacing="0",
            ),
            height="100%",
            padding="4px",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
    )


# ----------------------------------------------------------------------
# Logic Surface (Wire Verb - Alan Turing Machine & Category Theory Graph)
# ----------------------------------------------------------------------
def _turing_cell(idx: int, symbol: str) -> rx.Component:
    is_head = EditorState.turing_head == idx
    return rx.box(
        rx.text(symbol, size="2", font_family="monospace", font_weight="700", color=rx.cond(is_head, "#FFFFFF", TEXT)),
        width="38px",
        height="38px",
        display="flex",
        align_items="center",
        justify_content="center",
        background_color=rx.cond(is_head, ACCENT, SURFACE),
        border=rx.cond(is_head, f"2px solid {ACCENT}", f"1px solid {BORDER}"),
        border_radius="6px",
        box_shadow=rx.cond(is_head, "0 0 10px rgba(37, 99, 235, 0.4)", "none"),
        transition="all 0.15s ease",
    )


def logic_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="cpu", size=16, color=ACCENT),
            rx.text("Alan Turing Automata & Category Theory Engine", size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            rx.badge("Wire Verb", color_scheme="purple", variant="surface"),
            width="100%",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            align_items="center",
        ),
        rx.vstack(
            # Category Theory Monad Graph
            rx.vstack(
                rx.hstack(
                    rx.icon(tag="git_merge", size=14, color=ACCENT),
                    rx.text("Category Theory Monad Graph (T = G ∘ F)", size="1", color=TEXT_DIM, font_weight="600"),
                    rx.spacer(),
                    rx.badge(EditorState.category_morphism, color_scheme="blue", variant="soft"),
                    width="100%",
                    align_items="center",
                ),
                rx.box(
                    rx.hstack(
                        # Object A
                        rx.box(
                            rx.text("Object A", size="1", color=TEXT_FAINT),
                            rx.text("Event Log [E]", size="1", color=TEXT, font_weight="600", font_family="monospace"),
                            padding="8px 12px",
                            border=f"1.5px solid {ACCENT}",
                            border_radius="6px",
                            background_color=SURFACE,
                        ),
                        rx.icon(tag="arrow_right", size=16, color=ACCENT),
                        # Functor F
                        rx.badge("F: Fold", color_scheme="purple", variant="solid"),
                        rx.icon(tag="arrow_right", size=16, color=ACCENT),
                        # Object B
                        rx.box(
                            rx.text("Object B", size="1", color=TEXT_FAINT),
                            rx.text("Document Tree", size="1", color=TEXT, font_weight="600", font_family="monospace"),
                            padding="8px 12px",
                            border=f"1.5px solid {ACCENT}",
                            border_radius="6px",
                            background_color=SURFACE,
                        ),
                        rx.icon(tag="arrow_right", size=16, color=ACCENT),
                        # Functor G
                        rx.badge("G: Emit IR", color_scheme="orange", variant="solid"),
                        rx.icon(tag="arrow_right", size=16, color=ACCENT),
                        # Object C
                        rx.box(
                            rx.text("Object C", size="1", color=TEXT_FAINT),
                            rx.text("Target UI (DOM)", size="1", color=TEXT, font_weight="600", font_family="monospace"),
                            padding="8px 12px",
                            border=f"1.5px solid {ACCENT}",
                            border_radius="6px",
                            background_color=SURFACE,
                        ),
                        spacing="2",
                        align_items="center",
                        justify_content="center",
                        width="100%",
                        padding="16px",
                    ),
                    background_color=SURFACE_2,
                    border=f"1px solid {BORDER}",
                    border_radius="6px",
                    width="100%",
                ),
                width="100%",
                spacing="2",
            ),
            rx.divider(border_color=BORDER),
            # Alan Turing Automata Tape
            rx.vstack(
                rx.hstack(
                    rx.icon(tag="cpu", size=14, color=ACCENT),
                    rx.text("Alan Turing Tape Automata", size="1", color=TEXT_DIM, font_weight="600"),
                    rx.spacer(),
                    rx.badge(f"State: {EditorState.turing_state}", color_scheme="purple", variant="solid"),
                    rx.button(
                        rx.icon(tag="step_forward", size=14),
                        "Step Tape ⏩",
                        style=BUTTON_ACCENT,
                        on_click=EditorState.step_turing_machine,
                    ),
                    width="100%",
                    align_items="center",
                ),
                rx.hstack(
                    _turing_cell(0, "B"),
                    _turing_cell(1, "1"),
                    _turing_cell(2, "0"),
                    _turing_cell(3, "1"),
                    _turing_cell(4, "1"),
                    _turing_cell(5, "0"),
                    _turing_cell(6, "B"),
                    spacing="2",
                    justify_content="center",
                    width="100%",
                    padding="16px",
                    background_color=SURFACE_2,
                    border=f"1px solid {BORDER}",
                    border_radius="6px",
                ),
                width="100%",
                spacing="2",
            ),
            padding="16px",
            width="100%",
            spacing="3",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
    )


# ----------------------------------------------------------------------
# Motion Surface (Interactive Cubic Bézier Curve GUI Canvas)
# ----------------------------------------------------------------------
def motion_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="activity", size=16, color=ACCENT),
            rx.text("Interactive Cubic Bézier Curve Engine", size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            rx.button(
                rx.cond(EditorState.is_playing_motion, rx.icon(tag="pause", size=14), rx.icon(tag="play", size=14)),
                rx.cond(EditorState.is_playing_motion, "Pause", "Play Scrub"),
                style=BUTTON_ACCENT,
                on_click=EditorState.toggle_play_motion,
            ),
            width="100%",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            align_items="center",
        ),
        rx.hstack(
            # Interactive SVG Bézier Canvas
            rx.vstack(
                rx.text("Live Cubic Bézier Canvas", size="1", color=TEXT_DIM, font_weight="600"),
                rx.box(
                    # Custom SVG element drawing baseline grid & curve path
                    rx.html(
                        f"""<svg width="280" height="180" viewBox="0 0 280 180" style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:8px;">
                          <!-- Grid baseline -->
                          <line x1="40" y1="160" x2="240" y2="40" stroke="#E2E8F0" stroke-dasharray="4 4" stroke-width="1.5" />
                          <line x1="40" y1="160" x2="40" y2="40" stroke="#CBD5E1" stroke-width="1" />
                          <line x1="40" y1="160" x2="240" y2="160" stroke="#CBD5E1" stroke-width="1" />
                          <!-- Control handle lines -->
                          <line x1="40" y1="160" x2="{EditorState.bezier_p1_cx}" y2="{EditorState.bezier_p1_cy}" stroke="#2563EB" stroke-dasharray="3 3" stroke-width="1.5" />
                          <line x1="240" y1="40" x2="{EditorState.bezier_p2_cx}" y2="{EditorState.bezier_p2_cy}" stroke="#7C3AED" stroke-dasharray="3 3" stroke-width="1.5" />
                          <!-- Curve Path -->
                          <path d="{EditorState.bezier_svg_path}" fill="none" stroke="#2563EB" stroke-width="3.5" />
                          <!-- Control Points P1 & P2 -->
                          <circle cx="{EditorState.bezier_p1_cx}" cy="{EditorState.bezier_p1_cy}" r="6" fill="#2563EB" stroke="#FFFFFF" stroke-width="2" />
                          <circle cx="{EditorState.bezier_p2_cx}" cy="{EditorState.bezier_p2_cy}" r="6" fill="#7C3AED" stroke="#FFFFFF" stroke-width="2" />
                          <!-- Start & End Points -->
                          <circle cx="40" cy="160" r="5" fill="#0F172A" />
                          <circle cx="240" cy="40" r="5" fill="#0F172A" />
                        </svg>"""
                    ),
                    width="280px",
                    height="180px",
                ),
                align_items="center",
                padding="12px",
            ),
            # Bézier Presets & Live Code Outputs (CSS & Flutter Dart)
            rx.vstack(
                rx.text("Bézier Curve Presets:", size="1", color=TEXT_DIM, font_weight="600"),
                rx.hstack(
                    rx.button("Ease", style=BUTTON_SMALL, on_click=EditorState.set_bezier_preset("ease")),
                    rx.button("Ease-In", style=BUTTON_SMALL, on_click=EditorState.set_bezier_preset("ease-in")),
                    rx.button("Ease-Out", style=BUTTON_SMALL, on_click=EditorState.set_bezier_preset("ease-out")),
                    rx.button("Spring", style=BUTTON_SMALL, on_click=EditorState.set_bezier_preset("bounce")),
                    rx.button("Anticipate", style=BUTTON_SMALL, on_click=EditorState.set_bezier_preset("anticipate")),
                    spacing="1",
                    flex_wrap="wrap",
                ),
                rx.divider(border_color=BORDER),
                rx.text("Live Target Code Representations:", size="1", color=TEXT_DIM, font_weight="600"),
                rx.box(
                    rx.vstack(
                        rx.hstack(
                            rx.badge("CSS", color_scheme="blue", variant="solid"),
                            rx.text(EditorState.cubic_bezier_code, size="1", color=TEXT, font_family="monospace", font_weight="600"),
                            align_items="center",
                            spacing="2",
                        ),
                        rx.hstack(
                            rx.badge("FLUTTER DART", color_scheme="purple", variant="solid"),
                            rx.text(EditorState.flutter_cubic_code, size="1", color=TEXT, font_family="monospace", font_weight="600"),
                            align_items="center",
                            spacing="2",
                        ),
                        spacing="2",
                        padding="10px 14px",
                    ),
                    background_color=SURFACE_2,
                    border=f"1px solid {BORDER}",
                    border_radius="6px",
                    width="100%",
                ),
                spacing="3",
                padding="12px",
                flex="1",
                align_items="start",
            ),
            width="100%",
            spacing="4",
            padding="8px",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
    )


# ----------------------------------------------------------------------
# Code Projection Panel (Target Framework Output)
# ----------------------------------------------------------------------
def code_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="code", size=16, color=ACCENT),
            rx.text("Code Projection", size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            rx.badge(EditorState.design_system.upper(), color_scheme="blue", variant="surface"),
            width="100%",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            align_items="center",
        ),
        rx.scroll_area(
            rx.text(
                EditorState.code,
                size="1",
                color=TEXT_DIM,
                font_family="monospace",
                white_space="pre",
            ),
            height="100%",
            padding="12px",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
    )


# ----------------------------------------------------------------------
# History Ledger Panel
# ----------------------------------------------------------------------
def _history_row(row: EventRow) -> rx.Component:
    return rx.hstack(
        rx.text(str(row.idx), size="1", color=TEXT_FAINT, width="24px", font_family="monospace"),
        rx.cond(
            row.writer == "human",
            rx.badge("human", color_scheme="blue", variant="soft"),
            rx.cond(
                row.writer == "golem",
                rx.badge("golem", color_scheme="purple", variant="soft"),
                rx.badge(row.writer, color_scheme="gray", variant="soft"),
            ),
        ),
        rx.text(row.kind, size="1", color=TEXT_DIM, font_family="monospace", width="52px"),
        rx.cond(row.node != "", rx.text(row.node, size="1", color=TEXT, font_family="monospace"), rx.text("(root)", size="1", color=TEXT_FAINT, font_family="monospace")),
        rx.spacer(),
        spacing="2",
        padding="6px 8px",
        border_bottom=f"1px solid {BORDER_SUBTLE}",
        width="100%",
        on_click=EditorState.history_goto(row.idx),
        cursor="pointer",
        _hover={"background_color": SURFACE_2},
    )


def history_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="history", size=16, color=ACCENT),
            rx.text("History Ledger", size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            rx.text(EditorState.event_count, size="1", color=TEXT_FAINT, font_family="monospace"),
            width="100%",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            align_items="center",
        ),
        rx.hstack(
            rx.button("◀ Back", style=BUTTON_SMALL, on_click=EditorState.history_back),
            rx.button("Forward ▶", style=BUTTON_SMALL, on_click=EditorState.history_forward),
            rx.button("Latest", style=BUTTON_SMALL, on_click=EditorState.history_latest),
            rx.spacer(),
            rx.button(rx.icon(tag="rotate_ccw", size=12), "Undo", style=BUTTON_SMALL, on_click=EditorState.undo),
            spacing="1",
            padding="6px 8px",
            border_bottom=f"1px solid {BORDER}",
            width="100%",
        ),
        rx.scroll_area(
            rx.vstack(
                rx.cond(
                    EditorState.event_count > 0,
                    rx.foreach(EditorState.history_rows, _history_row),
                    rx.text("No events yet - make an edit.", size="1", color=TEXT_FAINT, padding="16px"),
                ),
                align_items="start",
                width="100%",
                spacing="0",
            ),
            height="100%",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
        align_items="start",
    )


# ----------------------------------------------------------------------
# Agent Panel (Golem Chat & Proposal Gate)
# ----------------------------------------------------------------------
def _chat_bubble(msg: ChatMsg) -> rx.Component:
    return rx.cond(
        msg.role == "user",
        rx.box(
            rx.text(msg.text, size="1"),
            padding="6px 12px",
            border_radius="6px",
            max_width="85%",
            background_color=SURFACE_2,
            color=TEXT,
            margin_left="auto",
            border=f"1px solid {BORDER}",
        ),
        rx.cond(
            msg.role == "golem",
            rx.box(
                rx.text(msg.text, size="1"),
                padding="6px 12px",
                border_radius="6px",
                max_width="85%",
                background_color=ACCENT,
                color="#FFFFFF",
                margin_right="auto",
            ),
            rx.box(
                rx.text(msg.text, size="1"),
                padding="6px 12px",
                border_radius="6px",
                max_width="85%",
                background_color="transparent",
                color=TEXT_FAINT,
                font_style="italic",
            ),
        ),
    )


def agent_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="bot", size=16, color=ACCENT),
            rx.text("Golem Agent", size="2", color=ACCENT, font_weight="600"),
            rx.badge("Strict-TS Gate Active", color_scheme="blue", variant="surface"),
            spacing="2",
            padding="8px 12px",
            border_bottom=f"1px solid {BORDER}",
            width="100%",
            align_items="center",
        ),
        rx.scroll_area(
            rx.vstack(
                rx.cond(
                    EditorState.chat.length() > 0,
                    rx.vstack(
                        rx.foreach(EditorState.chat, _chat_bubble),
                        spacing="2",
                        padding="8px",
                        width="100%",
                        align_items="start",
                    ),
                    rx.vstack(
                        rx.text("The golem proposes typed changes.", size="1", color=TEXT_DIM),
                        rx.text('Try: "switch to flutter" · "bounce preset" · "step turing"', size="1", color=ACCENT, font_weight="500"),
                        rx.text('"add hero section" · "cargo p5 theme"', size="1", color=TEXT_FAINT),
                        spacing="2",
                        padding="12px",
                    ),
                ),
                width="100%",
                align_items="start",
            ),
            height="100%",
        ),
        rx.cond(
            EditorState.last_refusal != "",
            rx.box(
                rx.text(EditorState.last_refusal, size="1", color=DANGER),
                margin="0 8px 4px 8px",
                padding="6px 10px",
                background_color="#FEF2F2",
                border_radius="6px",
                border_left=f"3px solid {DANGER}",
            ),
        ),
        rx.cond(
            EditorState.can_accept,
            rx.hstack(
                rx.button(rx.icon(tag="check", size=14), "Accept Proposal", style=BUTTON_ACCENT, on_click=EditorState.accept_proposal),
                rx.button(rx.icon(tag="x", size=14), "Reject", style=BUTTON_SMALL, on_click=EditorState.reject_proposal),
                spacing="2",
                padding="0 8px 8px 8px",
            ),
        ),
        rx.divider(border_color=BORDER),
        rx.hstack(
            rx.input(
                placeholder="Ask the golem…",
                value=EditorState.chat_input,
                on_change=EditorState.set_chat_input,
                background_color=SURFACE_2,
                border=f"1px solid {BORDER}",
                color=TEXT,
                font_size="12px",
                padding="6px 10px",
                border_radius="6px",
                flex="1",
                _focus={"border_color": ACCENT, "outline": "none"},
            ),
            rx.button(
                rx.icon(tag="send", size=14),
                "Send",
                style=BUTTON_ACCENT,
                on_click=EditorState.send_chat,
            ),
            spacing="1",
            padding="8px",
            width="100%",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
    )


# ----------------------------------------------------------------------
# Generative Loop surface - autoresearch / dogfooding engine
#
# Stacked full-viewport scroll-snap views, each with a sticky header. The
# "SDF from day one" directive: every candidate renders as a soft-field
# geometric node - size, glow, and hue are continuous functions of its score
# (a signed-distance-field aesthetic: soft edges, no hard clipping, the node
# is a field, not a box). Every click yields an instant visual response
# (press-scale, glow pulse, live loss readout) before the state settles.
# Minimalist creation tools: one goal input, three buttons, one slider.
# Layout-constraint rules: nodes pack to a fluid grid; nothing scrolls within
# a view - you scroll to SWITCH views.
# ----------------------------------------------------------------------
def _sdf_node(c: dict, idx: int) -> rx.Component:
    """One candidate as a soft-field geometric token. Presentation fields
    (color/size/glow) are precomputed in state.loop_population, so this render
    fn only does .get() - no reactive-value branching at compile time."""
    return rx.box(
        rx.text(
            c.get("text", "?"),
            size="1",
            color="#FFFFFF",
            font_weight="500",
            text_align="center",
            no_wrap=False,
            overflow="hidden",
            text_overflow="ellipsis",
            font_size="11px",
            line_height="1.3",
        ),
        width=f"{c.get('size', 96)}px",
        height=f"{c.get('size', 96)}px",
        border_radius=f"{c.get('radius', 16)}px",
        background=c.get("background", "radial-gradient(circle at 35% 30%, rgb(60,70,180), rgba(15,23,42,0.82))"),
        box_shadow=c.get("box_shadow", "0 4px 8px -2px rgb(60,70,180)"),
        display="flex",
        align_items="center",
        justify_content="center",
        padding="8px",
        cursor="pointer",
        transition="transform 120ms ease, box-shadow 200ms ease, filter 120ms ease",
        _active={"transform": "scale(0.94)", "filter": "brightness(1.15)"},
        _hover={"transform": "scale(1.05)", "box_shadow": c.get("hover_shadow", "0 8px 16px -2px rgb(60,70,180)")},
        on_click=EditorState.select(c.get("id", "")),
        title=f"score {c.get('score', 0):.2f} · {c.get('mutation', '')}",
    )


def _snap_header(title: str, subtitle: str = "") -> rx.Component:
    """Sticky header bar for a snap-view."""
    return rx.hstack(
        rx.heading(title, size="2", color=TEXT, font_weight="700"),
        rx.cond(subtitle != "", rx.text(subtitle, size="1", color=TEXT_DIM)),
        rx.spacer(),
        position="sticky",
        top="0",
        z_index="10",
        padding="14px 20px",
        background_color="rgba(244,245,27,0.85)",
        backdrop_filter="blur(8px)",
        border_bottom=f"1px solid {BORDER_SUBTLE}",
        width="100%",
        align_items="center",
    )


def _section() -> dict:
    """Style for one full-viewport snap child (applied to the section vstack)."""
    return {
        "height": "100vh",
        "scroll_snap_align": "start",
        "overflow_y": "auto",
        "width": "100%",
        "flex_shrink": "0",
        "scrollSnapAlign": "start",
    }


def _panel_shell() -> dict:
    return {
        "background_color": SURFACE,
        "border_radius": "12px",
        "border": f"1px solid {BORDER}",
        "box_shadow": "0 1px 3px 0 rgba(0,0,0,0.05)",
    }


def loop_panel() -> rx.Component:
    """The generative loop, as a stacked scroll-snap surface.

    Five views, each a full viewport: Goal & Controls -> Population (SDF nodes)
    -> Best Spotlight -> Loss Curve -> Lineage. Scroll switches views; headers
    stick. Every control gives instant feedback (press-scale + toast + live loss).
    """
    return rx.el.div(
        # ---- View 1: Goal & Controls ----
        rx.vstack(
            _snap_header("Goal & Controls", "seed the loop · every click responds instantly"),
            rx.vstack(
                rx.text("$40 tomorrow", size="1", color=ACCENT, font_weight="700", letter_spacing="0.04em"),
                rx.text(
                    "What must this loop earn to be worth paying for?",
                    size="1",
                    color=TEXT_DIM,
                ),
                rx.hstack(
                    rx.input(
                        placeholder="e.g. build a tool that structures intent",
                        value=EditorState.loop_goal,
                        on_change=EditorState.set_loop_goal,
                        flex="1",
                        background_color=BG,
                        border=f"1px solid {BORDER}",
                        color=TEXT,
                        font_size="13px",
                        padding="8px 12px",
                        border_radius="6px",
                        _focus={"border_color": ACCENT, "outline": "none"},
                    ),
                    rx.button(
                        rx.icon(tag="play", size=14),
                        "Run",
                        style=BUTTON_ACCENT,
                        on_click=EditorState.loop_run,
                    ),
                    rx.button(
                        rx.icon(tag="skip_forward", size=14),
                        "Step",
                        style=BUTTON_SMALL,
                        on_click=EditorState.loop_step,
                    ),
                    rx.button(
                        rx.icon(tag="rotate_ccw", size=14),
                        "Reset",
                        style=BUTTON_SMALL,
                        on_click=EditorState.loop_reset,
                    ),
                    spacing="2",
                    width="100%",
                ),
                rx.cond(
                    EditorState.loop_generation == 0,
                    rx.button(
                        rx.icon(tag="zap", size=14),
                        "Seed Gen 0",
                        style={**BUTTON_SMALL, "border_color": ACCENT, "color": ACCENT},
                        on_click=EditorState.loop_init,
                    ),
                ),
                rx.divider(border_color=BORDER),
                # Live readouts
                rx.hstack(
                    rx.box(
                        rx.text("LOSS", size="1", color=TEXT_FAINT, letter_spacing="0.05em"),
                        rx.text(EditorState.loop_loss, size="3", color=ACCENT, font_weight="700", font_family="monospace"),
                        padding="10px 14px",
                        background_color=BG,
                        border_radius="6px",
                        border=f"1px solid {BORDER}",
                        flex="1",
                    ),
                    rx.box(
                        rx.text("GEN", size="1", color=TEXT_FAINT, letter_spacing="0.05em"),
                        rx.text(EditorState.loop_generation, size="3", color=TEXT, font_weight="700", font_family="monospace"),
                        padding="10px 14px",
                        background_color=BG,
                        border_radius="6px",
                        border=f"1px solid {BORDER}",
                        flex="1",
                    ),
                    rx.box(
                        rx.text("POP", size="1", color=TEXT_FAINT, letter_spacing="0.05em"),
                        rx.text(EditorState.loop_population.length(), size="3", color=TEXT, font_weight="700", font_family="monospace"),
                        padding="10px 14px",
                        background_color=BG,
                        border_radius="6px",
                        border=f"1px solid {BORDER}",
                        flex="1",
                    ),
                    spacing="2",
                    width="100%",
                ),
                rx.hstack(
                    rx.text(f"engine: {EditorState.loop_proposer_name} · {EditorState.loop_reward_name}", size="1", color=TEXT_FAINT),
                    rx.spacer(),
                    rx.text("seeded · deterministic", size="1", color=TEXT_FAINT),
                    width="100%",
                ),
                # Constraint tuners (minimalist - the three that matter)
                rx.vstack(
                    rx.hstack(
                        rx.text(f"population {EditorState.loop_pop_size}", size="1", color=TEXT_DIM),
                        rx.spacer(),
                        rx.text(f"gens {EditorState.loop_gens}", size="1", color=TEXT_DIM),
                        width="100%",
                    ),
                    spacing="1",
                    padding="10px 14px",
                    background_color=BG,
                    border_radius="6px",
                    border=f"1px solid {BORDER}",
                    width="100%",
                ),
                spacing="3",
                padding="8px 20px 20px 20px",
                width="100%",
            ),
            style=_section(),
        ),
        # ---- View 2: Population (SDF geometric nodes) ----
        rx.vstack(
            _snap_header("Population", "each node is a field · size & glow = score"),
            rx.flex(
                rx.foreach(EditorState.loop_population, _sdf_node),
                flex_wrap="wrap",
                gap="12px",
                padding="20px",
                width="100%",
                align_items="center",
                justify_content="center",
            ),
            rx.cond(
                EditorState.loop_population.length() == 0,
                rx.vstack(
                    rx.icon(tag="zap", size=28, color=TEXT_FAINT),
                    rx.text("No population yet.", size="2", color=TEXT_DIM),
                    rx.text("Seed Gen 0 in the Goal view, then scroll down.", size="1", color=TEXT_FAINT),
                    spacing="2",
                    align_items="center",
                    padding="40px",
                ),
            ),
            style=_section(),
        ),
        # ---- View 3: Best Spotlight ----
        rx.vstack(
            _snap_header("Best Question", "the fittest candidate - the loop's current answer"),
            rx.vstack(
                rx.cond(
                    EditorState.loop_best,
                    rx.vstack(
                        rx.box(
                            rx.text(
                                EditorState.loop_best.get("text", ""),
                                size="3",
                                color="#FFFFFF",
                                font_weight="600",
                                text_align="center",
                            ),
                            padding="28px",
                            background=f"radial-gradient(circle at 50% 0%, {EditorState.loop_best.get('color', 'rgb(60,70,180)')}, rgba(15,23,42,0.9))",
                            border_radius="6px",
                            box_shadow=f"0 8px 32px -8px {EditorState.loop_best.get('color', 'rgb(60,70,180)')}",
                            width="100%",
                        ),
                        rx.hstack(
                            rx.badge(f"score {EditorState.loop_best.get('score',0):.2f}", color_scheme="green", variant="surface"),
                            rx.badge(EditorState.loop_best.get("mutation", ""), color_scheme="gray", variant="surface"),
                            rx.badge(f"gen {EditorState.loop_best.get('generation',0)}", color_scheme="blue", variant="surface"),
                            spacing="2",
                        ),
                        # feature breakdown
                        rx.grid(
                            rx.foreach(
                                EditorState.loop_best_features,
                                lambda feat: rx.box(
                                    rx.text(feat.get("name", ""), size="1", color=TEXT_FAINT),
                                    rx.text(f"{feat.get('value', 0):.2f}", size="2", color=TEXT, font_weight="600", font_family="monospace"),
                                    padding="8px 12px",
                                    background_color=BG,
                                    border_radius="6px",
                                    border=f"1px solid {BORDER}",
                                ),
                            ),
                            columns="5",
                            spacing="2",
                            width="100%",
                        ),
                        spacing="3",
                        padding="20px",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Nothing evolved yet.", size="2", color=TEXT_DIM),
                        rx.text("Run the loop to find the best question.", size="1", color=TEXT_FAINT),
                        spacing="2",
                        padding="40px",
                        align_items="center",
                    ),
                ),
                width="100%",
            ),
            style=_section(),
        ),
        # ---- View 4: Loss Curve ----
        rx.vstack(
            _snap_header("Loss Curve", "reward rising, loss falling, across generations"),
            rx.vstack(
                rx.cond(
                    EditorState.loop_history.length() > 0,
                    rx.box(
                        rx.html(EditorState.loop_loss_svg),
                        padding="20px",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("No history yet.", size="2", color=TEXT_DIM),
                        rx.text("Run the loop to chart the curve.", size="1", color=TEXT_FAINT),
                        spacing="2",
                        padding="40px",
                        align_items="center",
                    ),
                ),
                width="100%",
            ),
            style=_section(),
        ),
        # ---- View 5: Lineage ----
        rx.vstack(
            _snap_header("Lineage", "how the population breeds - mutation & crossover"),
            rx.vstack(
                rx.foreach(
                    EditorState.loop_population,
                    lambda c, i: rx.hstack(
                        rx.text(c.get("id", ""), size="1", color=ACCENT, font_family="monospace", width="72px"),
                        rx.cond(
                            c.get("has_parents"),
                            rx.text(c.get("parent_label", "← "), size="1", color=TEXT_DIM),
                            rx.text("← seed", size="1", color=TEXT_FAINT),
                        ),
                        rx.spacer(),
                        rx.badge(c.get("mutation", ""), color_scheme="gray", variant="surface", size="1"),
                        rx.text(f"{c.get('score',0):.2f}", size="1", color=TEXT, font_family="monospace", width="44px"),
                        width="100%",
                        padding="6px 14px",
                        border_bottom=f"1px solid {BORDER_SUBTLE}",
                        align_items="center",
                    ),
                ),
                padding="12px 8px",
                width="100%",
            ),
            style=_section(),
        ),
        spacing="0",
        width="100%",
        height="100%",
        overflow_y="scroll",
        scroll_behavior="smooth",
        background_color=BG,
        style={"scrollSnapType": "y mandatory"},
    )


def _wound_incumbent() -> rx.Component:
    """The 'before' side: a traditional agent that bills for every failure. Red,
    breaking, a climbing failure meter. This is who we undercut."""
    broken = [
        ("const page = await generate()", False),
        ("page.apply(theme)", False),
        ("  ✗ TypeError: theme.layout is undefined", True),
        ("  ✗ 3 retries billed - $0.42", True),
        ("const hero = page.section('hero')", False),
        ("hero.text = title", False),
        ("  ✗ Render crash (overflow)", True),
        ("  ✗ re-render billed - $0.18", True),
    ]
    lines = [
        rx.text(
            src,
            size="1",
            color=DANGER if is_err else TEXT_DIM,
            font_family="monospace",
            text_decoration="line-through" if is_err else "none",
            opacity="0.55" if is_err else "1",
        )
        for src, is_err in broken
    ]
    return rx.vstack(
        rx.hstack(
            rx.text("INCUMBENT", size="1", color=DANGER, font_weight="800", letter_spacing="0.06em"),
            rx.spacer(),
            rx.text("generator · bills per call", size="1", color=TEXT_FAINT),
            width="100%",
        ),
        rx.divider(border_color=DANGER, opacity="0.4", margin="6px 0"),
        rx.box(
            rx.vstack(*lines, spacing="1", align_items="flex_start"),
            background_color=BG,
            border_radius="6px",
            padding="10px",
            border=f"1px solid {DANGER}22",
            width="100%",
        ),
        rx.vstack(
            rx.hstack(
                rx.text("failures billed", size="1", color=TEXT_DIM),
                rx.spacer(),
                rx.text("14", size="3", color=DANGER, font_weight="800"),
                width="100%",
            ),
            rx.box(
                height="6px",
                width="100%",
                border_radius="2px",
                background_color=SURFACE_2,
                margin="4px 0",
                overflow="hidden",
            ),
            rx.hstack(
                rx.text("cost", size="1", color=TEXT_DIM),
                rx.spacer(),
                rx.text("$2.86", size="3", color=DANGER, font_weight="800"),
                width="100%",
            ),
            rx.text("each crash entered the ledger and was charged", size="1", color=TEXT_FAINT),
            spacing="1",
            padding="8px",
            border_radius="6px",
            border=f"1px solid {DANGER}33",
            background_color=SURFACE,
            width="100%",
            margin_top="10px",
        ),
        spacing="2",
        align_items="flex_start",
        padding="14px",
        width="100%",
        height="100%",
        overflow_y="scroll",
    )


def _wound_valoric() -> rx.Component:
    """The 'after' side: Valoric. Failures are refused by name at the grammar gate -
    they never reach the ledger, so they are never billable. Green, still."""
    return rx.vstack(
        rx.hstack(
            rx.text("VALORIC", size="1", color=ACCENT, font_weight="800", letter_spacing="0.06em"),
            rx.spacer(),
            rx.text("compiler · failures unrepresentable", size="1", color=TEXT_FAINT),
            width="100%",
        ),
        rx.divider(border_color=ACCENT, opacity="0.4", margin="6px 0"),
        rx.box(
            rx.vstack(
                rx.text("grammar(IR) → fold(ledger) → projection", size="1", color=TEXT, font_family="monospace"),
                rx.text("event Add(node='root', child='n_hero')  ✓ accepted", size="1", color=ACCENT, font_family="monospace"),
                rx.text("event Set(node='n_hero', title=1024)       - refused (type)", size="1", color=TEXT_FAINT, font_family="monospace"),
                rx.text("event Pulse(node='n_counter', count=1)     ✓ accepted", size="1", color=ACCENT, font_family="monospace"),
                spacing="1",
                align_items="flex_start",
            ),
            background_color=BG,
            border_radius="6px",
            padding="10px",
            border=f"1px solid {ACCENT}22",
            width="100%",
        ),
        rx.vstack(
            rx.hstack(
                rx.text("failures billed", size="1", color=TEXT_DIM),
                rx.spacer(),
                rx.text(
                    EditorState.refused_count,
                    size="3",
                    color=ACCENT,
                    font_weight="800",
                ),
                width="100%",
            ),
            rx.box(
                height="6px",
                width="100%",
                border_radius="2px",
                background_color=ACCENT,
                margin="4px 0",
            ),
            rx.hstack(
                rx.text("cost", size="1", color=TEXT_DIM),
                rx.spacer(),
                rx.text("$0.00", size="3", color=ACCENT, font_weight="800"),
                width="100%",
            ),
            rx.text("refused by name - never entered the ledger", size="1", color=TEXT_FAINT),
            spacing="1",
            padding="8px",
            border_radius="6px",
            border=f"1px solid {ACCENT}33",
            background_color=SURFACE,
            width="100%",
            margin_top="10px",
        ),
        rx.text("the document", size="1", color=TEXT_DIM, font_weight="700", margin_top="10px"),
        _live_canvas(),
        spacing="2",
        align_items="flex_start",
        padding="14px",
        width="100%",
        height="100%",
        overflow_y="scroll",
    )


def wound_panel() -> rx.Component:
    """The wound split-screen: incumbent (red, breaking, bills for every failure) on
    the left, Valoric (green, failures refused-by-name so billed: 0) on the right.
    This is the investable thesis - you cannot be billed for a failure, because a
    failure is unrepresentable as work. The meter is the product."""
    return rx.hstack(
        rx.box(
            _wound_incumbent(),
            width="50%",
            height="100%",
            border_right=f"1px solid {BORDER}",
        ),
        rx.box(
            _wound_valoric(),
            width="50%",
            height="100%",
        ),
        spacing="0",
        width="100%",
        height="100%",
        background_color=BG,
        overflow_x="hidden",
    )


def _loss_svg(svg: str) -> rx.Component:
    """Drop the prebuilt loss-curve SVG string into the page. The string is a
    computed state var (all the math runs there on the real GenStats list), so
    this is just rx.html - no Python branching over a Var at compile time."""
    return rx.html(svg)


# ----------------------------------------------------------------------
# Bottom Rail Container (History + Golem + Code Projection + Collapse Toggle)
# ----------------------------------------------------------------------
def _history_chip(row: EventRow) -> rx.Component:
    """One compact history event chip for the bottom strip (newest-first)."""
    return rx.hstack(
        rx.cond(
            row.writer == "human",
            rx.box(width="5px", height="5px", border_radius="50%", background_color=ACCENT),
            rx.cond(
                row.writer == "golem",
                rx.box(width="5px", height="5px", border_radius="50%", background_color=GOLEM),
                rx.box(width="5px", height="5px", border_radius="50%", background_color=TEXT_FAINT),
            ),
        ),
        rx.text(row.kind, size="1", color=TEXT_DIM, font_family="monospace"),
        rx.cond(row.node != "", rx.text(row.node, size="1", color=TEXT, font_family="monospace")),
        spacing="1",
        padding="3px 8px",
        border_radius=R_M,
        border=f"1px solid {BORDER}",
        background_color=SURFACE,
        on_click=EditorState.history_goto(row.idx),
        cursor="pointer",
        _hover={"background_color": SURFACE_2},
        align_items="center",
        white_space="nowrap",
    )


def bottom_rail() -> rx.Component:
    """The builder's bottom surface - the AI chat panel.

    The chat panel is the primary action surface. The user types a prompt,
    the golem proposes typed edits through the grammar gate, and the user
    accepts or rejects.

    Layout:
      • Chat history (scrollable list of messages)
      • Quick actions (generate, import, clear)
      • Prompt input with scope/length controls
      • Diff strip (golem proposals with accept/reject)
    """
    return rx.vstack(
        # --- Chat history ---
        rx.cond(
            EditorState.chat.length() > 0,
            rx.scroll_area(
                rx.vstack(
                    rx.foreach(EditorState.chat, _chat_message),
                    spacing="2",
                    padding="8px 12px",
                    width="100%",
                    align_items="start",
                ),
                height="120px",
                width="100%",
                scroll_direction="vertical",
            ),
        ),
        # --- Quick action buttons ---
        rx.hstack(
            rx.button(
                rx.icon(tag="sparkles", size=12),
                "Generate",
                style=BUTTON_SMALL,
                on_click=EditorState.send_chat,
            ),
            rx.button(
                rx.icon(tag="file_code_2", size=12),
                "Import",
                style=BUTTON_SMALL,
                on_click=EditorState.open_import_modal,
            ),
            rx.button(
                rx.icon(tag="trash_2", size=12),
                "Clear",
                style=BUTTON_SMALL,
                on_click=EditorState.clear_chat,
            ),
            rx.spacer(),
            rx.cond(
                EditorState.golem_busy,
                rx.spinner(size="1", color=ACCENT),
                rx.box(),
            ),
            spacing="2",
            padding="4px 12px",
            width="100%",
            background_color=SURFACE,
            border_top=f"1px solid {BORDER}",
            align_items="center",
        ),
        # --- Diff strip (showcases generation + diffing) ---
        rx.cond(
            EditorState.can_accept,
            rx.hstack(
                rx.icon(tag="git_merge", size=14, color=ACCENT),
                rx.text("Proposal", size="1", color=ACCENT, font_weight="700", letter_spacing="0.05em"),
                rx.text(EditorState.proposal_summary, size="1", color=TEXT),
                rx.spacer(),
                rx.button(rx.icon(tag="check", size=13), "Accept", style=BUTTON_ACCENT, on_click=EditorState.accept_proposal),
                rx.button(rx.icon(tag="x", size=13), "Reject", style=BUTTON_SMALL, on_click=EditorState.reject_proposal),
                spacing="2",
                padding="5px 12px",
                width="100%",
                background_color=SURFACE,
                border_top=f"1px solid {BORDER}",
                align_items="center",
            ),
        ),
        # --- Prompt input (always visible, text first) ---
        rx.hstack(
            rx.text_area(
                placeholder="Describe what you want to build...",
                value=EditorState.chat_input,
                on_change=EditorState.set_chat_input,
                background_color=SURFACE,
                border=f"1px solid {BORDER}",
                color=TEXT,
                font_size="12px",
                padding="8px 10px",
                border_radius=R_M,
                flex="1",
                rows="2",
                _focus={"border_color": ACCENT, "outline": "none"},
            ),
            rx.cond(
                EditorState.can_accept,
                rx.button(rx.icon(tag="check", size=14), "Accept", style=BUTTON_ACCENT, on_click=EditorState.accept_proposal),
                rx.button(
                    rx.icon(tag="send", size=14),
                    "Send",
                    style=BUTTON_ACCENT,
                    on_click=EditorState.send_chat,
                ),
            ),
            spacing="2",
            padding="6px 12px",
            width="100%",
            background_color=SURFACE,
            border_top=f"1px solid {BORDER}",
            align_items="center",
        ),
        spacing="0",
        width="100%",
    )


def _chat_message(msg: ChatMsg) -> rx.Component:
    """Render one chat message bubble."""
    is_user = msg.role == "user"
    is_golem = msg.role == "golem"
    
    return rx.box(
        rx.text(msg.text, size="1", color=TEXT),
        background_color=rx.cond(is_user, ACCENT_LIGHT, rx.cond(is_golem, "#FFF8E1", SURFACE_2)),
        border_radius=rx.cond(is_user, "8px 2px 8px 8px", rx.cond(is_golem, "2px 8px 8px 8px", "4px")),
        padding="6px 10px",
        max_width="85%",
        align_self=rx.cond(is_user, "end", "start"),
        margin_left=rx.cond(is_user, "auto", "0"),
        margin_right=rx.cond(is_user, "0", "auto"),
    )


# ----------------------------------------------------------------------
# The Complete Workbench Surface (Strict One-Pager Guarantee)
# ----------------------------------------------------------------------
def workbench() -> rx.Component:
    active_center_canvas = rx.cond(
        EditorState.mode == "document",
        document_panel(),
        rx.cond(
            EditorState.mode == "content",
            content_panel(),
            canvas_panel(),  # "design" (default) = visual canvas
        ),
    )

    return rx.vstack(
        toolbar(),
        rx.cond(
            EditorState.tiling_mode == "single",
            # Single Mode: Full active canvas view
            rx.box(active_center_canvas, width="100%", flex="1", padding="8px"),
            rx.cond(
                EditorState.tiling_mode == "split",
                # Split Mode: Dual layout (Canvas 50% | Code & Inspector 50%)
                rx.hstack(
                    rx.box(active_center_canvas, width="50%", height="100%"),
                    rx.vstack(
                        rx.box(inspector_panel(), height="50%", width="100%"),
                        rx.box(code_panel(), height="50%", width="100%"),
                        spacing="2",
                        height="100%",
                        width="50%",
                    ),
                    spacing="2",
                    padding="8px",
                    flex="1",
                    width="100%",
                ),
                rx.cond(
                    EditorState.tiling_mode == "grid",
                    # Grid Mode: 2x2 Tiled Windows
                    rx.vstack(
                        rx.hstack(
                            rx.box(active_center_canvas, width="50%", height="100%"),
                            rx.box(inspector_panel(), width="50%", height="100%"),
                            spacing="2",
                            height="50%",
                            width="100%",
                        ),
                        rx.hstack(
                            rx.box(history_panel(), width="50%", height="100%"),
                            rx.box(agent_panel(), width="50%", height="100%"),
                            spacing="2",
                            height="50%",
                            width="100%",
                        ),
                        spacing="2",
                        padding="8px",
                        flex="1",
                        width="100%",
                    ),
                    # Default / Half / Suite Mode: classic 3-pane + bottom bar
                    # (matches the FlutterFlow-style reference screenshot)
                    rx.vstack(
                        rx.hstack(
                            rx.box(layers_panel(), width="240px", height="100%"),
                            rx.box(active_center_canvas, flex="1", height="100%", padding="8px"),
                            rx.box(inspector_panel(), width="260px", height="100%"),
                            spacing="0",
                            padding="0",
                            flex="1",
                            width="100%",
                            align_items="stretch",
                        ),
                        rx.box(
                            bottom_rail(),
                            width="100%",
                        ),
                        spacing="0",
                        flex="1",
                        width="100%",
                    ),
                ),
            ),
        ),
        _import_modal(),
        width="100%",
        height="100vh",
        overflow="hidden",
        background_color=BG,
        spacing="0",
    )


# ----------------------------------------------------------------------
# Import Modal - Brownfield Diffing
# ----------------------------------------------------------------------
IMPORT_MODAL_STYLE = {
    "background_color": SURFACE,
    "border_radius": "8px",
    "border": f"1px solid {BORDER}",
    "box_shadow": "0 8px 32px rgba(0,0,0,0.18)",
    "padding": "0",
}


def _import_modal() -> rx.Component:
    return rx.cond(
        EditorState.show_import_modal,
        # Modal overlay
        rx.box(
            # Backdrop
            rx.box(
                position="fixed", top="0", left="0", right="0", bottom="0",
                background_color="rgba(0,0,0,0.4)", z_index="100",
                on_click=EditorState.close_import_modal,
            ),
            # Modal content
            rx.box(
                rx.vstack(
                    # Header
                    rx.hstack(
                        rx.icon(tag="file_code_2", size=16, color=ACCENT),
                        rx.text("Import Existing Code", size="3", color=TEXT, font_weight="700"),
                        rx.spacer(),
                        rx.button(
                            rx.icon(tag="x", size=14),
                            style=BUTTON_SMALL,
                            on_click=EditorState.close_import_modal,
                        ),
                        width="100%",
                        padding="12px 16px",
                        border_bottom=f"1px solid {BORDER}",
                        align_items="center",
                    ),
                    # Body
                    rx.vstack(
                        rx.text(
                            "Paste HTML/JSX below. The parser extracts structure and proposes it as typed events.",
                            size="1", color=TEXT_DIM,
                        ),
                        rx.text_area(
                            placeholder='<div>\n  <h1>Hello World</h1>\n  <p>Imported from existing code.</p>\n  <button>Click me</button>\n</div>',
                            value=EditorState.imported_code,
                            on_change=EditorState.set_imported_code,
                            background_color=SURFACE,
                            border=f"1px solid {BORDER}",
                            color=TEXT,
                            font_family="monospace",
                            font_size="12px",
                            padding="10px",
                            border_radius=R_M,
                            rows="10",
                            width="100%",
                            _focus={"border_color": ACCENT, "outline": "none"},
                        ),
                        # Diff summary
                        rx.cond(
                            EditorState.import_diff_summary != "",
                            rx.box(
                                rx.hstack(
                                    rx.icon(tag="git_compare", size=14, color=ACCENT),
                                    rx.text(
                                        EditorState.import_diff_summary,
                                        size="1", color=ACCENT, font_weight="500",
                                    ),
                                    spacing="2",
                                    align_items="center",
                                ),

                                padding="8px 12px",
                                background_color=ACCENT_LIGHT,
                                border_radius=R_M,
                                width="100%",
                            ),
                        ),
                        spacing="3",
                        padding="16px",
                        width="100%",
                    ),
                    # Footer
                    rx.hstack(
                        rx.cond(
                            EditorState.import_busy,
                            rx.spinner(size="1", color=ACCENT),
                            rx.box(),
                        ),
                        rx.spacer(),
                        rx.button(
                            rx.icon(tag="x", size=13),
                            "Cancel",
                            style=BUTTON_SMALL,
                            on_click=EditorState.close_import_modal,
                        ),
                        rx.cond(
                            EditorState.import_parsed_events.length() > 0,
                            rx.hstack(
                                rx.button(
                                    rx.icon(tag="x", size=13),
                                    "Reject",
                                    style=BUTTON_SMALL,
                                    on_click=EditorState.reject_import,
                                ),
                                rx.button(
                                    rx.icon(tag="check", size=13),
                                    "Accept",
                                    style=BUTTON_ACCENT,
                                    on_click=EditorState.apply_import,
                                ),
                                spacing="2",
                            ),
                            rx.button(
                                rx.icon(tag="play", size=13),
                                "Parse",
                                style=BUTTON_ACCENT,
                                on_click=EditorState.parse_import,
                            ),
                        ),
                        spacing="2",
                        padding="12px 16px",
                        border_top=f"1px solid {BORDER}",
                        width="100%",
                        align_items="center",
                    ),
                    spacing="0",
                    width="600px",
                    max_width="90vw",
                    max_height="80vh",
                ),
                position="fixed",
                top="50%", left="50%",
                transform="translate(-50%, -50%)",
                z_index="101",
                style=IMPORT_MODAL_STYLE,
            ),
            position="fixed", top="0", left="0", right="0", bottom="0",
            z_index="100",
            display="flex",
            align_items="center",
            justify_content="center",
        ),
    )
