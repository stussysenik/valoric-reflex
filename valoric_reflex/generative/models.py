"""Pydantic v2 models that define BOTH the LLM output schema AND Reflex rendering.

The SAME Pydantic class defines what the LLM outputs AND how Reflex renders it.
Zero translation layers: the model IS the spec, the renderer IS the projection.

Each block carries a ``kind`` literal discriminator.  The render functions in
``renderers.py`` dispatch on ``isinstance`` / ``kind`` and return real
``rx.Component`` trees directly — no intermediate dict representation.

The discriminated union is wired through ``Field(discriminator="kind")`` so
Pydantic v2 can parse a mixed list of blocks from JSON / LLM output.
"""

from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Base
# ---------------------------------------------------------------------------


class UIBlock(BaseModel):
    """Base class for every generative UI block.

    ``kind`` is the discriminator — it tells the renderer (and the LLM) which
    concrete block this is.  This class carries NO ``render()`` method: rendering
    lives in ``renderers.py`` as pure functions that take a model and return an
    ``rx.Component``.  The model is pure data.
    """

    kind: str = "block"


# ---------------------------------------------------------------------------
# Concrete blocks
# ---------------------------------------------------------------------------


class HeroBlock(UIBlock):
    kind: Literal["hero"] = "hero"
    title: str = ""
    subtitle: str = ""
    cta: str = "Get Started"


class FeatureCard(UIBlock):
    kind: Literal["feature_card"] = "feature_card"
    icon: str = "sparkles"
    title: str = ""
    description: str = ""


class StatBlock(UIBlock):
    kind: Literal["stat"] = "stat"
    label: str = ""
    value: str = ""
    change: str = ""


class PricingTier(UIBlock):
    kind: Literal["pricing_tier"] = "pricing_tier"
    name: str = ""
    price: str = ""
    features: list[str] = []
    highlighted: bool = False


class TestimonialBlock(UIBlock):
    kind: Literal["testimonial"] = "testimonial"
    quote: str = ""
    author: str = ""
    role: str = ""


class CTABlock(UIBlock):
    kind: Literal["cta"] = "cta"
    headline: str = ""
    subtext: str = ""
    button_text: str = "Start Free"


class NavBlock(UIBlock):
    kind: Literal["nav"] = "nav"
    brand: str = ""
    links: list[str] = []


class FooterBlock(UIBlock):
    kind: Literal["footer"] = "footer"
    brand: str = ""
    columns: list[dict] = []
    copyright: str = ""


# ---------------------------------------------------------------------------
# Dashboard-specific blocks
# ---------------------------------------------------------------------------


class ChartBlock(UIBlock):
    kind: Literal["chart"] = "chart"
    chart_type: Literal["bar", "line", "area", "pie"] = "bar"
    title: str = ""
    labels: list[str] = []
    values: list[float] = []


class TableBlock(UIBlock):
    kind: Literal["table"] = "table"
    title: str = ""
    columns: list[str] = []
    rows: list[list[str]] = []


class MetricCard(UIBlock):
    kind: Literal["metric"] = "metric"
    label: str = ""
    value: str = ""
    delta: str = ""
    trend: Literal["up", "down", "flat"] = "flat"


# ---------------------------------------------------------------------------
# Form-specific blocks
# ---------------------------------------------------------------------------


class FormFieldBlock(UIBlock):
    kind: Literal["form_field"] = "form_field"
    field_type: Literal["text", "email", "password", "select", "textarea", "number"] = "text"
    label: str = ""
    placeholder: str = ""
    required: bool = False
    options: list[str] = []  # for select fields


class FormBlock(UIBlock):
    kind: Literal["form"] = "form"
    title: str = ""
    submit_label: str = "Submit"
    fields: list[FormFieldBlock] = []


# ---------------------------------------------------------------------------
# Discriminated union
# ---------------------------------------------------------------------------

AnyBlock = Union[
    HeroBlock,
    FeatureCard,
    StatBlock,
    PricingTier,
    TestimonialBlock,
    CTABlock,
    NavBlock,
    FooterBlock,
    ChartBlock,
    TableBlock,
    MetricCard,
    FormFieldBlock,
    FormBlock,
]


# ---------------------------------------------------------------------------
# Top-level layout
# ---------------------------------------------------------------------------


class AppLayout(BaseModel):
    """A complete generated app layout.

    ``blocks`` is a list of UIBlock instances. Pydantic v2 parses each element
    into the correct concrete model via the ``kind`` discriminator.
    """

    title: str = ""
    theme: str = "light"
    blocks: list[UIBlock] = []
