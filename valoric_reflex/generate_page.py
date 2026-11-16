"""Generate page - the heart of Valoric Studio.

Users describe what they want. The AI generates a live, interactive layout.
This page wires together all four layers of the onion architecture.
"""

from __future__ import annotations

import sys
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from valoric_reflex.generative.gen_state import GenerativeState
from valoric_reflex.generative.renderers import render_block
from valoric_reflex.generative.export import layout_to_html
from valoric_reflex.generative.spatial import CONSTRAINTS

# ----------------------------------------------------------------------
# Design tokens
# ----------------------------------------------------------------------
BG = "#F5F5F5"
SURFACE = "#FFFFFF"
SURFACE_2 = "#EBEBEB"
BORDER = "#E0E0E0"
TEXT = "#141414"
TEXT_DIM = "#575757"
TEXT_FAINT = "#8C8C8C"
ACCENT = "#0D82F5"
ACCENT_LIGHT = "#EDF5FF"
GOLEM = "#E8A200"
ALIVE = "#14AE5C"


# ----------------------------------------------------------------------
# Quick-start prompts (label, handler method name)
# ----------------------------------------------------------------------
_QUICK_PROMPTS = [
    ("SaaS Landing", "prompt_saas"),
    ("Analytics Dashboard", "prompt_dashboard"),
    ("Signup Flow", "prompt_signup"),
    ("Project Manager", "prompt_project"),
    ("CRM Pipeline", "prompt_crm"),
    ("Pricing Page", "prompt_pricing"),
]


# ----------------------------------------------------------------------
# Page components
# ----------------------------------------------------------------------

def _header() -> rx.Component:
    """Page header with nav."""
    return rx.hstack(
        rx.link(
            rx.hstack(
                rx.box(width="20px", height="20px", bg=ACCENT, border_radius="4px"),
                rx.text("Valoric", size="3", font_weight="700", color=TEXT),
                spacing="2",
                align_items="center",
            ),
            href="/",
        ),
        rx.spacer(),
        rx.link(rx.text("Gallery", size="2", color=TEXT_DIM), href="/"),
        rx.link(rx.text("Studio", size="2", color=TEXT_DIM), href="/studio"),
        rx.link(rx.text("Generate", size="2", color=ACCENT, font_weight="600"), href="/generate"),
        spacing="4",
        align_items="center",
        width="100%",
        padding="12px 24px",
        bg=SURFACE,
        border_bottom=f"1px solid {BORDER}",
        position="sticky",
        top="0",
        z_index="10",
    )


def _prompt_input() -> rx.Component:
    """The prompt input area."""
    return rx.vstack(
        rx.heading("What do you want to build?", size="7", color=TEXT),
        rx.text(
            "Describe your app in plain language. Valoric generates a complete, "
            "interactive layout powered by AI.",
            size="3", color=TEXT_DIM,
        ),
        rx.hstack(
            rx.text_area(
                placeholder="A SaaS landing page for an AI writing tool...",
                value=GenerativeState.prompt,
                on_change=GenerativeState.set_prompt,
                rows="3",
                width="100%",
                bg=SURFACE,
                border=f"1px solid {BORDER}",
                color=TEXT,
                border_radius="8px",
                padding="12px",
                font_size="14px",
                _focus={"border_color": ACCENT},
            ),
            rx.cond(
                GenerativeState.is_generating,
                rx.spinner(size="2", color=ACCENT),
                rx.button(
                    "Generate",
                    size="3",
                    bg=ACCENT,
                    color=SURFACE,
                    border_radius="8px",
                    padding="8px 24px",
                    font_weight="600",
                    on_click=GenerativeState.generate,
                    _hover={"bg": "#0B72D6"},
                ),
            ),
            spacing="2",
            width="100%",
            align_items="center",
        ),
        # Quick-start buttons
        rx.text("Quick start:", size="2", color=TEXT_FAINT),
        rx.flex(
            *[
                rx.button(
                    label,
                    size="1",
                    bg=SURFACE,
                    color=TEXT_DIM,
                    border=f"1px solid {BORDER}",
                    border_radius="999px",
                    padding="4px 12px",
                    on_click=getattr(GenerativeState, handler),
                    _hover={"border_color": ACCENT, "color": ACCENT},
                )
                for label, handler in _QUICK_PROMPTS
            ],
            gap="6px",
            wrap="wrap",
            width="100%",
        ),
        # Status
        rx.cond(
            GenerativeState.is_generating,
            rx.text(GenerativeState.generation_status, size="1", color=GOLEM),
        ),
        rx.cond(
            GenerativeState.saved_message != "",
            rx.text(GenerativeState.saved_message, size="1", color=ALIVE),
        ),
        rx.cond(
            GenerativeState.error_message != "",
            rx.text(GenerativeState.error_message, size="2", color="#E5484D"),
        ),
        spacing="3",
        width="100%",
        max_width="720px",
        margin="0 auto",
        padding="32px 24px",
        align_items="start",
    )


def _render_block_item(block) -> rx.Component:
    """Render a single block from the layout (used by rx.foreach)."""
    return render_block(block)


def _spatial_block(p: dict) -> rx.Component:
    """One absolutely-positioned block on the valoric canvas."""
    return rx.box(
        rx.text(p["label"]),
        position="absolute",
        left=p["left"],
        top=p["top"],
        width=p["width"],
        height=p["height"],
        bg=f"hsl({p['hue']} 65% 58%)",
        border_radius="8px",
        box_shadow="0 2px 14px rgba(0,0,0,.22)",
        padding="10px",
        color=SURFACE,
        font_size="0.8rem",
        font_weight="600",
        display="flex",
        align_items="flex-end",
        justify_content="flex-end",
        overflow="hidden",
        border="1px solid rgba(255,255,255,.25)",
    )


def _weight_slider(key: str) -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.text(key, size="1", text_transform="capitalize", color=TEXT),
            rx.spacer(),
            rx.text(GenerativeState.spatial_weights[key], size="1", color=TEXT_FAINT),
            width="100%",
        ),
        rx.slider(
            default_value=1.0,
            min=0.0,
            max=3.0,
            step=0.1,
            on_change=lambda v: GenerativeState.set_spatial_weight(key, v),
            width="100%",
        ),
        rx.text(
            GenerativeState.spatial_breakdown[key],
            size="1", color=ACCENT,
        ),
        width="100%", spacing="1", align_items="stretch",
    )


def _canvas() -> rx.Component:
    """Valoric canvas: constraint-driven spatial composition of the blocks."""
    return rx.hstack(
        # canvas
        rx.box(
            rx.foreach(GenerativeState.spatial_placements, _spatial_block),
            position="relative",
            width="100%",
            max_width="720px",
            aspect_ratio="1000 / 700",
            bg="#10131a",
            border=f"1px solid {BORDER}",
            border_radius="12px",
            overflow="hidden",
        ),
        # taste controls
        rx.vstack(
            rx.text("Taste", size="2", font_weight="600", color=TEXT),
            rx.text("Constraint weights", size="1", color=TEXT_FAINT),
            rx.divider(),
            rx.hstack(
                rx.text(GenerativeState.spatial_score, size="4",
                        font_weight="700", color=ACCENT),
                rx.text("valoric", size="1", color=TEXT_FAINT, align_self="flex_end"),
                spacing="2", align_items="baseline",
            ),
            rx.divider(),
            rx.vstack(
                *[_weight_slider(k) for k in CONSTRAINTS],
                width="100%", spacing="3",
            ),
            rx.divider(),
            rx.select(
                ["best", "treemap", "grid", "golden", "radial"],
                value=GenerativeState.spatial_strategy,
                on_change=GenerativeState.set_spatial_strategy,
                size="2", width="100%",
            ),
            rx.button("Reseed", on_click=GenerativeState.reseed_spatial,
                      size="2", width="100%"),
            width="240px", padding="16px", spacing="3", align_items="stretch",
            border_left=f"1px solid {BORDER}",
        ),
        spacing="4", align_items="start", justify_content="center",
        width="100%", padding="24px",
    )


def _preview() -> rx.Component:
    """Live preview of the generated layout with download button."""
    return rx.cond(
        GenerativeState.current_layout.blocks.length() > 0,
        rx.vstack(
            rx.hstack(
                rx.text("Generated Layout", size="2", font_weight="600", color=TEXT),
                rx.hstack(
                    rx.button("Stack", size="1",
                              bg=rx.cond(GenerativeState.layout_mode == "stack", ACCENT, SURFACE),
                              color=rx.cond(GenerativeState.layout_mode == "stack", SURFACE, TEXT_DIM),
                              border=f"1px solid {BORDER}",
                              on_click=GenerativeState.set_mode("stack")),
                    rx.button("Canvas", size="1",
                              bg=rx.cond(GenerativeState.layout_mode == "canvas", ACCENT, SURFACE),
                              color=rx.cond(GenerativeState.layout_mode == "canvas", SURFACE, TEXT_DIM),
                              border=f"1px solid {BORDER}",
                              on_click=GenerativeState.set_mode("canvas")),
                    spacing="1",
                ),
                rx.spacer(),
                rx.cond(
                    GenerativeState.generation_status != "",
                    rx.text(GenerativeState.generation_status, size="1", color=TEXT_FAINT),
                ),
                rx.link(
                    rx.button(
                        rx.icon(tag="download", size=14),
                        "Download HTML",
                        size="2",
                        bg=SURFACE,
                        color=ACCENT,
                        border=f"1px solid {ACCENT}",
                        border_radius="6px",
                        padding="4px 12px",
                        font_weight="500",
                    ),
                    href="/export-html",
                    is_external=True,
                ),
                rx.button(
                    rx.icon(tag="save", size=14),
                    "Save",
                    size="2",
                    bg=ACCENT,
                    color=SURFACE,
                    border_radius="6px",
                    padding="4px 12px",
                    font_weight="500",
                    on_click=GenerativeState.save_project,
                ),
                width="100%",
                padding="12px 16px",
                border_bottom=f"1px solid {BORDER}",
                bg=SURFACE,
                border_radius="8px 8px 0 0",
            ),
            rx.cond(
                GenerativeState.layout_mode == "canvas",
                _canvas(),
                rx.box(
                    rx.foreach(
                        GenerativeState.current_layout.blocks,
                        render_block,
                    ),
                    width="100%",
                    bg=BG,
                    border_radius="0 0 8px 8px",
                    overflow="hidden",
                ),
            ),
            spacing="0",
            width="100%",
            max_width="1040px",
            margin="0 auto",
            border=f"1px solid {BORDER}",
            border_radius="8px",
        ),
        rx.box(
            rx.vstack(
                rx.icon(tag="sparkles", size=32, color=TEXT_FAINT),
                rx.text("Your generated app will appear here", size="3", color=TEXT_FAINT),
                rx.text("Type a prompt above and click Generate", size="2", color=TEXT_FAINT),
                spacing="2",
                align_items="center",
            ),
            padding="80px 24px",
            width="100%",
            max_width="960px",
            margin="0 auto",
            border=f"2px dashed {BORDER}",
            border_radius="8px",
            text_align="center",
        ),
    )


# ----------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------
def generate_page() -> rx.Component:
    """The Valoric Studio generate page."""
    return rx.vstack(
        _header(),
        _prompt_input(),
        _preview(),
        rx.spacer(),
        spacing="0",
        width="100%",
        min_height="100vh",
        bg=BG,
    )
