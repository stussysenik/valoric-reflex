"""Valoric — the workbench entry point.

One document, every surface. The canvas, inspector, code projection, live preview,
history ledger, and golem chat are all projections of one typed document. Every
accepted edit is a typed event in an append-only ledger; every invalid operation
is refused by name before it can touch the document.
"""

from pathlib import Path

import reflex as rx
from starlette.responses import HTMLResponse

from valoric_reflex.engine.emit import to_html
from valoric_reflex.generate_page import generate_page
from valoric_reflex.landing import landing_page
from valoric_reflex.pricing import pricing_page
from valoric_reflex.showcase import showcase_page
from valoric_reflex.state import EditorState
from valoric_reflex.store_state import StoreState
from valoric_reflex.store_ui import store_page
from valoric_reflex.ui import workbench

from valoric_reflex.notion.ui import notion_editor
from valoric_reflex.projects_page import projects_page

try:
    from valoric_reflex.generative.export import layout_to_html
    _HAS_EXPORT = True
except ImportError:
    _HAS_EXPORT = False

try:
    from valoric_reflex.auth_pages import login_page, signup_page
    from valoric_reflex.auth import init_auth_db
    _HAS_AUTH = True
except ImportError:
    _HAS_AUTH = False

if _HAS_AUTH:
    init_auth_db()


app = rx.App()
app.add_page(landing_page, route="/")
app.add_page(showcase_page, route="/showcase")
app.add_page(generate_page, route="/generate")
app.add_page(pricing_page, route="/pricing")
app.add_page(projects_page, route="/projects")
app.add_page(workbench, route="/studio", on_load=EditorState._bootstrap)
app.add_page(store_page, route="/store", on_load=StoreState._bootstrap)
app.add_page(notion_editor, route="/notion")

if _HAS_AUTH:
    app.add_page(login_page, route="/login")
    app.add_page(signup_page, route="/signup")

# Module-level cache for the latest HTML export. The /publish endpoint serves
# this cache — no export toolchain needed, the workbench produces standalone
# HTML directly. Updated by EditorState._broadcast on every accepted event.
_LATEST_HTML: str = ""


def _update_html_cache(html: str) -> None:
    """Called by EditorState after every accepted event to refresh the cache."""
    global _LATEST_HTML
    _LATEST_HTML = html


async def publish(request):
    """Serve the latest document HTML as a standalone page.

    No export toolchain needed — the document's HTML projection is served
    directly as a self-contained file the user can save and open in a browser.
    This is the moment the workbench proves it produces something real."""
    return HTMLResponse(
        content=_LATEST_HTML or "<html><body><h1>Empty document</h1></body></html>",
        media_type="text/html",
        headers={"Content-Disposition": "attachment; filename=\"index.html\""},
    )


# Module-level cache for the latest generative layout HTML.
_LATEST_GEN_HTML: str = ""


def _update_gen_html_cache(layout) -> None:
    """Convert the current AppLayout to standalone HTML and cache it."""
    global _LATEST_GEN_HTML
    if _HAS_EXPORT:
        _LATEST_GEN_HTML = layout_to_html(layout)
    else:
        _LATEST_GEN_HTML = "<html><body><h1>Export not available</h1></body></html>"


async def export_html(request):
    """Serve the latest generative layout as a standalone HTML file."""
    html_content = _LATEST_GEN_HTML or "<html><body><h1>No layout generated yet</h1></body></html>"
    return HTMLResponse(
        content=html_content,
        media_type="text/html",
        headers={"Content-Disposition": "attachment; filename=\"generated-app.html\""},
    )


# Reflex exposes the underlying Starlette app as app._api (no public `api`
# decorator in this version), so register the download route directly.
app._api.add_route("/publish", publish, methods=["GET"])
if _HAS_EXPORT:
    app._api.add_route("/export-html", export_html, methods=["GET"])
