"""My Projects page - view saved generated layouts."""

from __future__ import annotations

import sys
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from valoric_reflex.db import list_generated_projects, get_generated_project
from valoric_reflex.generative.gen_state import GenerativeState

BG = "#F5F5F5"
SURFACE = "#FFFFFF"
SURFACE_2 = "#EBEBEB"
BORDER = "#E0E0E0"
TEXT = "#141414"
TEXT_DIM = "#575757"
TEXT_FAINT = "#8C8C8C"
ACCENT = "#0D82F5"


def _header() -> rx.Component:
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
        rx.link(rx.text("Showcase", size="2", color=TEXT_DIM), href="/showcase"),
        rx.link(rx.text("Generate", size="2", color=ACCENT, font_weight="600"), href="/generate"),
        rx.link(rx.text("Pricing", size="2", color=TEXT_DIM), href="/pricing"),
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


def _project_card(project: dict) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.text(project["title"], size="3", font_weight="600", color=TEXT),
                rx.spacer(),
                rx.text(project["created_at"][:10], size="1", color=TEXT_FAINT),
                width="100%",
                align_items="center",
            ),
            rx.cond(
                project.get("prompt"),
                rx.text(project["prompt"][:80] + ("..." if len(project.get("prompt", "")) > 80 else ""),
                       size="1", color=TEXT_DIM),
            ),
            rx.hstack(
                rx.button(
                    "Load",
                    size="1",
                    bg=ACCENT,
                    color=SURFACE,
                    border_radius="4px",
                    padding="2px 10px",
                    on_click=lambda: GenerativeState.load_project(project["id"]),
                ),
                rx.button(
                    "Delete",
                    size="1",
                    bg=SURFACE,
                    color="#E5484D",
                    border=f"1px solid #E5484D",
                    border_radius="4px",
                    padding="2px 10px",
                    on_click=lambda: GenerativeState.delete_project(project["id"]),
                ),
                spacing="2",
                width="100%",
            ),
            spacing="2",
            align_items="start",
            width="100%",
        ),
        padding="16px",
        bg=SURFACE,
        border=f"1px solid {BORDER}",
        border_radius="8px",
        width="100%",
    )


def projects_page() -> rx.Component:
    projects = list_generated_projects()
    return rx.vstack(
        _header(),
        rx.vstack(
            rx.heading("My Projects", size="7", color=TEXT, align_self="start"),
            rx.cond(
                len(projects) > 0,
                rx.box(
                    *[_project_card(p) for p in projects],
                    display="grid",
                    grid_template_columns="repeat(3, 1fr)",
                    gap="16px",
                    width="100%",
                ),
                rx.box(
                    rx.vstack(
                        rx.icon(tag="folder_open", size=32, color=TEXT_FAINT),
                        rx.text("No projects yet", size="3", color=TEXT_FAINT),
                        rx.text("Generate your first app to see it here", size="2", color=TEXT_FAINT),
                        rx.link(
                            rx.button(
                                "Generate App",
                                size="2",
                                bg=ACCENT,
                                color=SURFACE,
                                border_radius="6px",
                                padding="6px 16px",
                            ),
                            href="/generate",
                        ),
                        spacing="2",
                        align_items="center",
                    ),
                    padding="60px 24px",
                    width="100%",
                    border=f"2px dashed {BORDER}",
                    border_radius="8px",
                    text_align="center",
                ),
            ),
            spacing="4",
            padding="32px 24px",
            width="100%",
            max_width="960px",
            margin="0 auto",
            align_items="start",
        ),
        spacing="0",
        width="100%",
        min_height="100vh",
        bg=BG,
    )
