"""Renderers: pure functions that map Pydantic block models to Reflex components.

Each renderer takes a model instance (pure data) and returns an ``rx.Component``
directly — no intermediate representation.  The mapping is one-to-one: the model
IS the spec, the renderer IS the projection.

Design language: minimalist essentialist monochrome, Apple UI, 60/30/10.
"""

from __future__ import annotations

import reflex as rx

from valoric_reflex.generative.models import (
    AnyBlock,
    AppLayout,
    ChartBlock,
    CTABlock,
    FeatureCard,
    FooterBlock,
    FormBlock,
    FormFieldBlock,
    HeroBlock,
    MetricCard,
    NavBlock,
    PricingTier,
    StatBlock,
    TableBlock,
    TestimonialBlock,
    UIBlock,
)

# ---------------------------------------------------------------------------
# Design tokens (shared with workbench + landing)
# ---------------------------------------------------------------------------

BG = "#F5F5F5"
SURFACE = "#FFFFFF"
SURFACE_2 = "#EBEBEB"
BORDER = "#E0E0E0"
TEXT = "#141414"
TEXT_DIM = "#575757"
TEXT_FAINT = "#8C8C8C"
ACCENT = "#0D82F5"
ACCENT_LIGHT = "#EDF5FF"
ALIVE = "#14AE5C"
DANGER = "#E5484D"


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------


def render_block(block: UIBlock) -> rx.Component:
    """Render any UI block based on its kind.

    Pure dispatch — no state, no side effects.  Takes a model, returns a component.
    """
    if isinstance(block, HeroBlock):
        return render_hero(block)
    elif isinstance(block, FeatureCard):
        return render_feature_card(block)
    elif isinstance(block, StatBlock):
        return render_stat(block)
    elif isinstance(block, PricingTier):
        return render_pricing_tier(block)
    elif isinstance(block, TestimonialBlock):
        return render_testimonial(block)
    elif isinstance(block, CTABlock):
        return render_cta(block)
    elif isinstance(block, NavBlock):
        return render_nav(block)
    elif isinstance(block, FooterBlock):
        return render_footer(block)
    elif isinstance(block, ChartBlock):
        return render_chart(block)
    elif isinstance(block, TableBlock):
        return render_table(block)
    elif isinstance(block, MetricCard):
        return render_metric(block)
    elif isinstance(block, FormFieldBlock):
        return render_form_field(block)
    elif isinstance(block, FormBlock):
        return render_form(block)
    else:
        return rx.box(rx.text(f"Unknown block: {block.kind}"))


# ---------------------------------------------------------------------------
# Renderers — one per block kind
# ---------------------------------------------------------------------------


def render_hero(block: HeroBlock) -> rx.Component:
    """Render a hero section: headline, subheadline, CTA button."""
    return rx.vstack(
        rx.heading(block.title, size="9", color=TEXT, weight="bold"),
        rx.text(block.subtitle, size="4", color=TEXT_DIM),
        rx.button(
            block.cta,
            size="4",
            bg=ACCENT,
            color=SURFACE,
            _hover={"bg": "#0B72D6"},
            mt="16px",
        ),
        width="100%",
        padding="64px 24px",
        gap="16px",
        align_items="center",
        text_align="center",
        bg=BG,
    )


def render_feature_card(block: FeatureCard) -> rx.Component:
    """Render a feature card: icon, title, description."""
    return rx.card(
        rx.icon(tag=block.icon, size=24, color=ACCENT),
        rx.heading(block.title, size="5", color=TEXT, weight="medium"),
        rx.text(block.description, size="3", color=TEXT_DIM),
        background_color=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius="8px",
        padding="24px",
        gap="12px",
    )


def render_stat(block: StatBlock) -> rx.Component:
    """Render a stat metric: label, value, optional change."""
    change_color = ALIVE if block.change.startswith("+") else DANGER if block.change.startswith("-") else TEXT_FAINT
    return rx.vstack(
        rx.text(block.label, size="2", color=TEXT_FAINT, weight="medium"),
        rx.heading(block.value, size="8", color=TEXT, weight="bold"),
        rx.text(block.change, size="2", color=change_color) if block.change else rx.box(),
        align_items="center",
        text_align="center",
        gap="4px",
        padding="16px",
    )


def render_pricing_tier(block: PricingTier) -> rx.Component:
    """Render a pricing tier card."""
    border = f"2px solid {ACCENT}" if block.highlighted else f"1px solid {BORDER}"
    return rx.card(
        rx.heading(block.name, size="5", color=TEXT, weight="medium"),
        rx.hstack(
            rx.heading(block.price, size="8", color=TEXT, weight="bold"),
            rx.text("/mo", size="3", color=TEXT_DIM, align_self="flex_end"),
            gap="4px",
            align_items="baseline",
        ),
        rx.list.unordered(
            *[rx.list_item(feat, size="3", color=TEXT_DIM) for feat in block.features],
            gap="8px",
        ),
        rx.button(
            "Choose Plan",
            size="3",
            bg=ACCENT if block.highlighted else SURFACE,
            color=SURFACE if block.highlighted else TEXT,
            border=f"1px solid {ACCENT}" if not block.highlighted else "none",
            _hover={"bg": "#0B72D6" if block.highlighted else SURFACE_2},
            width="100%",
            mt="16px",
        ),
        background_color=SURFACE,
        border=border,
        border_radius="8px",
        padding="24px",
        gap="12px",
        box_shadow="0 2px 8px rgba(0,0,0,0.04)" if block.highlighted else "none",
    )


def render_testimonial(block: TestimonialBlock) -> rx.Component:
    """Render a testimonial card."""
    return rx.card(
        rx.text(f'"{block.quote}"', size="3", color=TEXT, font_style="italic"),
        rx.text(block.author, size="2", color=TEXT, weight="medium", mt="12px"),
        rx.text(block.role, size="2", color=TEXT_FAINT),
        background_color=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius="8px",
        padding="24px",
        gap="4px",
    )


def render_cta(block: CTABlock) -> rx.Component:
    """Render a call-to-action section."""
    return rx.vstack(
        rx.heading(block.headline, size="7", color=TEXT, weight="bold"),
        rx.text(block.subtext, size="4", color=TEXT_DIM),
        rx.button(
            block.button_text,
            size="4",
            bg=ACCENT,
            color=SURFACE,
            _hover={"bg": "#0B72D6"},
            mt="16px",
        ),
        width="100%",
        padding="48px 24px",
        gap="12px",
        align_items="center",
        text_align="center",
        bg=ACCENT_LIGHT,
        border_radius="12px",
    )


def render_nav(block: NavBlock) -> rx.Component:
    """Render a navigation bar: brand + links."""
    return rx.hstack(
        rx.heading(block.brand, size="5", color=TEXT, weight="bold"),
        rx.hstack(
            *[rx.link(link, size="3", color=TEXT_DIM, _hover={"color": TEXT}) for link in block.links],
            gap="24px",
        ),
        width="100%",
        padding="16px 24px",
        justify_content="space_between",
        align_items="center",
        bg=SURFACE,
        border_bottom=f"1px solid {BORDER}",
    )


def render_footer(block: FooterBlock) -> rx.Component:
    """Render a footer: brand, columns, copyright.

    Handles links as either plain strings or dicts with ``{"label": ...}`` —
    the offline generators produce strings, the LLM path may produce dicts.
    """

    def _link_label(link: str | dict) -> str:
        """Extract the display label from a link entry."""
        if isinstance(link, dict):
            return link.get("label", "")
        return str(link)

    return rx.vstack(
        rx.hstack(
            rx.heading(block.brand, size="5", color=TEXT, weight="bold"),
            rx.vstack(
                *[
                    rx.vstack(
                        rx.text(col.get("title", ""), size="2", color=TEXT, weight="medium"),
                        *[
                            rx.link(_link_label(link), size="2", color=TEXT_FAINT, _hover={"color": TEXT})
                            for link in col.get("links", [])
                        ],
                        gap="8px",
                        align_items="start",
                    )
                    for col in block.columns
                ],
                gap="32px",
            ),
            width="100%",
            justify_content="space_between",
            align_items="flex_start",
        ),
        rx.text(block.copyright, size="2", color=TEXT_FAINT, pt="24px") if block.copyright else rx.box(),
        width="100%",
        padding="40px 24px",
        gap="24px",
        bg=BG,
        border_top=f"1px solid {BORDER}",
    )


def render_chart(block: ChartBlock) -> rx.Component:
    """Render a chart placeholder (bar chart via simple bars)."""
    max_val = max(block.values) if block.values else 1
    bars = []
    for label, value in zip(block.labels, block.values):
        pct = (value / max_val) * 100 if max_val else 0
        bars.append(
            rx.vstack(
                rx.box(bg=ACCENT, height=f"{pct}%", width="100%", border_radius="2px 2px 0 0"),
                rx.text(label, size="1", color=TEXT_FAINT),
                width="40px",
                height="120px",
                justify_content="flex_end",
                align_items="center",
                gap="4px",
            )
        )
    return rx.card(
        rx.heading(block.title, size="5", color=TEXT, weight="medium"),
        rx.hstack(*bars, gap="16px", align_items="flex_end", width="100%", pt="16px"),
        background_color=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius="8px",
        padding="24px",
        gap="12px",
    )


def render_table(block: TableBlock) -> rx.Component:
    """Render a data table."""
    header_cells = rx.hstack(
        *[rx.text(col, size="2", color=TEXT_FAINT, weight="medium", width="100%") for col in block.columns],
        width="100%",
        padding="12px 16px",
        border_bottom=f"1px solid {BORDER}",
    )
    rows = []
    for row in block.rows:
        rows.append(
            rx.hstack(
                *[rx.text(str(cell), size="2", color=TEXT_DIM, width="100%") for cell in row],
                width="100%",
                padding="12px 16px",
                border_bottom=f"1px solid {BORDER}",
            )
        )
    return rx.card(
        rx.heading(block.title, size="5", color=TEXT, weight="medium"),
        rx.vstack(header_cells, *rows, width="100%", gap="0px"),
        background_color=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius="8px",
        padding="24px",
        gap="12px",
    )


def render_metric(block: MetricCard) -> rx.Component:
    """Render a metric card with trend indicator."""
    trend_color = ALIVE if block.trend == "up" else DANGER if block.trend == "down" else TEXT_FAINT
    trend_icon = "trending_up" if block.trend == "up" else "trending_down" if block.trend == "down" else "minus"
    return rx.card(
        rx.text(block.label, size="2", color=TEXT_FAINT, weight="medium"),
        rx.heading(block.value, size="7", color=TEXT, weight="bold"),
        rx.hstack(
            rx.icon(tag=trend_icon, size=14, color=trend_color),
            rx.text(block.delta, size="2", color=trend_color) if block.delta else rx.box(),
            gap="4px",
            align_items="center",
        ),
        background_color=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius="8px",
        padding="20px",
        gap="8px",
    )


def render_form_field(block: FormFieldBlock) -> rx.Component:
    """Render a form field label + placeholder input."""
    input_props = {
        "placeholder": block.placeholder,
        "border": f"1px solid {BORDER}",
        "border_radius": "6px",
        "padding": "8px 12px",
        "font_size": "13px",
        "width": "100%",
    }
    if block.field_type == "select" and block.options:
        input_element = rx.select(
            block.options,
            **input_props,
        )
    else:
        input_element = rx.input(**input_props)

    return rx.vstack(
        rx.text(
            f"{block.label}{' *' if block.required else ''}",
            size="2",
            color=TEXT,
            weight="medium",
        ),
        input_element,
        gap="6px",
        align_items="start",
        width="100%",
    )


def render_form(block: FormBlock) -> rx.Component:
    """Render a complete form with fields and submit button."""
    return rx.card(
        rx.heading(block.title, size="5", color=TEXT, weight="medium"),
        rx.vstack(
            *[render_form_field(FormFieldBlock(**f)) if isinstance(f, dict) else render_form_field(f) for f in block.fields],
            gap="16px",
            width="100%",
        ),
        rx.button(
            block.submit_label,
            size="3",
            bg=ACCENT,
            color=SURFACE,
            _hover={"bg": "#0B72D6"},
            mt="16px",
        ),
        background_color=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius="8px",
        padding="24px",
        gap="16px",
    )


# ---------------------------------------------------------------------------
# Top-level layout renderer
# ---------------------------------------------------------------------------


def render_layout(layout: AppLayout) -> rx.Component:
    """Render a complete app layout: an ordered vertical stack of blocks."""
    return rx.vstack(
        *[render_block(b) for b in layout.blocks],
        width="100%",
        gap="0px",
    )
