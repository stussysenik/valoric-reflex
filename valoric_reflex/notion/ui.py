"""Notion-style block editor UI.

Clean, minimal, monochrome. Every block is a node; every edit is a typed
event through the grammar gate. Inline editing, slash-command palette, page
tree sidebar. All reactive via precomputed BlockRow dicts — the render fns
only .get() + rx.cond, never Python if/or on Vars.
"""

from __future__ import annotations

import sys
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from .state import NotionState

# ---------------------------------------------------------------------------
# Design tokens — Notion-like: warm paper, single accent, system font.
# ---------------------------------------------------------------------------
BG = "#FFFFFF"
BG_HOVER = "#F7F6F3"
BG_SELECTED = "#F1F0ED"
SIDEBAR_BG = "#FBFBFA"
BORDER = "#E8E8E6"
TEXT = "#37352F"
TEXT_DIM = "#787774"
TEXT_FAINT = "#A3A2A0"
ACCENT = "#2383E2"
ACCENT_LIGHT = "#E8F0FE"
CHECKED = "#A3A2A0"

FONT = "ui-sans-serif, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, 'Apple Color Emoji', Arial, sans-serif"
FONT_MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace"


# ---------------------------------------------------------------------------
# Sidebar — page tree
# ---------------------------------------------------------------------------
def _sidebar_page(page: dict) -> rx.Component:
    is_active = NotionState.current_page_id == page.get("id", "")
    return rx.hstack(
        rx.text(page.get("icon", "📄"), size="2"),
        rx.text(page.get("name", "Untitled"), size="2", color=rx.cond(is_active, TEXT, TEXT_DIM), font_weight=rx.cond(is_active, "600", "400")),
        spacing="2",
        padding="6px 12px",
        width="100%",
        border_radius="4px",
        background_color=rx.cond(is_active, BG_HOVER, "transparent"),
        on_click=NotionState.navigate_to(page.get("id", "")),
        cursor="pointer",
        align_items="center",
        _hover={"background_color": BG_HOVER},
    )


def sidebar() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.text("📓", size="3"),
            rx.text("valoric", size="2", color=TEXT, font_weight="700"),
            spacing="2",
            padding="12px 16px",
            align_items="center",
            border_bottom=f"1px solid {BORDER}",
        ),
        rx.button(
            rx.icon(tag="plus", size=14),
            "New page",
            style={
                "background_color": "transparent", "color": TEXT_DIM,
                "font_size": "13px", "padding": "6px 16px", "width": "100%",
                "justify_content": "flex-start", "border_radius": "0", "border": "none",
                "_hover": {"background_color": BG_HOVER},
            },
            on_click=lambda: NotionState.add_page(),
        ),
        rx.scroll_area(
            rx.vstack(
                rx.foreach(NotionState.page_tree, _sidebar_page),
                align_items="start", width="100%", spacing="1", padding="8px 8px",
            ),
            height="100%",
        ),
        width="240px", height="100%", background_color=SIDEBAR_BG,
        border_right=f"1px solid {BORDER}", align_items="start", spacing="0",
    )


# ---------------------------------------------------------------------------
# Slash-command palette
# ---------------------------------------------------------------------------
def _slash_item(idx: int, kind: str, label: str, icon: str, description: str,
                level: int = 1, number: int = 1, emoji: str = "💡") -> rx.Component:
    is_active = NotionState.slash_index == idx
    return rx.hstack(
        rx.icon(tag=icon, size=16, color=TEXT_DIM),
        rx.vstack(
            rx.text(label, size="2", color=TEXT, font_weight="500"),
            rx.text(description, size="1", color=TEXT_FAINT),
            spacing="0", align_items="start",
        ),
        spacing="3", padding="8px 12px", width="100%",
        background_color=rx.cond(is_active, ACCENT_LIGHT, "transparent"),
        border_radius="4px", cursor="pointer",
        on_click=NotionState.insert_from_slash(kind, level=level, number=number, emoji=emoji),
        _hover={"background_color": rx.cond(is_active, ACCENT_LIGHT, BG_HOVER)},
        align_items="center",
    )


def slash_palette() -> rx.Component:
    return rx.cond(
        NotionState.show_slash,
        rx.box(
            rx.vstack(
                rx.text("BLOCKS", size="1", color=TEXT_FAINT, font_weight="600", letter_spacing="0.05em", padding="8px 12px 4px 12px"),
                _slash_item(0, "text", "Text", "type", "Plain text"),
                _slash_item(1, "heading", "Heading 1", "hash", "Large heading", level=1),
                _slash_item(2, "heading", "Heading 2", "hash", "Medium heading", level=2),
                _slash_item(3, "heading", "Heading 3", "hash", "Small heading", level=3),
                _slash_item(4, "todo", "To-do", "check", "Track a task"),
                _slash_item(5, "bullet_list", "Bullet List", "list", "Unordered list"),
                _slash_item(6, "numbered_list", "Numbered List", "list", "Ordered list"),
                _slash_item(7, "toggle", "Toggle", "chevron-right", "Collapsible section"),
                _slash_item(8, "quote", "Quote", "quote", "Block quote"),
                _slash_item(9, "callout", "Callout", "info", "Highlighted callout"),
                _slash_item(10, "code", "Code", "code", "Code block"),
                _slash_item(11, "divider", "Divider", "minus", "Horizontal rule"),
                _slash_item(12, "image", "Image", "image", "Image block"),
                _slash_item(13, "page", "Page", "file-plus", "Nested page"),
                align_items="start", width="100%", spacing="0",
            ),
            width="280px", max_height="400px", background_color=BG,
            border=f"1px solid {BORDER}", border_radius="6px",
            box_shadow="0 4px 24px rgba(0,0,0,0.08)", overflow="auto",
            position="absolute", top="100%", left="0", z_index="100", margin_top="4px",
        ),
        rx.box(),
    )


# ---------------------------------------------------------------------------
# Block renderers — one function per kind, all using rx.cond.
# ---------------------------------------------------------------------------

def _todo_block(row: dict) -> rx.Component:
    block_id = row.get("id", "")
    checked = row.get("checked", False)
    return rx.box(
        rx.hstack(
            rx.checkbox(
                checked=checked,
                on_change=lambda v: NotionState.update_field(block_id, "checked", v),
            ),
            rx.cond(
                NotionState.editing == block_id,
                rx.input(
                    value=NotionState.draft,
                    on_change=NotionState.set_draft,
                    on_blur=NotionState.commit_draft,
                    background_color="transparent", border="none",
                    color=TEXT, font_size="15px", padding="4px 0", flex="1",
                    _focus={"outline": "none"}, auto_focus=True,
                ),
                rx.text(
                    row.get("text", ""), size="2",
                    color=rx.cond(checked, CHECKED, TEXT),
                    text_decoration=rx.cond(checked, "line-through", "none"),
                    cursor="text", flex="1",
                    on_click=NotionState.start_edit(block_id),
                ),
            ),
            spacing="2", padding="2px 8px", width="100%",
        ),
        width="100%",
    )


def _heading_block(row: dict) -> rx.Component:
    block_id = row.get("id", "")
    level = row.get("level", 1)
    sizes = {1: "28px", 2: "22px", 3: "18px"}
    weights = {1: "700", 2: "600", 3: "600"}
    return rx.box(
        rx.cond(
            NotionState.editing == block_id,
            rx.input(
                value=NotionState.draft, on_change=NotionState.set_draft,
                on_blur=NotionState.commit_draft,
                background_color="transparent", border="none",
                color=TEXT, font_size=sizes.get(level, "22px"),
                font_weight=weights.get(level, "600"),
                padding="6px 0", width="100%", _focus={"outline": "none"}, auto_focus=True,
            ),
            rx.box(
                rx.text(
                    row.get("text", "Heading"), size="3", color=TEXT,
                    font_weight=weights.get(level, "600"),
                    font_size=sizes.get(level, "22px"),
                    cursor="text", on_click=NotionState.start_edit(block_id),
                ),
                padding="4px 8px", width="100%",
                background_color=rx.cond(NotionState.selected == block_id, BG_HOVER, "transparent"),
                border_radius="4px", _hover={"background_color": BG_HOVER},
            ),
        ),
        width="100%", on_click=NotionState.select(block_id),
    )


def _list_block(row: dict, marker: str) -> rx.Component:
    block_id = row.get("id", "")
    return rx.box(
        rx.cond(
            NotionState.editing == block_id,
            rx.hstack(
                rx.text(marker, size="2", color=TEXT, width="24px"),
                rx.input(
                    value=NotionState.draft, on_change=NotionState.set_draft,
                    on_blur=NotionState.commit_draft,
                    background_color="transparent", border="none",
                    color=TEXT, font_size="15px", padding="4px 0", flex="1",
                    _focus={"outline": "none"}, auto_focus=True,
                ),
                spacing="1", padding="2px 8px", width="100%",
            ),
            rx.hstack(
                rx.text(marker, size="2", color=TEXT, width="24px"),
                rx.text(
                    row.get("text", "List item"), size="2", color=TEXT,
                    cursor="text", flex="1", on_click=NotionState.start_edit(block_id),
                ),
                spacing="1", padding="2px 8px", width="100%",
                background_color=rx.cond(NotionState.selected == block_id, BG_HOVER, "transparent"),
                border_radius="4px", _hover={"background_color": BG_HOVER},
            ),
        ),
        width="100%", on_click=NotionState.select(block_id),
    )


def _quote_block(row: dict) -> rx.Component:
    block_id = row.get("id", "")
    return rx.box(
        rx.cond(
            NotionState.editing == block_id,
            rx.input(
                value=NotionState.draft, on_change=NotionState.set_draft,
                on_blur=NotionState.commit_draft,
                background_color="transparent", border="none",
                border_left=f"3px solid {TEXT}", color=TEXT,
                font_size="15px", font_style="italic",
                padding="4px 0 4px 12px", width="100%", _focus={"outline": "none"}, auto_focus=True,
            ),
            rx.box(
                rx.text(
                    row.get("text", "Quote"), size="2", color=TEXT, font_style="italic",
                    cursor="text", on_click=NotionState.start_edit(block_id),
                ),
                border_left=f"3px solid {TEXT}", padding_left="12px", padding_y="4px", width="100%",
            ),
        ),
        width="100%", padding="2px 8px", on_click=NotionState.select(block_id),
    )


def _callout_block(row: dict) -> rx.Component:
    block_id = row.get("id", "")
    return rx.box(
        rx.cond(
            NotionState.editing == block_id,
            rx.hstack(
                rx.text(row.get("emoji", "💡"), size="3"),
                rx.input(
                    value=NotionState.draft, on_change=NotionState.set_draft,
                    on_blur=NotionState.commit_draft,
                    background_color="transparent", border="none",
                    color=TEXT, font_size="15px", padding="4px 0", flex="1",
                    _focus={"outline": "none"}, auto_focus=True,
                ),
                spacing="2", padding="8px 12px", width="100%",
            ),
            rx.hstack(
                rx.text(row.get("emoji", "💡"), size="3"),
                rx.text(
                    row.get("text", "Callout"), size="2", color=TEXT,
                    cursor="text", flex="1", on_click=NotionState.start_edit(block_id),
                ),
                spacing="2", padding="8px 12px", width="100%",
                background_color="#F1F0ED", border_radius="4px",
            ),
        ),
        width="100%", padding="2px 8px", on_click=NotionState.select(block_id),
    )


def _code_block(row: dict) -> rx.Component:
    block_id = row.get("id", "")
    return rx.box(
        rx.cond(
            NotionState.editing == block_id,
            rx.text_area(
                value=NotionState.draft, on_change=NotionState.set_draft,
                on_blur=NotionState.commit_draft,
                background_color="#F7F6F3", border=f"1px solid {BORDER}",
                border_radius="4px", color=TEXT, font_family=FONT_MONO,
                font_size="13px", padding="12px 16px", width="100%",
                min_height="80px", _focus={"outline": "none", "border_color": ACCENT}, auto_focus=True,
            ),
            rx.box(
                rx.text(
                    row.get("text", "code"), size="2", color=TEXT,
                    font_family=FONT_MONO, white_space="pre-wrap",
                    cursor="text", on_click=NotionState.start_edit(block_id),
                ),
                background_color="#F7F6F3", border=f"1px solid {BORDER}",
                border_radius="4px", padding="12px 16px", width="100%",
            ),
        ),
        width="100%", padding="2px 8px", on_click=NotionState.select(block_id),
    )


def _toggle_block(row: dict) -> rx.Component:
    block_id = row.get("id", "")
    return rx.box(
        rx.cond(
            NotionState.editing == block_id,
            rx.hstack(
                rx.icon(tag="chevron-right", size=14, color=TEXT_DIM),
                rx.input(
                    value=NotionState.draft, on_change=NotionState.set_draft,
                    on_blur=NotionState.commit_draft,
                    background_color="transparent", border="none",
                    color=TEXT, font_size="15px", font_weight="600",
                    padding="4px 0", flex="1", _focus={"outline": "none"}, auto_focus=True,
                ),
                spacing="1", padding="2px 8px", width="100%",
            ),
            rx.hstack(
                rx.icon(tag="chevron-right", size=14, color=TEXT_DIM),
                rx.text(
                    row.get("title", "Toggle"), size="2", color=TEXT, font_weight="600",
                    cursor="text", flex="1", on_click=NotionState.start_edit(block_id),
                ),
                spacing="1", padding="2px 8px", width="100%",
                background_color=rx.cond(NotionState.selected == block_id, BG_HOVER, "transparent"),
                border_radius="4px", _hover={"background_color": BG_HOVER},
            ),
        ),
        width="100%", on_click=NotionState.select(block_id),
    )


def _page_block(row: dict) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.text(row.get("icon", "📄"), size="2"),
            rx.text(row.get("title", "Untitled"), size="2", color=ACCENT, font_weight="500"),
            spacing="2", padding="6px 8px", border_radius="4px",
            background_color=rx.cond(NotionState.selected == row.get("id", ""), BG_HOVER, "transparent"),
            _hover={"background_color": BG_HOVER}, cursor="pointer",
        ),
        width="100%", on_click=NotionState.select(row.get("id", "")),
    )


def _divider_block() -> rx.Component:
    return rx.box(rx.divider(border_color=BORDER, margin="8px 0"), width="100%")


def _default_text_block(row: dict) -> rx.Component:
    block_id = row.get("id", "")
    return rx.box(
        rx.cond(
            NotionState.editing == block_id,
            rx.box(
                rx.input(
                    value=NotionState.draft, on_change=NotionState.set_draft,
                    on_blur=NotionState.commit_draft,
                    background_color="transparent", border="none",
                    color=TEXT, font_size="15px", padding="4px 0", width="100%",
                    _focus={"outline": "none"}, auto_focus=True,
                ),
                slash_palette(),
                position="relative", width="100%",
            ),
            rx.box(
                rx.cond(
                    row.get("text", "") == "",
                    rx.text("Type '/' for commands", size="2", color=TEXT_FAINT, font_style="italic",
                            cursor="text", padding="4px 8px", on_click=NotionState.start_edit(block_id)),
                    rx.text(row.get("text", ""), size="2", color=TEXT,
                            cursor="text", padding="4px 8px", on_click=NotionState.start_edit(block_id)),
                ),
                width="100%", border_radius="4px",
                background_color=rx.cond(NotionState.selected == block_id, BG_HOVER, "transparent"),
                _hover={"background_color": BG_HOVER},
                on_click=NotionState.select(block_id),
            ),
        ),
        width="100%",
    )


def _block_editor(row: dict) -> rx.Component:
    """Pick the right block renderer by kind. All rx.cond, no Python if on Vars."""
    kind = row.get("kind", "")
    return rx.cond(kind == "todo", _todo_block(row),
        rx.cond(kind == "heading", _heading_block(row),
        rx.cond(kind == "bullet_list", _list_block(row, "•"),
        rx.cond(kind == "numbered_list", _list_block(row, f"{row.get('number', 1)}."),
        rx.cond(kind == "quote", _quote_block(row),
        rx.cond(kind == "callout", _callout_block(row),
        rx.cond(kind == "code", _code_block(row),
        rx.cond(kind == "toggle", _toggle_block(row),
        rx.cond(kind == "page", _page_block(row),
        rx.cond(kind == "divider", _divider_block(),
        _default_text_block(row)))))))))))


# ---------------------------------------------------------------------------
# Main editor
# ---------------------------------------------------------------------------
def editor_canvas() -> rx.Component:
    return rx.vstack(
        rx.vstack(
            rx.text(NotionState.current_page_name, size="6", color=TEXT, font_weight="700", padding="24px 0 8px 0"),
            rx.cond(
                NotionState.block_count == 0,
                rx.text("Press Enter to add a block, or type '/' for commands", size="2", color=TEXT_FAINT),
                rx.text(f"{NotionState.block_count} events", size="1", color=TEXT_FAINT),
            ),
            align_items="start", width="100%", spacing="1", padding_x="24px",
        ),
        rx.scroll_area(
            rx.vstack(
                rx.foreach(NotionState.blocks, _block_editor),
                align_items="start", width="100%", spacing="0", padding_x="24px", padding_y="8px",
            ),
            height="100%",
        ),
        rx.box(
            rx.text("⏎ Enter to add block  ·  / for commands  ·  ⌫ to delete empty",
                    size="1", color=TEXT_FAINT, padding="16px 24px"),
            width="100%",
        ),
        flex="1", height="100%", align_items="start", spacing="0", overflow="hidden",
    )


def notion_editor() -> rx.Component:
    """The full Notion-style editor page: sidebar + canvas."""
    return rx.hstack(
        sidebar(),
        editor_canvas(),
        width="100%", height="100vh", spacing="0",
        background_color=BG, overflow="hidden", font_family=FONT,
    )
