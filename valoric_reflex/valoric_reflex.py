"""Valoric — the workbench entry point.

One document, every surface. The canvas, inspector, code projection, live preview,
history ledger, and golem chat are all projections of one typed document. Every
accepted edit is a typed event in an append-only ledger; every invalid operation
is refused by name before it can touch the document.
"""

import subprocess
from pathlib import Path

import reflex as rx
from starlette.responses import FileResponse

from valoric_reflex.store_state import StoreState
from valoric_reflex.store_ui import store_page
from valoric_reflex.ui import workbench


app = rx.App()
app.add_page(workbench, route="/")
app.add_page(store_page, route="/store", on_load=StoreState._bootstrap)

# Where the built, self-contained frontend zip lives. `reflex export` writes it
# here; the Publish button in the toolbar downloads it straight from disk.
_EXPORT_ZIP = Path("/tmp/frontend.zip")


async def publish(request):
    """Build the self-contained frontend artifact (if needed) and return it as a
    downloadable zip. The whole workbench, frozen — no server required to run it."""
    if not _EXPORT_ZIP.exists():
        subprocess.run(
            ["reflex", "export", "--frontend-only", "--zip-dest-dir", "/tmp"],
            check=True,
            cwd=str(Path(__file__).resolve().parent.parent),
        )
    return FileResponse(
        path=str(_EXPORT_ZIP),
        media_type="application/zip",
        filename="valoric.zip",
    )


# Reflex exposes the underlying Starlette app as app._api (no public `api`
# decorator in this version), so register the download route directly.
app._api.add_route("/publish", publish, methods=["GET"])

