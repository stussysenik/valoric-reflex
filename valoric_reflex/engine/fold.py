"""Pure fold: Log -> Document. The law: fold_from(fold(prefix), suffix) == fold(all).

Port of core/src/fold.rs. fold replays the whole log from genesis (pure).
fold_from starts from a prior document and applies only new events, sharing
everything the new events don't touch. Both paths yield byte-identical documents.
"""

from __future__ import annotations

from typing import Any

from .events import Event, Kind
from .grammar import _NODE_FIELDS
from .model import (
    BulletListProps,
    ButtonProps,
    CalloutProps,
    CardProps,
    CodeProps,
    ContainerProps,
    CounterProps,
    DividerProps,
    Document,
    HeadingProps,
    HeroProps,
    ImageProps,
    LinkProps,
    NavProps,
    Node,
    NodeId,
    NodeKind,
    NodeProps,
    NumberedListProps,
    PageProps,
    QuoteProps,
    SectionProps,
    SpacerProps,
    TextProps,
    TodoProps,
    ToggleProps,
)

# Factory: default props payload per kind.
_KIND_FACTORY: dict[NodeKind, type[NodeProps]] = {
    NodeKind.text: TextProps,
    NodeKind.button: ButtonProps,
    NodeKind.image: ImageProps,
    NodeKind.link: LinkProps,
    NodeKind.container: ContainerProps,
    NodeKind.section: SectionProps,
    NodeKind.card: CardProps,
    NodeKind.hero: HeroProps,
    NodeKind.nav: NavProps,
    NodeKind.divider: DividerProps,
    NodeKind.spacer: SpacerProps,
    NodeKind.counter: CounterProps,
    NodeKind.heading: HeadingProps,
    NodeKind.todo: TodoProps,
    NodeKind.bullet_list: BulletListProps,
    NodeKind.numbered_list: NumberedListProps,
    NodeKind.toggle: ToggleProps,
    NodeKind.quote: QuoteProps,
    NodeKind.callout: CalloutProps,
    NodeKind.code: CodeProps,
    NodeKind.page: PageProps,
}


def _make_node(node_id: NodeId, kind: NodeKind, name: str = "") -> Node:
    props = _KIND_FACTORY[kind]()
    return Node(id=node_id, kind=kind, props=props, name=name or kind.value)


def _set_field(node: Node, field: str, value: Any) -> None:
    """Write a scalar into the node's props by field name. Unknown field -> no-op
    (the grammar gate is what refuses; fold trusts validated events)."""
    if hasattr(node.props, field):
        object.__setattr__(node.props, field, value)  # pydantic: set directly


def _set_node_field(node: Node, field: str, value: Any) -> None:
    """Write a universal node-level field (name/visible/opacity/.../bg). These
    live on Node, not in the props union. The gate already validated the type."""
    if field == "layout":
        # partial rect update: merge the supplied coords into the existing box
        cur = node.layout
        node.layout = cur.model_copy(update={k: v for k, v in value.items() if hasattr(cur, k)})
        return
    if hasattr(node, field):
        object.__setattr__(node, field, value)


def _apply_event(doc: Document, event: Event) -> None:
    """Apply one validated event to the document in place."""
    p = event.payload
    if event.kind == Kind.Set:
        node = doc.nodes.get(p.node)
        if node is None:
            return
        for key, value in p.fields.items():
            # route node-level layout/style fields vs kind-specific props
            if key == "layout" or key in _NODE_FIELDS:
                _set_node_field(node, key, value)
            else:
                _set_field(node, key, value)
        return

    if event.kind == Kind.Add:
        if p.node not in doc.nodes:
            # target parent missing -> nothing to attach to
            return
        child = _make_node(p.child or _fresh_id(doc), NodeKind(p.child), p.name)
        doc.nodes[child.id] = child
        parent = doc.nodes[p.node]
        if p.index < 0 or p.index >= len(parent.children):
            parent.children.append(child.id)
        else:
            parent.children.insert(p.index, child.id)
        return

    if event.kind == Kind.Remove:
        node_id = p.node
        if node_id == doc.root or node_id not in doc.nodes:
            return
        # drop the node
        doc.nodes.pop(node_id, None)
        # detach from any parent
        for n in doc.nodes.values():
            if node_id in n.children:
                n.children.remove(node_id)
        return

    if event.kind == Kind.Move:
        node_id = p.node
        if node_id not in doc.nodes or p.to_parent not in doc.nodes:
            return
        # detach from old parent
        for n in doc.nodes.values():
            if node_id in n.children:
                n.children.remove(node_id)
        # attach to new parent
        target = doc.nodes[p.to_parent]
        if p.index < 0 or p.index >= len(target.children):
            target.children.append(node_id)
        else:
            target.children.insert(p.index, node_id)
        return

    if event.kind == Kind.Pulse:
        # A running creation fired. node must exist; fields are the runtime delta.
        # A counter pulse carries {"count": <new absolute value>}; we store it as-is
        # (the UI computes the delta, the ledger records the resulting state).
        if p.node not in doc.nodes:
            return
        rt = doc.runtime.setdefault(p.node, {})
        for key, value in p.fields.items():
            rt[key] = value
        return


def _fresh_id(doc: Document) -> NodeId:
    i = len(doc.nodes)
    while f"n{i}" in doc.nodes:
        i += 1
    return f"n{i}"


def fold(events: list[Event]) -> Document:
    """Replay the whole log from genesis. Pure."""
    doc = _blank_doc()
    for e in events:
        _apply_event(doc, e)
    return doc


def fold_from(doc: Document, events: list[Event]) -> Document:
    """Incremental: apply only new events to a copy of an existing document."""
    copy = doc.model_copy(deep=True)
    for e in events:
        _apply_event(copy, e)
    return copy


def blank_seed() -> Document:
    """A bare root container — the blank canvas for generating a NEW project.

    The golem scaffolds into this via Add/Set events exactly like any other doc;
    starting from empty is what makes generation feel like creation rather than
    editing someone else's landing page. The grammar gate still governs every
    event, so an invalid proposal is still refused by name."""
    root = Node(id="root", kind=NodeKind.container, props=ContainerProps(), name="Root")
    return Document(root="root", title="Untitled", nodes={"root": root}, runtime={})


def _blank_doc() -> Document:
    """Genesis document: a root container with a nav, hero, section, footer."""
    root = Node(id="root", kind=NodeKind.container, props=ContainerProps())
    nav = Node(id="n_nav", kind=NodeKind.nav, props=NavProps(), name="Nav")
    hero = Node(
        id="n_hero",
        kind=NodeKind.hero,
        props=HeroProps(
            title="Build apps that stay alive",
            subtitle="A workbench where invalid states are unrepresentable.",
            cta="Get started",
        ),
        name="Hero",
    )
    section = Node(
        id="n_section",
        kind=NodeKind.section,
        props=SectionProps(),
        name="Features",
    )
    card = Node(
        id="n_card",
        kind=NodeKind.card,
        props=CardProps(),
        name="Card",
    )
    heading = Node(
        id="n_heading",
        kind=NodeKind.text,
        props=TextProps(text="One document, every surface.", size=TypeScale.heading),
        name="Heading",
    )
    body = Node(
        id="n_body",
        kind=NodeKind.text,
        props=TextProps(text="Edit on the canvas, in code, or by prompt — one ledger."),
        name="Body",
    )
    cta = Node(
        id="n_cta",
        kind=NodeKind.button,
        props=ButtonProps(label="Get started", variant="primary"),
        name="CTA",
    )
    counter = Node(
        id="n_counter",
        kind=NodeKind.counter,
        props=CounterProps(label="Count"),
        name="Counter",
    )
    doc = Document(
        root="root",
        title="Valoric",
        nodes={
            "root": root,
            "n_nav": nav,
            "n_hero": hero,
            "n_section": section,
            "n_card": card,
            "n_heading": heading,
            "n_body": body,
            "n_cta": cta,
            "n_counter": counter,
        },
        # The counter's live count is seeded here as runtime state. It is a fold
        # product (kept by Pulse events), exactly like the node map is kept by
        # Add/Set — one document, every surface.
        runtime={"n_counter": {"count": 0}},
    )
    root.children = ["n_nav", "n_hero", "n_section"]
    section.children = ["n_card", "n_counter"]
    card.children = ["n_heading", "n_body", "n_cta"]
    return doc


# Import TypeScale for the blank doc without circular grief.
from .model import TypeScale  # noqa: E402,F401
