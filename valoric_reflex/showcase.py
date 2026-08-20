"""Showcase page - displays pre-generated example layouts.

Makes the product feel real: visitors see what Valoric generates
without having to type a prompt first.
"""

from __future__ import annotations

import sys
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from valoric_reflex.generative.models import AppLayout
from valoric_reflex.generative.renderers import render_block, render_layout
from valoric_reflex.generative.generators.landing_page import LandingPageGenerator
from valoric_reflex.generative.generators.dashboard import DashboardGenerator
from valoric_reflex.generative.generators.form import FormGenerator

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

# ----------------------------------------------------------------------
# Pre-generated examples (computed once at module load)
# ----------------------------------------------------------------------
_EXAMPLE_LANDING = LandingPageGenerator().generate(
    "A SaaS landing page for an AI writing tool that helps teams collaborate"
)
_EXAMPLE_DASHBOARD = DashboardGenerator().generate(
    "An analytics dashboard for an e-commerce platform with real-time metrics"
)
_EXAMPLE_FORM = FormGenerator().generate(
    "A signup flow for a fitness app with progress tracking"
)

_SHOWCASE_ITEMS = [
    {
        "id": "saas-landing",
        "name": "SaaS Landing Page",
        "category": "Marketing",
        "description": "High-converting landing with hero, features, pricing, testimonials",
        "layout": _EXAMPLE_LANDING,
        "gradient": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    },
    {
        "id": "analytics-dash",
        "name": "Analytics Dashboard",
        "category": "B2B",
        "description": "Real-time metrics with KPIs, charts, and data tables",
        "layout": _EXAMPLE_DASHBOARD,
        "gradient": "linear-gradient(135deg, #0D82F5 0%, #0DC2F5 100%)",
    },
    {
        "id": "signup-flow",
        "name": "Smart Form Flow",
        "category": "Generative",
        "description": "Multi-step form with validation and progress indicator",
        "layout": _EXAMPLE_FORM,
        "gradient": "linear-gradient(135deg, #E8A200 0%, #E85D00 100%)",
    },
]


# ----------------------------------------------------------------------
# Page components
# ----------------------------------------------------------------------

def _header() -> rx.Component:
    """Page header."""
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
        rx.link(rx.text("Showcase", size="2", color=ACCENT, font_weight="600"), href="/showcase"),
        rx.link(rx.text("Generate", size="2", color=TEXT_DIM), href="/generate"),
        rx.link(rx.text("Studio", size="2", color=TEXT_DIM), href="/studio"),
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


def _hero() -> rx.Component:
    """Showcase hero section."""
    return rx.vstack(
        rx.box(
            rx.text("SHOWCASE", size="1", letter_spacing="0.1em", color=ACCENT, font_weight="700"),
            padding="4px 12px",
            bg=ACCENT_LIGHT,
            border_radius="999px",
        ),
        rx.heading("See what Valoric generates", size="8", color=TEXT),
        rx.text(
            "Every layout below was generated from a plain-language prompt. "
            "No templates. No hand-coding. Just AI.",
            size="3", color=TEXT_DIM, max_width="520px",
        ),
        rx.link(
            rx.button(
                "Try it yourself",
                size="3",
                bg=ACCENT,
                color=SURFACE,
                border_radius="8px",
                padding="8px 20px",
                font_weight="600",
            ),
            href="/generate",
        ),
        spacing="4",
        padding="80px 24px 40px",
        align_items="center",
        text_align="center",
        width="100%",
        max_width="720px",
        margin="0 auto",
    )


def _render_blocks_static(blocks: list) -> rx.Component:
    """Render a list of blocks without rx.foreach (for static data)."""
    return rx.vstack(
        *[render_block(b) for b in blocks],
        width="100%",
        gap="0px",
    )


def _showcase_card(item: dict) -> rx.Component:
    """One showcase card with live-rendered preview."""
    layout: AppLayout = item["layout"]
    return rx.vstack(
        # Preview (live rendered layout in a device frame)
        rx.box(
            _render_blocks_static(layout.blocks),
            width="100%",
            height="400px",
            overflow_y="auto",
            bg=BG,
        ),
        # Info
        rx.vstack(
            rx.hstack(
                rx.text(item["category"], size="1", color=ACCENT, font_weight="600"),
                rx.spacer(),
                rx.text(f"{len(layout.blocks)} blocks", size="1", color=TEXT_FAINT),
                width="100%",
                align_items="center",
            ),
            rx.text(item["name"], size="4", font_weight="700", color=TEXT),
            rx.text(item["description"], size="2", color=TEXT_FAINT),
            spacing="2",
            padding="16px",
            align_items="start",
            width="100%",
        ),
        spacing="0",
        width="100%",
        border=f"1px solid {BORDER}",
        border_radius="12px",
        overflow="hidden",
        bg=SURFACE,
    )


def _gallery() -> rx.Component:
    """Showcase gallery grid - rendered statically since data is static."""
    return rx.vstack(
        rx.heading("Generated in seconds", size="6", color=TEXT, align_self="start"),
        rx.box(
            *[_showcase_card(item) for item in _SHOWCASE_ITEMS],
            display="grid",
            grid_template_columns="repeat(3, 1fr)",
            gap="24px",
            width="100%",
        ),
        spacing="4",
        padding="40px 24px 80px",
        width="100%",
        max_width="1100px",
        margin="0 auto",
        align_items="start",
    )


# ----------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------
def showcase_page() -> rx.Component:
    """The Valoric Studio showcase page."""
    return rx.vstack(
        _header(),
        _hero(),
        _gallery(),
        spacing="0",
        width="100%",
        min_height="100vh",
        bg=BG,
    )
