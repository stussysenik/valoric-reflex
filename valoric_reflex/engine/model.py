"""The constructive IR: apps are data. Invalid states are unrepresentable.

Port of the Valoric document model. The document is a tree of typed Nodes.
Every renderable concept (text, button, image, section, card, ...) is a NodeKind
with a closed, discriminated props payload — you cannot construct a text node
with image fields, because the type forbids it.

Layout uses integer coordinates only (no floats — NaN/Infinity/drift are
unrepresentable, per CONSTRUCTIVE_MODELING § integer-only coordinates).
Colors/sizes/spacing/radii are closed token enums, not free strings.
"""

from __future__ import annotations

from enum import Enum
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Closed token scales (from DESIGN.md). A new token is a decision, not a habit.
# ---------------------------------------------------------------------------


class Palette(str, Enum):
    """12-color closed palette. No hex literals at render time."""

    bg = "bg"
    surface = "surface"
    surface_2 = "surface-2"
    border = "border"
    border_strong = "border-strong"
    text = "text"
    text_dim = "text-dim"
    text_faint = "text-faint"
    accent = "accent"
    accent_hover = "accent-hover"
    accent_pressed = "accent-pressed"
    danger = "danger"


class TypeScale(str, Enum):
    """6 strict integer px sizes."""

    display = "display"  # 28
    title = "title"  # 20
    heading = "heading"  # 15
    body = "body"  # 13
    label = "label"  # 12
    caption = "caption"  # 11


# Pixel values for the type scale (single source of truth at render time).
TYPE_PX: dict[TypeScale, int] = {
    TypeScale.display: 28,
    TypeScale.title: 20,
    TypeScale.heading: 15,
    TypeScale.body: 13,
    TypeScale.label: 12,
    TypeScale.caption: 11,
}


class Spacing(int, Enum):
    """Strict 8-point grid (extended)."""

    s0 = 2
    s1 = 4
    s2 = 8
    s3 = 12
    s4 = 16
    s5 = 24
    s6 = 32
    s7 = 48
    s8 = 64


class Radius(int, Enum):
    control = 2
    card = 4
    panel = 6
    dialog = 8
    pill = 999


# ---------------------------------------------------------------------------
# Layout — integer-only boxes. No floats anywhere.
# ---------------------------------------------------------------------------


class LayoutBox(BaseModel):
    """Integer rect. x/y/w/h are whole pixels — fractional drift is unrepresentable."""

    x: int = 0
    y: int = 0
    w: int = 0
    h: int = 0


class Flex(str, Enum):
    row = "row"
    column = "column"


class StyleProps(BaseModel):
    """Resolved-by-token styling. Every field is a token enum, never a literal."""

    bg: Palette | None = None
    fg: Palette | None = None
    border: Palette | None = None
    radius: Radius | None = None
    pad: Spacing | None = None
    gap: Spacing | None = None
    flex: Flex | None = None


# ---------------------------------------------------------------------------
# Node kinds — discriminated union on `kind`. Props are kind-specific.
# ---------------------------------------------------------------------------

NodeId = str


class TextProps(BaseModel):
    kind: Literal["text"] = "text"
    text: str = "Text"
    size: TypeScale = TypeScale.body
    color: Palette = Palette.text


class ButtonProps(BaseModel):
    kind: Literal["button"] = "button"
    label: str = "Action"
    href: str = ""
    variant: Literal["primary", "ghost", "danger"] = "primary"


class ImageProps(BaseModel):
    kind: Literal["image"] = "image"
    src: str = ""
    alt: str = ""
    radius: Radius = Radius.card


class LinkProps(BaseModel):
    kind: Literal["link"] = "link"
    text: str = "Link"
    href: str = "#"


class ContainerProps(BaseModel):
    kind: Literal["container"] = "container"
    layout: Flex = Flex.column
    pad: Spacing = Spacing.s4
    gap: Spacing = Spacing.s3
    bg: Palette | None = None
    radius: Radius | None = None


class SectionProps(BaseModel):
    kind: Literal["section"] = "section"
    pad: Spacing = Spacing.s8
    bg: Palette | None = None
    layout: Flex = Flex.column
    gap: Spacing = Spacing.s5


class CardProps(BaseModel):
    kind: Literal["card"] = "card"
    layout: Flex = Flex.column
    pad: Spacing = Spacing.s5
    gap: Spacing = Spacing.s3
    bg: Palette = Palette.surface
    radius: Radius = Radius.card


class HeroProps(BaseModel):
    kind: Literal["hero"] = "hero"
    title: str = "Build apps that stay alive"
    subtitle: str = "A workbench where invalid states are unrepresentable."
    cta: str = "Get started"
    bg: Palette | None = None


class NavProps(BaseModel):
    kind: Literal["nav"] = "nav"
    brand: str = "valoric"
    links: list[str] = Field(default_factory=lambda: ["Work", "Pricing", "Docs"])


class DividerProps(BaseModel):
    kind: Literal["divider"] = "divider"
    color: Palette = Palette.border


class SpacerProps(BaseModel):
    kind: Literal["spacer"] = "spacer"
    height: Spacing = Spacing.s5


# Discriminated union: the `kind` field selects the payload.
NodeProps = Annotated[
    Union[
        TextProps,
        ButtonProps,
        ImageProps,
        LinkProps,
        ContainerProps,
        SectionProps,
        CardProps,
        HeroProps,
        NavProps,
        DividerProps,
        SpacerProps,
    ],
    Field(discriminator="kind"),
]


class NodeKind(str, Enum):
    text = "text"
    button = "button"
    image = "image"
    link = "link"
    container = "container"
    section = "section"
    card = "card"
    hero = "hero"
    nav = "nav"
    divider = "divider"
    spacer = "spacer"


class Node(BaseModel):
    """One node in the document tree. id is the stable address for events."""

    id: NodeId
    kind: NodeKind
    props: NodeProps
    children: list[NodeId] = Field(default_factory=list)
    layout: LayoutBox = Field(default_factory=LayoutBox)
    name: str = ""  # human label (auto-derived from props if empty)


class Document(BaseModel):
    """The canonical app document: a root id + flat node map (IR, not DOM)."""

    root: NodeId = "root"
    nodes: dict[NodeId, Node] = Field(default_factory=dict)
    title: str = "Untitled"
