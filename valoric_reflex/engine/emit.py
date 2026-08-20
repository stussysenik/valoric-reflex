"""Projections: Document -> rendered surfaces (HTML, code text).

The Face Law: every pixel / character the surface paints is UI = f(theme, document) —
a token resolved from a named scale, never a literal invented at render time.

Two projections:
- to_html(doc): self-contained HTML page (the preview + the published artifact).
- to_code(doc): readable source projection shown in the code panel.
"""

from __future__ import annotations

from html import escape

from .model import (
    BulletListProps,
    ButtonProps,
    CalloutProps,
    CardProps,
    CodeProps,
    ContainerProps,
    DividerProps,
    Document,
    HeadingProps,
    HeroProps,
    ImageProps,
    LinkProps,
    NavProps,
    Node,
    NumberedListProps,
    PageProps,
    Palette,
    QuoteProps,
    Radius,
    SectionProps,
    SpacerProps,
    TextProps,
    TodoProps,
    ToggleProps,
    TypeScale,
    TYPE_PX,
)

# Token -> CSS value. Single source of truth for resolution.
_PALETTE_CSS: dict[Palette, tuple[str, str]] = {
    # (dark, light)
    Palette.bg: ("#0E0E10", "#FFFFFF"),
    Palette.surface: ("#17171C", "#F7F7F8"),
    Palette.surface_2: ("#1F1F26", "#E5E5E8"),
    Palette.border: ("#2C2C35", "#D4D4D9"),
    Palette.border_strong: ("#3A3A45", "#C2C2CC"),
    Palette.text: ("#EDEDF0", "#111118"),
    Palette.text_dim: ("#9A9AA6", "#575766"),
    Palette.text_faint: ("#63636E", "#8E8E99"),
    Palette.accent: ("#5C7CFF", "#5C7CFF"),
    Palette.accent_hover: ("#7192FF", "#4665E0"),
    Palette.accent_pressed: ("#4665E0", "#2C4299"),
    Palette.danger: ("#FF5C5C", "#E53935"),
}

_RADIUS_PX: dict[Radius, int] = {
    Radius.control: 2,
    Radius.card: 4,
    Radius.panel: 6,
    Radius.dialog: 8,
    Radius.pill: 999,
}


def _c(palette: Palette | None, *, dark: bool = True) -> str:
    """Resolve a palette token to a hex color."""
    if palette is None:
        return "transparent"
    return _PALETTE_CSS[palette][0 if dark else 1]


def _sp(v: int) -> str:
    return f"{v}px"


def _radius(r: Radius | None) -> str:
    if r is None:
        return "0"
    return f"{_RADIUS_PX[r]}px"


def _node_style(n: Node, *, dark: bool = False) -> str:
    """Inline style for a node, resolved from tokens. No literals."""
    parts: list[str] = []
    p = n.props
    # kind-specific token resolution
    if isinstance(p, TextProps):
        parts.append(f"font-size:{_sp(TYPE_PX[p.size])}")
        parts.append(f"color:{_c(p.color, dark=dark)}")
        parts.append("margin:0")
        if p.size in (TypeScale.display, TypeScale.title, TypeScale.heading):
            parts.append("font-weight:600")
    elif isinstance(p, ButtonProps):
        if p.variant == "primary":
            parts.append(f"background:{_c(Palette.accent, dark=dark)}")
            parts.append("color:#FFFFFF")
        elif p.variant == "danger":
            parts.append(f"background:{_c(Palette.danger, dark=dark)}")
            parts.append("color:#FFFFFF")
        else:
            parts.append("background:transparent")
            parts.append(f"color:{_c(Palette.accent, dark=dark)}")
            parts.append(f"border:1px solid {_c(Palette.accent, dark=dark)}")
        parts.append(f"border-radius:{_radius(Radius.pill)}")
        parts.append("padding:10px 20px")
        parts.append("font-weight:600")
        parts.append("cursor:pointer")
        parts.append("border:none")
    elif isinstance(p, (ContainerProps, SectionProps, CardProps)):
        if isinstance(p, ContainerProps) and p.bg:
            parts.append(f"background:{_c(p.bg, dark=dark)}")
        if isinstance(p, SectionProps) and p.bg:
            parts.append(f"background:{_c(p.bg, dark=dark)}")
        if isinstance(p, CardProps):
            parts.append(f"background:{_c(p.bg, dark=dark)}")
            parts.append(f"border:1px solid {_c(Palette.border, dark=dark)}")
        if isinstance(p, ContainerProps) and p.radius:
            parts.append(f"border-radius:{_radius(p.radius)}")
        if isinstance(p, CardProps):
            parts.append(f"border-radius:{_radius(p.radius)}")
        parts.append(f"padding:{_sp(p.pad)}")
        parts.append("display:flex")
        flex = getattr(p, "layout", None)
        parts.append(f"flex-direction:{flex.value if flex else 'column'}")
        parts.append(f"gap:{_sp(p.gap)}")
    elif isinstance(p, HeroProps):
        if p.bg:
            parts.append(f"background:{_c(p.bg, dark=dark)}")
        parts.append(f"padding:{_sp(48)}")
        parts.append("display:flex")
        parts.append("flex-direction:column")
        parts.append(f"gap:{_sp(16)}")
        parts.append("align-items:center")
        parts.append("text-align:center")
    elif isinstance(p, NavProps):
        parts.append(f"background:{_c(Palette.surface, dark=dark)}")
        parts.append(f"border-bottom:1px solid {_c(Palette.border, dark=dark)}")
        parts.append("display:flex")
        parts.append("align-items:center")
        parts.append("justify-content:space-between")
        parts.append(f"padding:{_sp(16)} {_sp(24)}")
    elif isinstance(p, ImageProps):
        parts.append(f"border-radius:{_radius(p.radius)}")
        parts.append("object-fit:cover")
        parts.append("width:100%")
    elif isinstance(p, DividerProps):
        parts.append("height:1px")
        parts.append(f"background:{_c(p.color, dark=dark)}")
        parts.append("border:none")
    elif isinstance(p, SpacerProps):
        parts.append(f"height:{_sp(p.height)}")
    elif isinstance(p, HeadingProps):
        sizes = {1: 32, 2: 24, 3: 18}
        parts.append(f"font-size:{_sp(sizes.get(p.level, 24))}")
        parts.append("font-weight:700")
        parts.append(f"color:{_c(Palette.text, dark=dark)}")
        parts.append("margin:0")
    elif isinstance(p, (TodoProps, BulletListProps, NumberedListProps)):
        parts.append(f"color:{_c(Palette.text, dark=dark)}")
        parts.append("margin:0")
    elif isinstance(p, ToggleProps):
        parts.append(f"color:{_c(Palette.text, dark=dark)}")
        parts.append("font-weight:600")
    elif isinstance(p, QuoteProps):
        parts.append(f"color:{_c(Palette.text_dim, dark=dark)}")
        parts.append(f"border-left:3px solid {_c(Palette.border, dark=dark)}")
        parts.append("padding-left:12px")
        parts.append("font-style:italic")
        parts.append("margin:0")
    elif isinstance(p, CalloutProps):
        parts.append(f"background:{_c(Palette.surface_2, dark=dark)}")
        parts.append(f"border-radius:{_radius(Radius.card)}")
        parts.append(f"padding:{_sp(12)}")
        parts.append(f"color:{_c(Palette.text, dark=dark)}")
    elif isinstance(p, CodeProps):
        parts.append(f"font-family:monospace")
        parts.append(f"background:{_c(Palette.surface_2, dark=dark)}")
        parts.append(f"border-radius:{_radius(Radius.card)}")
        parts.append(f"padding:{_sp(12)}")
        parts.append(f"color:{_c(Palette.text, dark=dark)}")
        parts.append("white-space:pre-wrap")
    elif isinstance(p, PageProps):
        parts.append(f"color:{_c(Palette.accent, dark=dark)}")
        parts.append("font-weight:500")
        parts.append(f"background:{_c(Palette.surface, dark=dark)}")
        parts.append(f"border-radius:{_radius(Radius.control)}")
        parts.append(f"padding:{_sp(4)} {_sp(8)}")
    return ";".join(parts)


def _render_node(n: Node, doc: Document, *, dark: bool = False) -> str:
    """Render one node to an HTML string."""
    style = _node_style(n, dark=dark)
    style_attr = f' style="{style}"' if style else ""
    p = n.props

    if isinstance(p, TextProps):
        tag = "p"
        if p.size == TypeScale.display:
            tag = "h1"
        elif p.size == TypeScale.title:
            tag = "h2"
        elif p.size == TypeScale.heading:
            tag = "h3"
        return f"<{tag}{style_attr}>{escape(p.text)}</{tag}>"

    if isinstance(p, ButtonProps):
        href = f' href="{escape(p.href)}"' if p.href else ""
        return f'<a{href}{style_attr}><button style="{style}">{escape(p.label)}</button></a>' if href else f"<button{style_attr}>{escape(p.label)}</button>"

    if isinstance(p, LinkProps):
        return f'<a href="{escape(p.href)}" style="text-decoration:none"><span{style_attr}>{escape(p.text)}</span></a>'

    if isinstance(p, ImageProps):
        src = escape(p.src) or "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?w=800&auto=format&fit=crop&q=80"
        return f'<img src="{src}" alt="{escape(p.alt)}"{style_attr}/>'

    if isinstance(p, NavProps):
        links = "".join(
            f'<a href="#" style="text-decoration:none;color:{_c(Palette.text_dim, dark=dark)};font-size:13px">{escape(l)}</a>'
            for l in p.links
        )
        return f'<nav{style_attr}><span style="font-weight:700;color:{_c(Palette.text, dark=dark)}">{escape(p.brand)}</span><span style="display:flex;gap:20px">{links}</span></nav>'

    if isinstance(p, HeroProps):
        title_n = n.model_copy(update={"props": TextProps(text=p.title, size=TypeScale.display, color=Palette.text)})
        sub_n = n.model_copy(update={"props": TextProps(text=p.subtitle, size=TypeScale.body, color=Palette.text_dim)})
        cta_n = n.model_copy(update={"props": ButtonProps(label=p.cta, variant="primary")})
        inner = _render_node(title_n, doc, dark=dark) + _render_node(sub_n, doc, dark=dark) + _render_node(cta_n, doc, dark=dark)
        return f"<section{style_attr}>{inner}</section>"

    if isinstance(p, DividerProps):
        return f"<hr{style_attr}/>"

    if isinstance(p, SpacerProps):
        return f"<div{style_attr}></div>"

    if isinstance(p, HeadingProps):
        tags = {1: "h1", 2: "h2", 3: "h3"}
        tag = tags.get(p.level, "h2")
        return f"<{tag}{style_attr}>{escape(p.text)}</{tag}>"

    if isinstance(p, TodoProps):
        checked = "checked" if p.checked else ""
        return f'<div{style_attr}><input type="checkbox" {checked}/> {escape(p.text)}</div>'

    if isinstance(p, BulletListProps):
        return f'<div{style_attr}><span style="margin-right:8px">•</span>{escape(p.text)}</div>'

    if isinstance(p, NumberedListProps):
        return f'<div{style_attr}><span style="margin-right:8px">{p.number}.</span>{escape(p.text)}</div>'

    if isinstance(p, ToggleProps):
        inner = "".join(
            _render_node(doc.nodes[cid], doc, dark=dark)
            for cid in n.children
            if cid in doc.nodes
        )
        return f'<details{style_attr}><summary>{escape(p.title)}</summary>{inner}</details>'

    if isinstance(p, QuoteProps):
        return f"<blockquote{style_attr}>{escape(p.text)}</blockquote>"

    if isinstance(p, CalloutProps):
        return f'<div{style_attr}><span style="margin-right:8px">{escape(p.emoji)}</span>{escape(p.text)}</div>'

    if isinstance(p, CodeProps):
        return f'<pre{style_attr}><code>{escape(p.text)}</code></pre>'

    if isinstance(p, PageProps):
        return f'<div{style_attr}><span style="margin-right:6px">{escape(p.icon)}</span>{escape(p.title)}</div>'

    # Container-ish: recurse into children
    if isinstance(p, (ContainerProps, SectionProps, CardProps)):
        kids = "".join(
            _render_node(doc.nodes[cid], doc, dark=dark)
            for cid in n.children
            if cid in doc.nodes
        )
        tag = "section" if isinstance(p, SectionProps) else "div"
        return f"<{tag}{style_attr}>{kids}</{tag}>"

    return f"<div{style_attr}></div>"


def to_html(doc: Document, *, dark: bool = False) -> str:
    """Self-contained HTML page — the preview AND the published artifact."""
    root = doc.nodes.get(doc.root)
    if not root:
        return "<html><body>Empty document</body></html>"
    body = "".join(
        _render_node(doc.nodes[cid], doc, dark=dark)
        for cid in root.children
        if cid in doc.nodes
    )
    bg = _c(Palette.bg, dark=dark)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{escape(doc.title)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: {bg}; font-family: 'IBM Plex Sans', system-ui, -apple-system, sans-serif; }}
  a {{ color: inherit; }}
  button {{ font-family: inherit; font-size: 13px; }}
</style>
</head>
<body>{body}</body>
</html>"""


def to_code(doc: Document, design_system: str = "tailwind") -> str:
    """Target-specific source projection based on active design system (Tailwind v4, UnoCSS, Pico.css, Chakra UI, Notion)."""
    ds = design_system.lower()
    header = f"// Target Framework: {design_system.upper()} Design System\n// Auto-generated by Valoric Engine\n\n"
    lines: list[str] = [header]

    def walk(node_id: str, indent: int) -> None:
        n = doc.nodes.get(node_id)
        if not n:
            return
        pad = "  " * indent
        p = n.props

        if ds == "tailwind":
            if isinstance(p, HeroProps):
                lines.append(f'{pad}<section className="flex flex-col items-center text-center gap-4 p-12 bg-slate-50 rounded-xl border border-slate-200 shadow-sm">')
                lines.append(f'{pad}  <h1 className="text-3xl font-bold text-slate-900">{escape(p.title)}</h1>')
                lines.append(f'{pad}  <p className="text-base text-slate-600">{escape(p.subtitle)}</p>')
                lines.append(f'{pad}  <button className="px-6 py-2.5 bg-blue-600 text-white font-semibold rounded-full shadow-sm hover:bg-blue-700 transition-all">{escape(p.cta)}</button>')
                lines.append(f'{pad}</section>')
            elif isinstance(p, ButtonProps):
                lines.append(f'{pad}<button className="px-5 py-2.5 bg-blue-600 text-white font-medium rounded-md hover:bg-blue-700 transition">{escape(p.label)}</button>')
            elif isinstance(p, TextProps):
                lines.append(f'{pad}<p className="text-sm text-slate-800">{escape(p.text)}</p>')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}<div className="flex flex-col gap-3 p-6 bg-white rounded-lg border border-slate-200 shadow-sm">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')
            else:
                props_dict = {k: v for k, v in p.model_dump().items() if k != "kind"}
                summary = ", ".join(f'{k}="{v}"' for k, v in props_dict.items() if v)
                lines.append(f'{pad}<div className="valoric-node" {summary}>')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')

        elif ds == "unocss":
            if isinstance(p, HeroProps):
                lines.append(f'{pad}<section class="flex col items-center text-center gap-4 p-12 bg-slate-50 rd-xl b-1 b-slate-200">')
                lines.append(f'{pad}  <h1 class="text-3xl fw-700 text-slate-900">{escape(p.title)}</h1>')
                lines.append(f'{pad}  <p class="text-base text-slate-600">{escape(p.subtitle)}</p>')
                lines.append(f'{pad}  <button class="px-6 py-2.5 bg-blue-600 text-white fw-600 rd-full">{escape(p.cta)}</button>')
                lines.append(f'{pad}</section>')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}<div class="flex col gap-3 p-6 bg-white rd-lg b-1 b-slate-200">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')
            else:
                lines.append(f'{pad}<div class="uno-{n.kind.value} p-4 rd-md">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')

        elif ds == "pico":
            if isinstance(p, HeroProps):
                lines.append(f'{pad}<article class="pico-hero">')
                lines.append(f'{pad}  <header><h1>{escape(p.title)}</h1></header>')
                lines.append(f'{pad}  <p>{escape(p.subtitle)}</p>')
                lines.append(f'{pad}  <button class="contrast">{escape(p.cta)}</button>')
                lines.append(f'{pad}</article>')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}<article>')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</article>')
            else:
                lines.append(f'{pad}<section>')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</section>')

        elif ds == "chakra":
            if isinstance(p, HeroProps):
                lines.append(f'{pad}<VStack spacing={{4}} p={{12}} bg="gray.50" borderRadius="xl" borderWidth="1px" borderColor="gray.200" align="center">')
                lines.append(f'{pad}  <Heading size="xl" color="gray.900">{escape(p.title)}</Heading>')
                lines.append(f'{pad}  <Text fontSize="md" color="gray.600">{escape(p.subtitle)}</Text>')
                lines.append(f'{pad}  <Button colorScheme="blue" borderRadius="full">{escape(p.cta)}</Button>')
                lines.append(f'{pad}</VStack>')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}<Card p={{6}} bg="white" borderRadius="md" borderWidth="1px" borderColor="gray.200">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</Card>')
            else:
                lines.append(f'{pad}<Box p={{4}} borderRadius="md">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</Box>')

        elif ds in ("cargo_p5", "cargo"):
            if isinstance(p, HeroProps):
                lines.append(f'{pad}<!-- Cargo Collective Editorial Hero + p5.js SVG Canvas -->')
                lines.append(f'{pad}<section class="cargo-hero" style="padding: 4rem; border: 2px solid #111; background: #FFF; box-shadow: 8px 8px 0 #111;">')
                lines.append(f'{pad}  <h1 style="font-family: \'Playfair Display\', serif; font-size: 3rem; margin: 0; color: #111;">{escape(p.title)}</h1>')
                lines.append(f'{pad}  <p style="font-family: monospace; color: #555; margin-top: 1rem;">Category Theory Morphism: A ──(f: Fold Log)──> B ──(g: Emit IR)──> C (DOM)</p>')
                lines.append(f'{pad}  <div id="p5-canvas-sketch" style="margin: 1.5rem 0; width: 100%; height: 180px; border: 1px dashed #7C3AED;"></div>')
                lines.append(f'{pad}  <button style="padding: 12px 24px; background: #7C3AED; color: #FFF; border: 2px solid #111; font-family: monospace; font-weight: 700; cursor: pointer;">{escape(p.cta)}</button>')
                lines.append(f'{pad}</section>')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}<article class="cargo-card" style="padding: 2rem; border: 1.5px solid #111; background: #FAFAFA; box-shadow: 4px 4px 0 #2563EB;">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</article>')
            else:
                lines.append(f'{pad}<div class="cargo-block" style="margin: 1rem 0;">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')

        elif ds == "brp":
            if isinstance(p, HeroProps):
                lines.append(f'{pad}<!-- BlueRedAndPurple.world High-Fashion Editorial -->')
                lines.append(f'{pad}<section class="brp-hero" style="padding: 5rem 2rem; background: #0E0E12; border: 1px solid #2C2C35; color: #FFF; text-align: center;">')
                lines.append(f'{pad}  <h1 style="font-family: \'Cinzel\', serif; font-size: 3.5rem; letter-spacing: 0.1em; background: linear-gradient(135deg, #2563EB, #DC2626, #7C3AED); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">{escape(p.title)}</h1>')
                lines.append(f'{pad}  <p style="font-family: monospace; color: #9A9AA6; letter-spacing: 0.05em;">{escape(p.subtitle)}</p>')
                lines.append(f'{pad}  <div style="display: flex; justify-content: center; gap: 1rem; margin-top: 2rem;">')
                lines.append(f'{pad}    <span style="padding: 4px 12px; border: 1px solid #2563EB; color: #2563EB; font-family: monospace;">BLUE</span>')
                lines.append(f'{pad}    <span style="padding: 4px 12px; border: 1px solid #DC2626; color: #DC2626; font-family: monospace;">RED</span>')
                lines.append(f'{pad}    <span style="padding: 4px 12px; border: 1px solid #7C3AED; color: #7C3AED; font-family: monospace;">PURPLE</span>')
                lines.append(f'{pad}  </div>')
                lines.append(f'{pad}</section>')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}<div class="brp-card" style="padding: 2rem; background: #17171C; border: 1px solid #2C2C35;">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')
        elif ds == "flutter":
            if isinstance(p, HeroProps):
                lines.append(f'{pad}// Flutter (Dart) - Custom Animation & Bézier Curve')
                lines.append(f'{pad}Container(')
                lines.append(f'{pad}  padding: const EdgeInsets.all(32.0),')
                lines.append(f'{pad}  decoration: BoxDecoration(')
                lines.append(f'{pad}    color: Colors.white,')
                lines.append(f'{pad}    borderRadius: BorderRadius.circular(16.0),')
                lines.append(f'{pad}    border: Border.all(color: const Color(0xFFE2E8F0)),')
                lines.append(f'{pad}    boxShadow: const [BoxShadow(color: Color(0x0A000000), blurRadius: 8)],')
                lines.append(f'{pad}  ),')
                lines.append(f'{pad}  child: Column(')
                lines.append(f'{pad}    mainAxisSize: MainAxisSize.min,')
                lines.append(f'{pad}    children: [')
                lines.append(f'{pad}      Text(')
                lines.append(f'{pad}        {escape(p.title)!r},')
                lines.append(f'{pad}        style: const TextStyle(fontSize: 28, fontWeight: FontWeight.bold, color: Color(0xFF0F172A)),')
                lines.append(f'{pad}      ),')
                lines.append(f'{pad}      const SizedBox(height: 8),')
                lines.append(f'{pad}      Text(')
                lines.append(f'{pad}        {escape(p.subtitle)!r},')
                lines.append(f'{pad}        style: const TextStyle(fontSize: 14, color: Color(0xFF475569)),')
                lines.append(f'{pad}      ),')
                lines.append(f'{pad}      const SizedBox(height: 16),')
                lines.append(f'{pad}      ElevatedButton(')
                lines.append(f'{pad}        onPressed: () {{}},')
                lines.append(f'{pad}        style: ElevatedButton.styleFrom(')
                lines.append(f'{pad}          backgroundColor: const Color(0xFF2563EB),')
                lines.append(f'{pad}          shape: const StadiumBorder(),')
                lines.append(f'{pad}        ),')
                lines.append(f'{pad}        child: Text({escape(p.cta)!r}),')
                lines.append(f'{pad}      ),')
                lines.append(f'{pad}    ],')
                lines.append(f'{pad}  ),')
                lines.append(f'{pad})')
            elif isinstance(p, ButtonProps):
                lines.append(f'{pad}ElevatedButton(')
                lines.append(f'{pad}  onPressed: () {{}},')
                lines.append(f'{pad}  child: Text({escape(p.label)!r}),')
                lines.append(f'{pad})')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}Card(')
                lines.append(f'{pad}  elevation: 2,')
                lines.append(f'{pad}  child: Padding(')
                lines.append(f'{pad}    padding: const EdgeInsets.all(16.0),')
                lines.append(f'{pad}    child: Column(')
                for cid in n.children:
                    walk(cid, indent + 3)
                lines.append(f'{pad}    ),')
                lines.append(f'{pad}  ),')
                lines.append(f'{pad})')
            else:
                lines.append(f'{pad}SizedBox(')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad})')

        else:  # notion / default
            if isinstance(p, HeroProps):
                lines.append(f'{pad}<div className="notion-page notion-hero">')
                lines.append(f'{pad}  <h1 className="notion-title">{escape(p.title)}</h1>')
                lines.append(f'{pad}  <div className="notion-callout">{escape(p.subtitle)}</div>')
                lines.append(f'{pad}  <div className="notion-action">{escape(p.cta)}</div>')
                lines.append(f'{pad}</div>')
            elif isinstance(p, CardProps):
                lines.append(f'{pad}<div className="notion-collection-item">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')
            else:
                lines.append(f'{pad}<div className="notion-block">')
                for cid in n.children:
                    walk(cid, indent + 1)
                lines.append(f'{pad}</div>')

    walk(doc.root, 0)
    return "\n".join(lines)
