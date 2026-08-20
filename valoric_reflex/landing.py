"""Valoric Studio - product landing page.

The sellable product shell: landing, gallery, generator, showcase.
This is the public-facing surface that demonstrates the full onion architecture.
"""

from __future__ import annotations

import sys
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# ----------------------------------------------------------------------
# Design tokens (shared with workbench)
# ----------------------------------------------------------------------
BG = "#F5F5F5"
SURFACE = "#FFFFFF"
SURFACE_2 = "#EBEBEB"
SURFACE_3 = "#E0E0E0"
BORDER = "#E0E0E0"
TEXT = "#141414"
TEXT_DIM = "#575757"
TEXT_FAINT = "#8C8C8C"
ACCENT = "#0D82F5"
ACCENT_LIGHT = "#EDF5FF"
GOLEM = "#E8A200"
ALIVE = "#14AE5C"
DANGER = "#E5484D"

R_M = "4px"
R_L = "6px"
R_FULL = "999px"


# ----------------------------------------------------------------------
# Template gallery data
# ----------------------------------------------------------------------
_TEMPLATES = [
    {
        "id": "saas-landing",
        "name": "SaaS Landing",
        "category": "Marketing",
        "description": "High-converting landing page with hero, features, pricing, and CTA",
        "blocks": ["hero", "features", "stats", "pricing", "testimonials", "cta"],
        "gradient": "linear-gradient(135deg, #667eea 0%, #764ba2 100%)",
    },
    {
        "id": "analytics-dash",
        "name": "Analytics Dashboard",
        "category": "B2B",
        "description": "Real-time metrics dashboard with charts, tables, and KPI cards",
        "blocks": ["nav", "stats", "charts", "table", "activity"],
        "gradient": "linear-gradient(135deg, #0D82F5 0%, #0DC2F5 100%)",
    },
    {
        "id": "ai-writer",
        "name": "AI Writing Studio",
        "category": "Generative",
        "description": "Chat-to-generate interface with streaming output and document editor",
        "blocks": ["nav", "chat", "editor", "sidebar", "toolbar"],
        "gradient": "linear-gradient(135deg, #E8A200 0%, #E85D00 100%)",
    },
    {
        "id": "marketplace",
        "name": "Marketplace",
        "category": "B2B",
        "description": "Multi-vendor marketplace with product grid, filters, and checkout",
        "blocks": ["nav", "hero", "filters", "grid", "product", "cart"],
        "gradient": "linear-gradient(135deg, #14AE5C 0%, #0D82F5 100%)",
    },
    {
        "id": "crm-dashboard",
        "name": "CRM Pipeline",
        "category": "B2B",
        "description": "Sales pipeline with Kanban board, contact cards, and deal tracking",
        "blocks": ["nav", "pipeline", "contacts", "deals", "activity"],
        "gradient": "linear-gradient(135deg, #E5484D 0%, #E85D00 100%)",
    },
    {
        "id": "ai-form",
        "name": "Smart Form Builder",
        "category": "Generative",
        "description": "AI-powered form that adapts questions based on user responses",
        "blocks": ["nav", "form", "progress", "ai-hints", "summary"],
        "gradient": "linear-gradient(135deg, #764ba2 0%, #0D82F5 100%)",
    },
]


# ----------------------------------------------------------------------
# Landing page components
# ----------------------------------------------------------------------

def _nav_bar() -> rx.Component:
    """Product navigation bar."""
    return rx.hstack(
        rx.hstack(
            rx.box(
                width="24px", height="24px",
                background_color=ACCENT,
                border_radius=R_M,
            ),
            rx.text("Valoric", size="3", font_weight="700", color=TEXT),
            spacing="2",
            align_items="center",
        ),
        rx.spacer(),
        rx.hstack(
            rx.link(rx.text("Showcase", size="2", color=TEXT_DIM), href="/showcase"),
            rx.link(rx.text("Generate", size="2", color=TEXT_DIM), href="/generate"),
            rx.link(rx.text("Pricing", size="2", color=TEXT_DIM), href="/pricing"),
            spacing="4",
            align_items="center",
        ),
        rx.spacer(),
        rx.link(
            rx.button(
                "Start Building",
                size="2",
                background_color=ACCENT,
                color="#FFFFFF",
                border_radius=R_M,
                padding="6px 16px",
                font_weight="600",
            ),
            href="/generate",
        ),
        position="fixed",
        top="0",
        left="0",
        right="0",
        z_index="10",
        padding="12px 24px",
        background_color=SURFACE,
        border_bottom=f"1px solid {BORDER}",
        align_items="center",
        width="100%",
    )


def _hero() -> rx.Component:
    """Hero section."""
    return rx.vstack(
        rx.box(
            rx.text("AI-POWERED APP BUILDER", size="1", letter_spacing="0.1em", color=ACCENT, font_weight="700"),
            padding="4px 12px",
            background_color=ACCENT_LIGHT,
            border_radius=R_FULL,
        ),
        rx.heading(
            "Describe your app. Get production code.",
            size="9",
            color=TEXT,
            font_weight="800",
            line_height="1.1",
        ),
        rx.text(
            "Valoric generates full-stack Reflex apps from plain language. "
            "No templates. No hand-coding. Just describe what you need and deploy.",
            size="4",
            color=TEXT_DIM,
            max_width="540px",
        ),
        rx.hstack(
            rx.link(
                rx.button(
                    "Start Building",
                    size="4",
                    background_color=ACCENT,
                    color="#FFFFFF",
                    border_radius=R_M,
                    padding="10px 24px",
                    font_weight="600",
                ),
                href="/generate",
            ),
            rx.link(
                rx.button(
                    "See Examples",
                    size="4",
                    background_color=SURFACE,
                    color=TEXT,
                    border=f"1px solid {BORDER}",
                    border_radius=R_M,
                    padding="10px 24px",
                    font_weight="500",
                ),
                href="/showcase",
            ),
            spacing="3",
        ),
        spacing="5",
        padding="120px 24px 80px",
        align_items="center",
        width="100%",
        max_width="960px",
        margin="0 auto",
    )


def _architecture_diagram() -> rx.Component:
    """The onion architecture diagram."""
    layers = [
        ("Frontend", "Reflex / React / Tailwind", ACCENT),
        ("State & Bridge", "Reflex State (Pure Python)", GOLEM),
        ("AI Orchestration", "LangGraph / Instructor", ALIVE),
        ("Core Reasoning", "GPT-4o / Claude 3.5", DANGER),
    ]
    return rx.vstack(
        rx.heading("The Architecture", size="7", color=TEXT),
        rx.text(
            "Four layers, zero translation overhead. The AI updates Python state directly. "
            "Reflex syncs to React over WebSockets. No API endpoints needed.",
            size="3", color=TEXT_DIM, max_width="600px",
        ),
        rx.vstack(
            *[
                rx.hstack(
                    rx.box(
                        width="12px", height="12px",
                        background_color=color,
                        border_radius=R_FULL,
                    ),
                    rx.vstack(
                        rx.text(name, size="2", font_weight="700", color=TEXT),
                        rx.text(desc, size="1", color=TEXT_FAINT),
                        spacing="0",
                        align_items="start",
                    ),
                    spacing="3",
                    align_items="center",
                    padding="12px 16px",
                    background_color=SURFACE,
                    border=f"1px solid {BORDER}",
                    border_radius=R_L,
                    width="100%",
                )
                for name, desc, color in layers
            ],
            spacing="2",
            width="100%",
            max_width="500px",
        ),
        spacing="4",
        padding="80px 24px",
        align_items="center",
        width="100%",
        max_width="960px",
        margin="0 auto",
    )


def _template_card(template: dict) -> rx.Component:
    """One template card in the gallery."""
    return rx.vstack(
        # Preview gradient
        rx.box(
            width="100%",
            height="160px",
            background=template["gradient"],
            border_radius=f"{R_L} {R_L} 0 0",
            position="relative",
            overflow="hidden",
        ),
        # Content
        rx.vstack(
            rx.hstack(
                rx.text(template["category"], size="1", color=ACCENT, font_weight="600"),
                rx.spacer(),
                rx.icon(tag="arrow-right", size=14, color=TEXT_FAINT),
                width="100%",
                align_items="center",
            ),
            rx.text(template["name"], size="3", font_weight="700", color=TEXT),
            rx.text(template["description"], size="1", color=TEXT_FAINT),
            rx.text("6 blocks", size="1", color=TEXT_FAINT),
            spacing="2",
            padding="16px",
            align_items="start",
            width="100%",
        ),
        spacing="0",
        background_color=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius=R_L,
        overflow="hidden",
        width="100%",
    )


def _gallery() -> rx.Component:
    """Template gallery section - rendered statically."""
    return rx.vstack(
        rx.heading("Template Gallery", size="7", color=TEXT),
        rx.text(
            "Start from a template. The AI customizes every block to your brand.",
            size="3", color=TEXT_DIM,
        ),
        rx.box(
            *[_template_card(t) for t in _TEMPLATES],
            display="grid",
            grid_template_columns="repeat(3, 1fr)",
            gap="24px",
            width="100%",
        ),
        spacing="4",
        padding="80px 24px",
        align_items="center",
        width="100%",
        max_width="960px",
        margin="0 auto",
    )


def _generator_preview() -> rx.Component:
    """AI generator preview section."""
    return rx.vstack(
        rx.heading("AI App Generator", size="7", color=TEXT),
        rx.text(
            "Describe your app in plain language. The AI generates a complete, "
            "interactive layout in seconds.",
            size="3", color=TEXT_DIM, max_width="500px",
        ),
        rx.hstack(
            # Prompt input
            rx.vstack(
                rx.text("Prompt", size="2", font_weight="600", color=TEXT),
                rx.text_area(
                    placeholder="A SaaS landing page for an AI writing tool...",
                    value="A SaaS landing page for an AI writing tool. Clean, modern, with hero, features, pricing, and testimonials.",
                    rows="4",
                    background_color=SURFACE,
                    border=f"1px solid {BORDER}",
                    color=TEXT,
                    border_radius=R_M,
                    padding="10px",
                    width="320px",
                ),
                rx.button(
                    "Generate",
                    background_color=ACCENT,
                    color="#FFFFFF",
                    border_radius=R_M,
                    padding="8px 20px",
                    font_weight="600",
                ),
                spacing="2",
                align_items="start",
            ),
            rx.icon(tag="arrow-right", size=20, color=TEXT_FAINT),
            # Preview
            rx.box(
                rx.vstack(
                    rx.text("AI Writing Studio", size="4", font_weight="800", color=TEXT),
                    rx.text("Write better, faster, with AI", size="2", color=TEXT_DIM),
                    rx.button("Start Writing", size="2", background_color=ACCENT, color="#FFFFFF"),
                    spacing="3",
                    padding="40px",
                    align_items="center",
                    width="100%",
                ),
                width="320px",
                height="200px",
                background_color=SURFACE,
                border=f"1px solid {BORDER}",
                border_radius=R_L,
                border_left=f"3px solid {GOLEM}",
            ),
            spacing="4",
            align_items="center",
        ),
        spacing="4",
        padding="80px 24px",
        align_items="center",
        width="100%",
        max_width="960px",
        margin="0 auto",
    )


def _cta_section() -> rx.Component:
    """Call-to-action section."""
    return rx.vstack(
        rx.heading("Build your next app with AI", size="8", color=TEXT),
        rx.text(
            "Valoric Studio is the fastest way to go from idea to production. "
            "No frontend code. No API boilerplate. Just Python.",
            size="3", color=TEXT_DIM, max_width="480px",
        ),
        rx.button(
            "Get Started Free",
            size="4",
            background_color=ACCENT,
            color="#FFFFFF",
            border_radius=R_M,
            padding="12px 32px",
            font_weight="600",
        ),
        spacing="4",
        padding="100px 24px",
        align_items="center",
        width="100%",
        max_width="960px",
        margin="0 auto",
    )


# ----------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------
def landing_page() -> rx.Component:
    """The Valoric Studio landing page."""
    return rx.vstack(
        _nav_bar(),
        _hero(),
        _architecture_diagram(),
        _gallery(),
        _generator_preview(),
        _cta_section(),
        spacing="0",
        width="100%",
        min_height="100vh",
        background_color=BG,
    )
