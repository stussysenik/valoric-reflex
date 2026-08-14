"""Generative store UI — the screenshot-faithful surface.

A neutral, universal generative store. An *item library* (left) of specs tagged
by target + css + kind; a *code* panel + *chat* (center) that drives generation;
a *generation/diff* panel + the expandable *dictionary* (right); and *History* +
*Logs* (bottom). Every value rendered here is a precomputed plain value from
``StoreState`` — render only ``.get()`` + ``rx.cond``/``rx.foreach``, never
Python branching on reactive Vars.
"""

from __future__ import annotations

import reflex as rx

from valoric_reflex.store_state import StoreState, _TARGET_COLOR

# Reuse the workbench design tokens + panel styles for a consistent chrome.
from valoric_reflex.ui import (  # noqa: E402
    ACCENT,
    ACCENT_LIGHT,
    ALIVE,
    BG,
    BORDER,
    BUTTON_ACCENT,
    BUTTON_SMALL,
    DANGER,
    GOLEM,
    PANEL,
    R_FULL,
    R_L,
    R_M,
    SURFACE,
    SURFACE_2,
    TEXT,
    TEXT_DIM,
    TEXT_FAINT,
)


# ----------------------------------------------------------------------
# Small shared atoms
# ----------------------------------------------------------------------
def _badge(text: str, color: str, light: str = SURFACE_2) -> rx.Component:
    """A small pill badge — target/kind/css tokens."""
    return rx.text(
        text,
        size="1",
        color=color,
        font_weight="600",
        letter_spacing="0.04em",
        background_color=light,
        border_radius=R_FULL,
        padding="2px 8px",
        text_transform="uppercase",
        font_family="monospace",
    )


def _target_badge(target: str) -> rx.Component:
    color = _TARGET_COLOR.get(target, ACCENT)
    return _badge(target, color, light=ACCENT_LIGHT)


def _kind_badge(kind: str) -> rx.Component:
    color = rx.cond(kind == "store", ALIVE, ACCENT)
    return _badge(kind, color)


def _section_header(title: str, subtitle: str = "") -> rx.Component:
    return rx.hstack(
        rx.text(title, size="1", color=TEXT, font_weight="700", letter_spacing="0.05em"),
        rx.text(subtitle, size="1", color=TEXT_FAINT) if subtitle else rx.spacer(),
        rx.spacer() if subtitle else rx.box(),
        spacing="2",
        width="100%",
        padding="8px 12px 4px 12px",
        align_items="center",
    )


def _scroll_body(children: rx.Component, *, height: str = "100%") -> rx.Component:
    return rx.scroll_area(
        children,
        width="100%",
        height=height,
        scroll_direction="vertical",
        padding="0",
    )


# ----------------------------------------------------------------------
# Left — Item Library
# ----------------------------------------------------------------------
def library_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="library", size=14, color=ACCENT),
            rx.text("Item Library", size="2", color=TEXT, font_weight="700"),
            rx.spacer(),
            rx.text(StoreState.library_count, size="1", color=TEXT_FAINT, font_family="monospace"),
            spacing="2",
        ),
        rx.input(
            placeholder="Search items…",
            value=StoreState.library_query,
            on_change=StoreState.set_library_query,
            background_color=SURFACE,
            border=f"1px solid {BORDER}",
            color=TEXT,
            font_size="12px",
            padding="6px 10px",
            border_radius=R_M,
            _focus={"border_color": ACCENT, "outline": "none"},
        ),
        _scroll_body(
            rx.cond(
                StoreState.library_count > 0,
                rx.foreach(StoreState.library_rows, _library_row),
                rx.text("No items — seed PocketBase.", size="1", color=TEXT_FAINT),
            ),
        ),
        style=PANEL,
        height="100%",
        spacing="1",
        padding="10px",
        align_items="start",
    )


def _library_row(row: dict) -> rx.Component:
    # Section header vs item — `row` is a Var at render time, so the branch
    # must be `rx.cond`, never a Python `if` (Vars can't coerce to bool).
    return rx.cond(
        row["kind"] == "header",
        rx.text(
            row["header"],
            size="1",
            color=TEXT_DIM,
            font_weight="700",
            letter_spacing="0.05em",
            padding="6px 12px 2px 12px",
            width="100%",
        ),
        _library_item_row(row),
    )


def _library_item_row(item: dict) -> rx.Component:
    key = item.get("key", "")
    target = item.get("target", "")
    kind = item.get("kind", "")
    name = item.get("name", key)
    selected = StoreState.selected_key == key
    return rx.vstack(
        rx.hstack(
            rx.text(name, size="2", color=TEXT, font_weight="600"),
            rx.spacer(),
            _kind_badge(kind),
            spacing="2",
            width="100%",
            align_items="center",
        ),
        rx.text(f"For {target} target", size="1", color=TEXT_FAINT),
        rx.hstack(
            _target_badge(target),
            rx.text(item.get("css", ""), size="1", color=TEXT_FAINT, font_family="monospace"),
            spacing="1",
            width="100%",
        ),
        spacing="1",
        padding="8px 12px",
        width="100%",
        cursor="pointer",
        border_left=rx.cond(selected, f"3px solid {ACCENT}", "3px solid transparent"),
        background_color=rx.cond(selected, ACCENT_LIGHT, SURFACE),
        _hover={"background_color": rx.cond(selected, ACCENT_LIGHT, SURFACE_2)},
        on_click=StoreState.select_item(key),
        align_items="start",
    )


# ----------------------------------------------------------------------
# Center — Code + Chat
# ----------------------------------------------------------------------
def _code_header() -> rx.Component:
    item = StoreState.selected_item
    return rx.hstack(
        rx.cond(
            item,
            rx.hstack(
                rx.text(item.get("name", ""), size="3", color=TEXT, font_weight="700"),
                _target_badge(item.get("target", "")),
                _badge(item.get("css", ""), TEXT_DIM),
                spacing="2",
                align_items="center",
            ),
            rx.text("Select an item", size="2", color=TEXT_FAINT),
        ),
        rx.spacer(),
        rx.cond(
            StoreState.selected_generation,
            rx.text("saved snapshot", size="1", color=GOLEM, font_weight="600"),
            rx.text("live composition", size="1", color=ACCENT, font_weight="600"),
        ),
        spacing="2",
        width="100%",
        padding="8px 12px",
        align_items="center",
        border_bottom=f"1px solid {BORDER}",
    )


def code_panel() -> rx.Component:
    return rx.vstack(
        _code_header(),
        rx.scroll_area(
            rx.text(
                StoreState.code,
                size="2",
                color=TEXT,
                font_family="monospace",
                white_space="pre",
                width="100%",
            ),
            width="100%",
            height="100%",
            padding="12px",
            background_color=SURFACE,
            scroll_direction="both",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
        min_height="0",
    )


def _chat_bubble(msg: dict) -> rx.Component:
    role = msg.get("role", "user")
    text = msg.get("text", "")
    is_user = role == "user"
    is_golem = role == "golem"
    return rx.hstack(
        rx.cond(
            is_user,
            rx.spacer(),
            rx.box(
                rx.cond(
                    is_golem,
                    rx.icon(tag="sparkles", size=11, color=GOLEM),
                    rx.box(),
                ),
                width="22px",
                height="22px",
                border_radius=R_FULL,
                background_color=rx.cond(is_golem, "#FFF8E6", SURFACE_2),
                display="flex",
                align_items="center",
                justify_content="center",
                flex_shrink=0,
            ),
        ),
        rx.box(
            rx.cond(
                is_user,
                rx.text(text, size="2", color=TEXT),
                rx.cond(
                    is_golem,
                    rx.markdown(text, size="2"),
                    rx.text(text, size="2", color=TEXT_DIM),
                ),
            ),
            background_color=rx.cond(is_user, ACCENT_LIGHT, SURFACE_2),
            border_radius=R_L,
            border_top_right_radius=rx.cond(is_user, "2px", R_L),
            border_top_left_radius=rx.cond(is_user, R_L, "2px"),
            padding="8px 12px",
            max_width="82%",
        ),
        rx.cond(
            is_golem,
            rx.spacer(),
            rx.box(),
        ),
        spacing="2",
        width="100%",
        justify_content=rx.cond(is_user, "end", "start"),
        align_items="end",
    )


def chat_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="message_circle", size=13, color=ACCENT),
            rx.text("Chat", size="2", color=TEXT, font_weight="700"),
            rx.spacer(),
            spacing="2",
            width="100%",
            padding="8px 12px 4px 12px",
            align_items="center",
        ),
        rx.scroll_area(
            rx.cond(
                StoreState.chat,
                rx.foreach(StoreState.chat, _chat_bubble),
                rx.text(
                    "Describe a change — the dictionary composes it into real source.",
                    size="1",
                    color=TEXT_FAINT,
                ),
            ),
            width="100%",
            height="100%",
            padding="8px 12px",
            scroll_direction="vertical",
        ),
        rx.hstack(
            rx.input(
                placeholder="Add a dark theme toggle…",
                value=StoreState.chat_input,
                on_change=StoreState.set_chat_input,
                background_color=SURFACE,
                border=f"1px solid {BORDER}",
                color=TEXT,
                font_size="12px",
                padding="6px 10px",
                border_radius=R_M,
                flex="1",
                _focus={"border_color": ACCENT, "outline": "none"},
            ),
            rx.cond(
                StoreState.has_pending,
                rx.button(
                    rx.icon(tag="check", size=13),
                    "Accept",
                    style=BUTTON_ACCENT,
                    on_click=StoreState.accept_generation,
                ),
                rx.button(
                    rx.icon(tag="send", size=13),
                    "Propose",
                    style=BUTTON_ACCENT,
                    on_click=StoreState.propose,
                ),
            ),
            spacing="2",
            padding="8px 12px",
            width="100%",
            border_top=f"1px solid {BORDER}",
            align_items="center",
        ),
        rx.cond(
            StoreState.has_pending,
            rx.hstack(
                rx.button(rx.icon(tag="x", size=13), "Reject", style=BUTTON_SMALL, on_click=StoreState.reject_generation),
                spacing="2",
                padding="0 12px 8px 12px",
                width="100%",
            ),
        ),
        style=PANEL,
        height="100%",
        spacing="0",
        min_height="0",
    )


# ----------------------------------------------------------------------
# Right — Generation / Diff + Dictionary
# ----------------------------------------------------------------------
def _stat(value: str, label: str, color: str) -> rx.Component:
    return rx.vstack(
        rx.text(value, size="3", color=color, font_weight="700", font_family="monospace"),
        rx.text(label, size="1", color=TEXT_FAINT),
        spacing="0",
        align_items="center",
        padding="6px 10px",
        background_color=SURFACE_2,
        border_radius=R_M,
        flex="1",
    )


def generation_panel() -> rx.Component:
    d = StoreState.diff_counts
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="git_compare", size=14, color=ACCENT),
            rx.text("Generation", size="2", color=TEXT, font_weight="700"),
            spacing="2",
            width="100%",
            padding="8px 12px 4px 12px",
            align_items="center",
        ),
        rx.text(StoreState.diff_summary, size="2", color=TEXT, font_weight="600", padding="2px 12px 8px 12px"),
        rx.hstack(
            _stat(f"+{d.get('additions', 0)}", "added", ALIVE),
            _stat(f"-{d.get('deletions', 0)}", "removed", DANGER),
            _stat(f"{d.get('cur_lines', 0)}", "lines", ACCENT),
            spacing="2",
            width="100%",
            padding="0 12px 8px 12px",
        ),
        rx.text("Rules fired", size="1", color=TEXT_DIM, font_weight="700", letter_spacing="0.05em", padding="4px 12px"),
        rx.divider(border_color=BORDER),
        _scroll_body(
            rx.foreach(StoreState.gen_rules_fired, _rule_fired_row),
            height="100%",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
        min_height="0",
    )


def _rule_fired_row(rule: dict) -> rx.Component:
    return rx.hstack(
        rx.icon(tag="check", size=12, color=ALIVE),
        rx.text(rule.get("name", ""), size="1", color=TEXT, font_weight="500"),
        rx.text(rule.get("id", ""), size="1", color=TEXT_FAINT, font_family="monospace"),
        spacing="2",
        width="100%",
        padding="5px 12px",
        align_items="center",
    )


def dictionary_panel() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon(tag="book_open", size=14, color=ACCENT),
            rx.text("Dictionary", size="2", color=TEXT, font_weight="700"),
            rx.spacer(),
            rx.text("the thing you expand", size="1", color=TEXT_FAINT),
            spacing="2",
            width="100%",
            padding="8px 12px 4px 12px",
            align_items="center",
        ),
        rx.text(
            "Rules are selected by (kind, target, css) and composed in order.",
            size="1",
            color=TEXT_DIM,
            padding="0 12px 8px 12px",
        ),
        rx.divider(border_color=BORDER),
        _scroll_body(
            rx.foreach(StoreState.dictionary_rows, _dictionary_row),
            height="100%",
        ),
        style=PANEL,
        height="100%",
        spacing="0",
        min_height="0",
    )


def _dictionary_row(rule: dict) -> rx.Component:
    applied = rule.get("applied", False)
    color = rx.cond(applied, ALIVE, TEXT_FAINT)
    icon = rx.cond(applied, "check", "minus")
    return rx.hstack(
        rx.icon(tag=icon, size=12, color=color),
        rx.vstack(
            rx.text(rule.get("name", ""), size="1", color=rx.cond(applied, TEXT, TEXT_DIM), font_weight="600"),
            rx.text(rule.get("description", ""), size="1", color=TEXT_FAINT),
            spacing="0",
            flex="1",
        ),
        rx.text(f"{rule.get('order', 0)}", size="1", color=TEXT_FAINT, font_family="monospace"),
        spacing="2",
        width="100%",
        padding="6px 12px",
        align_items="center",
        background_color=rx.cond(applied, "#F0FAF4", SURFACE),
    )


# ----------------------------------------------------------------------
# Bottom — History + Logs
# ----------------------------------------------------------------------
def _history_row(row: dict) -> rx.Component:
    key = row.get("key", "")
    selected = StoreState.selected_gen_key == key
    return rx.hstack(
        rx.text(f"#{row.get('seq', 0)}", size="1", color=ACCENT, font_weight="700", font_family="monospace"),
        _target_badge(row.get("target", "")),
        rx.text(row.get("summary", ""), size="1", color=TEXT, font_family="monospace"),
        rx.spacer(),
        rx.text(row.get("created_at", ""), size="1", color=TEXT_FAINT, font_family="monospace"),
        spacing="2",
        width="100%",
        padding="6px 12px",
        cursor="pointer",
        border_left=rx.cond(selected, f"3px solid {ACCENT}", "3px solid transparent"),
        background_color=rx.cond(selected, ACCENT_LIGHT, SURFACE),
        _hover={"background_color": rx.cond(selected, ACCENT_LIGHT, SURFACE_2)},
        on_click=StoreState.select_history(key),
        align_items="center",
    )


def _log_row(log: dict) -> rx.Component:
    level = log.get("level", "info")
    color = rx.cond(level == "info", ALIVE, rx.cond(level == "warn", GOLEM, DANGER))
    return rx.hstack(
        rx.text(level, size="1", color=color, font_weight="700", font_family="monospace", width="48px"),
        rx.text(log.get("message", ""), size="1", color=TEXT, flex="1"),
        rx.cond(
            log.get("created_at"),
            rx.text(log.get("created_at", ""), size="1", color=TEXT_FAINT, font_family="monospace"),
            rx.box(),
        ),
        spacing="2",
        width="100%",
        padding="5px 12px",
        align_items="center",
    )


def history_panel() -> rx.Component:
    return rx.vstack(
        rx.cond(
            StoreState.history_rows,
            rx.foreach(StoreState.history_rows, _history_row),
            rx.text("No generations yet — Propose one above.", size="1", color=TEXT_FAINT),
        ),
        spacing="0",
        width="100%",
        align_items="start",
    )


def logs_panel() -> rx.Component:
    return rx.vstack(
        rx.cond(
            StoreState.log_rows,
            rx.foreach(StoreState.log_rows, _log_row),
            rx.text("No logs for this generation.", size="1", color=TEXT_FAINT),
        ),
        spacing="0",
        width="100%",
        align_items="start",
    )


def bottom_strip() -> rx.Component:
    tab_history = StoreState.bottom_tab == "history"
    return rx.vstack(
        rx.hstack(
            rx.button(
                rx.icon(tag="history", size=12),
                "History",
                style=BUTTON_SMALL,
                background_color=rx.cond(tab_history, TEXT, SURFACE),
                color=rx.cond(tab_history, SURFACE, TEXT_DIM),
                on_click=StoreState.set_bottom_tab("history"),
            ),
            rx.button(
                rx.icon(tag="scroll_text", size=12),
                "Logs",
                style=BUTTON_SMALL,
                background_color=rx.cond(tab_history, SURFACE, TEXT),
                color=rx.cond(tab_history, TEXT_DIM, SURFACE),
                on_click=StoreState.set_bottom_tab("logs"),
            ),
            spacing="1",
            padding="4px 12px",
            width="100%",
            border_bottom=f"1px solid {BORDER}",
            background_color=SURFACE,
        ),
        rx.scroll_area(
            rx.cond(tab_history, history_panel(), logs_panel()),
            width="100%",
            height="160px",
            scroll_direction="vertical",
            padding="4px 0",
        ),
        spacing="0",
        width="100%",
        background_color=SURFACE,
        border_top=f"1px solid {BORDER}",
    )


# ----------------------------------------------------------------------
# The store page
# ----------------------------------------------------------------------
def store_page() -> rx.Component:
    return rx.vstack(
        # Top chrome — title + connection hint.
        rx.hstack(
            rx.icon(tag="blocks", size=16, color=ACCENT),
            rx.text("Generative Store", size="3", color=TEXT, font_weight="700"),
            rx.text("neutral · dictionary-driven · target-aware", size="1", color=TEXT_FAINT),
            rx.spacer(),
            rx.cond(
                StoreState.toast,
                rx.text(StoreState.toast, size="1", color=DANGER),
                rx.hstack(
                    rx.icon(tag="database", size=12, color=ALIVE),
                    rx.text("PocketBase", size="1", color=TEXT_DIM),
                    spacing="1",
                ),
            ),
            spacing="2",
            width="100%",
            padding="10px 16px",
            background_color=SURFACE,
            border_bottom=f"1px solid {BORDER}",
            align_items="center",
        ),
        # Main 3-column + bottom strip.
        rx.hstack(
            rx.box(library_panel(), width="260px", height="100%"),
            rx.vstack(
                rx.box(code_panel(), flex="3", min_height="0"),
                rx.box(chat_panel(), flex="2", min_height="0"),
                spacing="2",
                padding="8px",
                flex="1",
                height="100%",
                min_width="0",
            ),
            rx.vstack(
                rx.box(generation_panel(), flex="3", min_height="0"),
                rx.box(dictionary_panel(), flex="2", min_height="0"),
                spacing="2",
                padding="8px 8px 8px 0",
                width="320px",
                height="100%",
            ),
            spacing="0",
            flex="1",
            width="100%",
            height="100%",
            align_items="stretch",
            background_color=BG,
        ),
        rx.box(bottom_strip(), width="100%"),
        spacing="0",
        width="100%",
        height="100vh",
        overflow="hidden",
        background_color=BG,
    )
