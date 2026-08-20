"""Valoric Studio - pricing page.

Transparent pricing tiers for the generative UI builder.
"""

from __future__ import annotations

import sys
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from valoric_reflex.landing import (  # noqa: E402
    BG,
    BORDER,
    SURFACE,
    SURFACE_2,
    TEXT,
    TEXT_DIM,
    TEXT_FAINT,
    ACCENT,
    ACCENT_LIGHT,
    GOLEM,
)

# ----------------------------------------------------------------------
# Radius tokens (mirror landing.py)
# ----------------------------------------------------------------------
R_M = "4px"
R_L = "6px"
R_FULL = "999px"


# ----------------------------------------------------------------------
# Pricing data
# ----------------------------------------------------------------------
_TIERS = [
    {
        "name": "Free",
        "price": "$0",
        "period": "/month",
        "tagline": "For trying out Valoric",
        "features": [
            "10 generations/month",
            "Basic templates",
            "Community support",
        ],
        "cta": "Get Started",
        "highlighted": False,
    },
    {
        "name": "Pro",
        "price": "$29",
        "period": "/month",
        "tagline": "For serious builders",
        "features": [
            "Unlimited generations",
            "All templates",
            "Export to HTML",
            "Priority support",
        ],
        "cta": "Start Pro Trial",
        "highlighted": True,
    },
    {
        "name": "Team",
        "price": "$99",
        "period": "/month",
        "tagline": "For teams & agencies",
        "features": [
            "Everything in Pro",
            "White-label",
            "Custom domains",
            "API access",
            "5 seats",
        ],
        "cta": "Start Pro Trial",
        "highlighted": False,
    },
]

# ----------------------------------------------------------------------
# FAQ data
# ----------------------------------------------------------------------
_FAQS = [
    {
        "question": "What counts as a generation?",
        "answer": "Each time you submit a prompt and receive a complete layout back, that's one generation. Editing an existing layout through the prompt does not count.",
    },
    {
        "question": "Can I export my projects?",
        "answer": "Pro and Team plans include full HTML export. You own everything you build and can deploy it anywhere.",
    },
    {
        "question": "Is there a free trial for Pro?",
        "answer": "Yes. Every new account starts with the Free tier. You can upgrade to Pro at any time with a 14-day trial - no credit card required.",
    },
    {
        "question": "Can I cancel anytime?",
        "answer": "Absolutely. There are no long-term contracts. Cancel whenever you want and your access continues through the end of your billing period.",
    },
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
        rx.link(rx.text("Pricing", size="2", color=ACCENT, font_weight="600"), href="/pricing"),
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
    """Hero section."""
    return rx.vstack(
        rx.heading(
            "Simple, transparent pricing",
            size="9",
            color=TEXT,
            font_weight="800",
            line_height="1.1",
        ),
        rx.text(
            "Start for free. Upgrade when you're ready to ship.",
            size="4",
            color=TEXT_DIM,
            max_width="480px",
        ),
        spacing="3",
        padding="80px 24px 48px",
        align_items="center",
        width="100%",
        max_width="960px",
        margin="0 auto",
    )


def _tier_card(tier: dict) -> rx.Component:
    """One pricing tier card."""
    border_style = f"2px solid {ACCENT}" if tier["highlighted"] else f"1px solid {BORDER}"
    bg_color = ACCENT_LIGHT if tier["highlighted"] else SURFACE

    return rx.card(
        rx.vstack(
            # Badge row
            rx.cond(
                tier["highlighted"],
                rx.badge(
                    "Most Popular",
                    color=ACCENT,
                    bg=ACCENT_LIGHT,
                    border_radius=R_FULL,
                    padding="4px 12px",
                    font_weight="600",
                    size="1",
                ),
                rx.box(height="28px"),
            ),
            # Name + price
            rx.text(tier["name"], size="3", font_weight="700", color=TEXT),
            rx.hstack(
                rx.text(tier["price"], size="8", font_weight="800", color=TEXT, line_height="1"),
                rx.text(tier["period"], size="2", color=TEXT_DIM, align_self="end", padding_bottom="6px"),
                spacing="1",
                align_items="end",
            ),
            rx.text(tier["tagline"], size="2", color=TEXT_DIM),
            rx.divider(border_color=BORDER, margin="8px 0"),
            # Features
            rx.vstack(
                *[
                    rx.hstack(
                        rx.icon(tag="check", size=14, color=ACCENT),
                        rx.text(feature, size="2", color=TEXT),
                        spacing="2",
                        align_items="center",
                    )
                    for feature in tier["features"]
                ],
                spacing="2",
                align_items="start",
            ),
            rx.spacer(),
            # CTA
            rx.button(
                tier["cta"],
                size="3",
                bg=ACCENT if tier["highlighted"] else SURFACE,
                color="#FFFFFF" if tier["highlighted"] else TEXT,
                border=f"1px solid {BORDER}" if not tier["highlighted"] else "none",
                border_radius=R_M,
                padding="8px 24px",
                font_weight="600",
                width="100%",
            ),
            spacing="3",
            align_items="start",
            width="100%",
            height="100%",
        ),
        width="100%",
        bg=bg_color,
        border=border_style,
        border_radius=R_L,
        box_shadow="0 2px 8px rgba(0,0,0,0.04)",
    )


def _pricing_grid() -> rx.Component:
    """The 3-tier pricing grid - rendered statically."""
    return rx.box(
        *[_tier_card(tier) for tier in _TIERS],
        display="grid",
        grid_template_columns="repeat(3, 1fr)",
        gap="24px",
        width="100%",
        max_width="960px",
        margin="0 auto",
        padding="0 24px",
    )


def _faq() -> rx.Component:
    """FAQ section."""
    return rx.vstack(
        rx.heading("Frequently asked questions", size="7", color=TEXT),
        rx.flex(
            *[
                rx.vstack(
                    rx.text(faq["question"], size="2", font_weight="600", color=TEXT),
                    rx.text(faq["answer"], size="2", color=TEXT_DIM, line_height="1.6"),
                    spacing="2",
                    align_items="start",
                    padding="20px",
                    bg=SURFACE,
                    border=f"1px solid {BORDER}",
                    border_radius=R_L,
                    flex="1 1 40%",
                )
                for faq in _FAQS
            ],
            gap="16px",
            wrap="wrap",
            width="100%",
        ),
        spacing="4",
        padding="80px 24px",
        align_items="center",
        width="100%",
        max_width="960px",
        margin="0 auto",
    )


# ----------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------
def pricing_page() -> rx.Component:
    """The Valoric Studio pricing page."""
    return rx.vstack(
        _header(),
        _hero(),
        _pricing_grid(),
        _faq(),
        spacing="0",
        width="100%",
        min_height="100vh",
        bg=BG,
    )
