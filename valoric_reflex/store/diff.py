"""Line-level diff between two code snapshots.

Pure, dependency-free (difflib is in the stdlib). Used by the generator to
compute ``diff_vs_prev`` at generation time so the UI never diffs — it only
reads the precomputed ``additions`` / ``deletions`` / ``unchanged`` counts plus
the token-level opcodes for a later inline view.
"""

from __future__ import annotations

import difflib
from typing import Any

Op = tuple[str, int, int, int, int]
# (tag, i1, i2, j1, j2)  — tag in {"replace", "delete", "insert", "equal"}


def diff(prev: str, cur: str) -> dict[str, Any]:
    """Diff two snapshots. Returns a plain dict (PocketBase/JSON-friendly).

    Counts are over *lines*. ``ops`` is the raw opcode list for an inline
    renderer; each opcode is a 5-tuple of (tag, prev_a, prev_b, cur_a, cur_b)
    with line indices, not slices, so it serializes cleanly.
    """
    a = prev.splitlines(keepends=True) if prev else []
    b = cur.splitlines(keepends=True) if cur else []
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    ops: list[Op] = []
    insertions = 0
    deletions = 0
    unchanged = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        ops.append((tag, i1, i2, j1, j2))
        if tag == "insert":
            insertions += j2 - j1
        elif tag == "delete":
            deletions += i2 - i1
        elif tag == "equal":
            unchanged += i2 - i1
        else:  # replace counts as both
            deletions += i2 - i1
            insertions += j2 - j1
    return {
        "additions": insertions,
        "deletions": deletions,
        "unchanged": unchanged,
        "prev_lines": len(a),
        "cur_lines": len(b),
        "ops": ops,
    }


def summary(d: dict[str, Any]) -> str:
    """One-line diff summary for the generation strip."""
    return f"+{d['additions']} / -{d['deletions']} · {d['cur_lines']} lines"
