"""Notion-style block editor state.

A page IS a document. Every block IS a node. Every edit IS a typed event
through the grammar gate. The fold produces the page; the UI projects it as
a block editor. Inline editing, slash-command palette, keyboard shortcuts,
and a page-tree sidebar — all proven-engine primitives, no special cases.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, TypedDict

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from valoric_reflex.engine.events import Event, Kind, Payload, Writer
from valoric_reflex.engine.fold import blank_seed, fold, fold_from
from valoric_reflex.engine.grammar import validate_event
from valoric_reflex.engine.log import Log
from valoric_reflex.engine.model import (
    BulletListProps,
    CodeProps,
    Document,
    HeadingProps,
    Node,
    NodeId,
    NodeKind,
    NumberedListProps,
    QuoteProps,
    TextProps,
    TodoProps,
    ToggleProps,
    CalloutProps,
    PageProps,
)

# ---------------------------------------------------------------------------
# Slash-command palette entries. Each maps to a block kind + default props.
# ---------------------------------------------------------------------------

_SLASH_COMMANDS: list[dict[str, Any]] = [
    {"kind": "text", "label": "Text", "icon": "type", "description": "Plain text"},
    {"kind": "heading", "label": "Heading 1", "icon": "heading-1", "description": "Large heading", "level": 1},
    {"kind": "heading", "label": "Heading 2", "icon": "heading-2", "description": "Medium heading", "level": 2},
    {"kind": "heading", "label": "Heading 3", "icon": "heading-3", "description": "Small heading", "level": 3},
    {"kind": "todo", "label": "To-do", "icon": "check-square", "description": "Track a task"},
    {"kind": "bullet_list", "label": "Bullet List", "icon": "list", "description": "Unordered list"},
    {"kind": "numbered_list", "label": "Numbered List", "icon": "list-ordered", "description": "Ordered list"},
    {"kind": "toggle", "label": "Toggle", "icon": "chevron-right", "description": "Collapsible section"},
    {"kind": "quote", "label": "Quote", "icon": "quote", "description": "Block quote"},
    {"kind": "callout", "label": "Callout", "icon": "alert-circle", "description": "Highlighted callout"},
    {"kind": "code", "label": "Code", "icon": "code", "description": "Code block"},
    {"kind": "divider", "label": "Divider", "icon": "minus", "description": "Horizontal rule"},
    {"kind": "image", "label": "Image", "icon": "image", "description": "Image block"},
    {"kind": "page", "label": "Page", "icon": "file-plus-2", "description": "Nested page"},
]

# Block kinds that hold editable text (for inline editing + content rows).
_TEXT_FIELDS: dict[str, str] = {
    "text": "text",
    "heading": "text",
    "todo": "text",
    "bullet_list": "text",
    "numbered_list": "text",
    "toggle": "title",
    "quote": "text",
    "callout": "text",
    "code": "text",
    "page": "title",
}


class BlockRow(TypedDict, total=False):
    """One precomputed render-row for a block. Plain values only so the UI
    render fn only does .get() + rx.cond — no Python if/or on Vars."""

    id: str
    kind: str
    depth: int
    # text-bearing blocks
    text: str
    # heading
    level: int
    # todo
    checked: bool
    # numbered_list
    number: int
    # toggle
    title: str
    expanded: bool
    # callout
    emoji: str
    # code
    language: str
    # page
    icon: str
    # resolved label (name || kind) so render never does `name or kind`
    label: str
    # has children (for toggle rendering)
    has_children: bool


class NotionState(rx.State):
    """Notion-style block editor. Owns the page ledger; everything is a projection."""

    # --- the ledger (source of truth) ---
    _log: list[dict] = []

    # --- selection + inline editing ---
    selected: str = ""
    editing: str = ""  # block id being inline-edited, or ""
    draft: str = ""  # live text draft while editing

    # --- slash-command palette ---
    show_slash: bool = False
    slash_query: str = ""
    slash_index: int = 0  # keyboard-navigated index

    # --- sidebar page tree ---
    pages: list[dict] = [{"id": "root", "name": "Getting Started", "icon": "📄", "parent": ""}]
    current_page_id: str = "root"

    # --- toast ---
    toast: str = ""

    # ------------------------------------------------------------------
    # Ledger helpers
    # ------------------------------------------------------------------
    def _log_obj(self) -> Log:
        return Log([Event(**e) for e in self._log])

    def _append_to_log(self, event: Event) -> None:
        self._log.append(event.model_dump(mode="json"))

    # ------------------------------------------------------------------
    # Derived views
    # ------------------------------------------------------------------
    @rx.var
    def doc(self) -> Document:
        return fold_from(blank_seed(), self._log_obj().events)

    @rx.var
    def blocks(self) -> list[BlockRow]:
        """Flat render-order rows for every block in the page."""
        doc = self.doc
        root = doc.nodes.get(doc.root)
        if root is None:
            return []
        rows: list[BlockRow] = []
        stack: list[tuple[str, int]] = [(c, 1) for c in reversed(root.children)]
        while stack:
            nid, depth = stack.pop()
            node = doc.nodes.get(nid)
            if node is None:
                continue
            row = self._block_row_for(node, depth)
            rows.append(row)
            for c in reversed(node.children):
                stack.append((c, depth + 1))
        return rows

    def _block_row_for(self, node: Node, depth: int) -> BlockRow:
        kind = node.kind.value
        p = node.props
        row: BlockRow = {
            "id": node.id,
            "kind": kind,
            "depth": depth,
            "label": node.name or kind,
            "has_children": bool(node.children),
        }
        if kind == "text":
            row["text"] = p.text
        elif kind == "heading":
            row["text"] = p.text
            row["level"] = p.level
        elif kind == "todo":
            row["text"] = p.text
            row["checked"] = p.checked
        elif kind == "bullet_list":
            row["text"] = p.text
        elif kind == "numbered_list":
            row["text"] = p.text
            row["number"] = p.number
        elif kind == "toggle":
            row["title"] = p.title
            row["expanded"] = False  # UI state, not document state
        elif kind == "quote":
            row["text"] = p.text
        elif kind == "callout":
            row["text"] = p.text
            row["emoji"] = p.emoji
        elif kind == "code":
            row["text"] = p.text
            row["language"] = p.language
        elif kind == "page":
            row["title"] = p.title
            row["icon"] = p.icon
        return row

    @rx.var
    def slash_commands(self) -> list[dict]:
        q = self.slash_query.strip().lower()
        if not q:
            return _SLASH_COMMANDS
        return [
            c for c in _SLASH_COMMANDS
            if q in c["label"].lower() or q in c["kind"].lower()
        ]

    @rx.var
    def page_tree(self) -> list[dict]:
        return self.pages

    @rx.var
    def current_page_name(self) -> str:
        for p in self.pages:
            if p["id"] == self.current_page_id:
                return p["name"]
        return "Untitled"

    @rx.var
    def block_count(self) -> int:
        return len(self._log)

    # ------------------------------------------------------------------
    # Selection
    # ------------------------------------------------------------------
    def select(self, block_id: str) -> None:
        self.selected = block_id

    # ------------------------------------------------------------------
    # Inline editing
    # ------------------------------------------------------------------
    def start_edit(self, block_id: str) -> None:
        node = self.doc.nodes.get(block_id)
        if node is None:
            return
        field = _TEXT_FIELDS.get(node.kind.value)
        if field is None:
            return
        self.selected = block_id
        self.editing = block_id
        self.draft = getattr(node.props, field, "")

    def set_draft(self, value: str) -> None:
        self.draft = value

        # Detect "/" trigger for slash palette
        if value == "/" and not self.show_slash:
            self.show_slash = True
            self.slash_query = ""
            self.slash_index = 0
        elif self.show_slash:
            # Strip the leading "/" and use rest as query
            self.slash_query = value[1:].strip()
            self.slash_index = 0

    def commit_draft(self) -> None:
        """Commit the inline edit as a typed Set event through the gate."""
        block_id = self.editing
        if not block_id:
            return
        node = self.doc.nodes.get(block_id)
        if node is None:
            self.editing = ""
            return
        field = _TEXT_FIELDS.get(node.kind.value)
        if field is None:
            self.editing = ""
            return
        value = self.draft
        # If slash palette is active, don't commit text — let slash handle it
        if self.show_slash:
            return
        self._commit_field(block_id, field, value)
        self.editing = ""
        self.draft = ""

    def cancel_edit(self) -> None:
        self.editing = ""
        self.draft = ""
        self.show_slash = False

    def _commit_field(self, block_id: str, field: str, value: Any) -> None:
        node = self.doc.nodes.get(block_id)
        if node is None or not hasattr(node.props, field):
            return
        current = getattr(node.props, field, "")
        # Convert non-string values (e.g. bool from checkboxes) to string for coercion
        if isinstance(value, bool):
            str_value = "true" if value else "false"
        elif isinstance(value, (int, float)):
            str_value = str(value)
        else:
            str_value = str(value) if value is not None else ""
        typed_value = _coerce(str_value, current)
        event = Event(
            writer=Writer.Human,
            kind=Kind.Set,
            payload=Payload(node=block_id, fields={field: typed_value}),
        )
        refusal = validate_event(self.doc, event)
        if refusal:
            self.toast = str(refusal)
            return
        self._append_to_log(event)
        self.toast = ""

    @rx.event
    def update_field(self, block_id: str, field: str, value: str) -> None:
        """Public event handler for UI on_change. Accepts string values."""
        self._commit_field(block_id, field, value)

    # ------------------------------------------------------------------
    # Block operations
    # ------------------------------------------------------------------
    def add_block(self, after_id: str = "", kind: str = "text", **props: Any) -> None:
        """Add a new block. If after_id is given, insert after it; else append to root."""
        doc = self.doc
        parent_id = doc.root
        index = -1

        # Find insertion point
        if after_id and after_id in doc.nodes:
            # Insert after the target block at the same level
            root_node = doc.nodes.get(doc.root)
            if root_node and after_id in root_node.children:
                idx = root_node.children.index(after_id)
                index = idx + 1

        # The fold engine uses `child` (kind name) as the node id for Add events,
        # so the Set event must target the same id.
        block_id = kind

        event = Event(
            writer=Writer.Human,
            kind=Kind.Add,
            payload=Payload(node=parent_id, child=kind, name=kind, index=index),
        )
        refusal = validate_event(doc, event)
        if refusal:
            self.toast = str(refusal)
            return
        self._append_to_log(event)

        # Set any extra props on the new block
        if props:
            set_event = Event(
                writer=Writer.Human,
                kind=Kind.Set,
                payload=Payload(node=block_id, fields=props),
            )
            self._append_to_log(set_event)

        self.toast = f"Added {kind}"
        # Auto-start editing the new block
        self.editing = block_id
        self.draft = ""

    def remove_block(self, block_id: str) -> None:
        if not block_id or block_id == self.doc.root:
            return
        event = Event(
            writer=Writer.Human,
            kind=Kind.Remove,
            payload=Payload(node=block_id),
        )
        refusal = validate_event(self.doc, event)
        if refusal:
            self.toast = str(refusal)
            return
        self._append_to_log(event)
        if self.selected == block_id:
            self.selected = ""
        if self.editing == block_id:
            self.editing = ""
        self.toast = "Removed"

    def toggle_todo(self, block_id: str) -> None:
        node = self.doc.nodes.get(block_id)
        if node is None or node.kind != NodeKind.todo:
            return
        new_checked = not node.props.checked
        self._commit_field(block_id, "checked", str(new_checked))

    def insert_from_slash(self, kind: str, level: int = 1, number: int = 1, emoji: str = "💡") -> None:
        """Insert a block from the slash palette after the editing block.
        Extra params (level/number/emoji) are used only by the kinds that need them."""
        after_id = self.editing
        self.show_slash = False
        self.editing = ""
        self.draft = ""
        props: dict[str, Any] = {}
        if kind == "heading":
            props["level"] = level
        elif kind == "numbered_list":
            props["number"] = number
        elif kind == "callout":
            props["emoji"] = emoji
        self.add_block(after_id=after_id, kind=kind, **props)

    # ------------------------------------------------------------------
    # Keyboard shortcuts
    # ------------------------------------------------------------------
    def on_key(self, key: str) -> None:
        """Handle keyboard shortcuts. Called by the UI on keydown."""
        if self.show_slash:
            if key == "Enter":
                cmds = self.slash_commands
                if cmds and 0 <= self.slash_index < len(cmds):
                    cmd = cmds[self.slash_index]
                    self.insert_from_slash(cmd["kind"], **{k: v for k, v in cmd.items() if k not in ("kind", "label", "icon", "description")})
                self.show_slash = False
            elif key == "Escape":
                self.show_slash = False
                self.editing = ""
                self.draft = ""
            elif key == "ArrowDown":
                self.slash_index = min(self.slash_index + 1, len(self.slash_commands) - 1)
            elif key == "ArrowUp":
                self.slash_index = max(self.slash_index - 1, 0)
            return

        if key == "Enter" and self.editing:
            if not self.draft.strip():
                # Empty block: just commit (creates empty text)
                pass
            self.commit_draft()
            # Add a new text block after current
            self.add_block(after_id=self.editing)
        elif key == "Backspace" and self.editing and not self.draft:
            # Empty block + backspace = remove
            self.remove_block(self.editing)
        elif key == "Escape" and self.editing:
            self.cancel_edit()

    # ------------------------------------------------------------------
    # Page operations
    # ------------------------------------------------------------------
    def add_page(self, name: str = "Untitled") -> None:
        page_id = _fresh_id(self.doc, "page")
        self.pages.append({"id": page_id, "name": name, "icon": "📄", "parent": ""})
        self.toast = f"Added page: {name}"

    def navigate_to(self, page_id: str) -> None:
        self.current_page_id = page_id
        self.selected = ""
        self.editing = ""
        self._log = []  # In v1, each page has its own empty ledger
        self.toast = f"Navigated to {page_id}"


def _coerce(value: str, current) -> object:
    """Coerce an inline-edit string to the python type of the current value."""
    if isinstance(current, bool):
        return value.lower() in ("true", "1", "yes", "on")
    if isinstance(current, int):
        try:
            return int(value)
        except ValueError:
            try:
                return int(float(value))
            except ValueError:
                return value
    if isinstance(current, float):
        try:
            return float(value)
        except ValueError:
            return value
    return value


def _fresh_id(doc: Document, prefix: str = "n") -> str:
    """Generate a unique node id."""
    i = len(doc.nodes)
    candidate = f"{prefix}_{i}"
    while candidate in doc.nodes:
        i += 1
        candidate = f"{prefix}_{i}"
    return candidate
