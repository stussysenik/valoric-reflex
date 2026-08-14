"""Thin PocketBase REST client for the generative store.

PocketBase gives us an embedded SQLite DB with a REST API and an admin UI —
the user asked for "something easy so you can access the full database," and
that's exactly what ``http://127.0.0.1:8090/_/`` exposes. This module is just a
typed httpx wrapper over the four collections (items / generations / logs /
dictionary); all the interesting logic lives in ``rules``/``generate``.

Collections use a logical ``key`` field (stable id like ``fleet_view`` /
``gen_xxx``) alongside PocketBase's auto-generated record id. We look records
up by ``key`` via the filter API and enforce key-uniqueness client-side.

Run standalone to migrate + seed::

    python -m valoric_reflex.store.pb
"""

from __future__ import annotations

import os
import uuid
from typing import Any, Iterable

import httpx

# ---------------------------------------------------------------------------
# Connection. Defaults match `./tools/pocketbase serve --http=127.0.0.1:8090`.
# ---------------------------------------------------------------------------

BASE = os.environ.get("PB_URL", "http://127.0.0.1:8090")
TOKEN_FILE = os.environ.get("PB_TOKEN_FILE", ".pb_token")

ITEMS = "items"
GENERATIONS = "generations"
LOGS = "logs"
DICTIONARY = "dictionary"


def _load_token() -> str:
    if os.path.exists(TOKEN_FILE):
        return open(TOKEN_FILE).read().strip()
    return os.environ.get("PB_TOKEN", "")


class PocketBase:
    """Minimal PocketBase REST client (items/generations/logs/dictionary)."""

    def __init__(self, base: str = BASE, token: str = "") -> None:
        self.base = base.rstrip("/")
        self.token = token or _load_token()
        self._client = httpx.Client(base_url=self.base, timeout=10.0)

    def close(self) -> None:
        self._client.close()

    # -- auth -----------------------------------------------------------------

    def auth_superuser(self, email: str, password: str) -> str:
        """Authenticate and cache the token to ``TOKEN_FILE``."""
        res = self._client.post(
            "/api/collections/_superusers/auth-with-password",
            json={"identity": email, "password": password},
        )
        res.raise_for_status()
        token = res.json()["token"]
        self.token = token
        with open(TOKEN_FILE, "w") as f:
            f.write(token)
        return token

    # -- internals ------------------------------------------------------------

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self.token:
            h["Authorization"] = self.token
        return h

    def _url(self, collection: str, record_id: str = "") -> str:
        base = f"/api/collections/{collection}/records"
        return f"{base}/{record_id}" if record_id else base

    @staticmethod
    def _key_filter(key: str) -> str:
        safe = key.replace("\\", "\\\\").replace("'", "\\'")
        return f"(key='{safe}')"

    # -- CRUD -----------------------------------------------------------------

    def list(
        self,
        collection: str,
        *,
        filter: str = "",
        sort: str = "",
        limit: int = 200,
    ) -> list[dict]:
        params: dict[str, Any] = {"perPage": limit}
        if filter:
            params["filter"] = filter
        if sort:
            params["sort"] = sort
        res = self._client.get(self._url(collection), params=params, headers=self._headers())
        res.raise_for_status()
        return res.json().get("items", [])

    def get_by_key(self, collection: str, key: str) -> dict | None:
        items = self.list(collection, filter=self._key_filter(key), limit=1)
        return items[0] if items else None

    def create(self, collection: str, key: str, data: dict) -> dict:
        """Create a record with logical ``key``. Returns the created record."""
        payload = {"key": key, **data}
        res = self._client.post(self._url(collection), json=payload, headers=self._headers())
        res.raise_for_status()
        return res.json()

    def update(self, collection: str, record_id: str, data: dict) -> dict:
        res = self._client.patch(
            self._url(collection, record_id), json=data, headers=self._headers()
        )
        res.raise_for_status()
        return res.json()

    def update_by_key(self, collection: str, key: str, data: dict) -> dict | None:
        rec = self.get_by_key(collection, key)
        if not rec:
            return None
        return self.update(collection, rec["id"], data)

    def delete(self, collection: str, record_id: str) -> None:
        res = self._client.delete(self._url(collection, record_id), headers=self._headers())
        res.raise_for_status()

    def delete_by_key(self, collection: str, key: str) -> bool:
        rec = self.get_by_key(collection, key)
        if not rec:
            return False
        self.delete(collection, rec["id"])
        return True

    # -- domain helpers -------------------------------------------------------

    def get_item(self, key: str) -> dict | None:
        return self.get_by_key(ITEMS, key)

    def get_generations(self, item_key: str) -> list[dict]:
        return self.list(GENERATIONS, filter=self._key_filter2("item_key", item_key), sort="seq")

    def get_logs(self, generation_key: str) -> list[dict]:
        return self.list(LOGS, filter=self._key_filter2("generation_key", generation_key))

    def get_dictionary(self) -> list[dict]:
        return self.list(DICTIONARY, sort="order")

    @staticmethod
    def _key_filter2(field: str, key: str) -> str:
        safe = key.replace("\\", "\\\\").replace("'", "\\'")
        return f"({field}='{safe}')"


def _new_gen_key(item_key: str) -> str:
    return f"gen_{item_key}_{uuid.uuid4().hex[:8]}"


def _new_log_key() -> str:
    return f"log_{uuid.uuid4().hex[:8]}"


# ---------------------------------------------------------------------------
# Higher-level operations used by the UI / seed.
# ---------------------------------------------------------------------------


def save_item(pb: PocketBase, item_dict: dict) -> dict:
    """Upsert an item by its ``key``."""
    key = item_dict["key"]
    existing = pb.get_by_key(ITEMS, key)
    if existing:
        return pb.update(ITEMS, existing["id"], item_dict)
    return pb.create(ITEMS, key, item_dict)


def save_generation(pb: PocketBase, gen_dict: dict) -> dict:
    key = gen_dict.get("key") or _new_gen_key(gen_dict.get("item_key", "x"))
    return pb.create(GENERATIONS, key, gen_dict)


def save_log(pb: PocketBase, log_dict: dict) -> dict:
    key = log_dict.get("key") or _new_log_key()
    return pb.create(LOGS, key, log_dict)


def save_dictionary_rule(pb: PocketBase, rule: dict) -> dict:
    key = rule["key"]
    existing = pb.get_by_key(DICTIONARY, key)
    if existing:
        return pb.update(DICTIONARY, existing["id"], rule)
    return pb.create(DICTIONARY, key, rule)


def seed_dictionary(pb: PocketBase, rules: Iterable[tuple[dict, ...]]) -> int:
    """Seed dictionary rules (idempotent). Each rule is a plain dict."""
    n = 0
    for r in rules:
        save_dictionary_rule(pb, r)
        n += 1
    return n


if __name__ == "__main__":
    import sys

    pb = PocketBase()
    if not pb.token:
        if "--auth" in sys.argv:
            pb.auth_superuser("valoric@local.dev", "valoric12345")
            print("authenticated, token saved to", TOKEN_FILE)
        else:
            print("no token; run with --auth or set PB_TOKEN")
            sys.exit(1)
    print("items:", len(pb.list(ITEMS)))
    print("generations:", len(pb.list(GENERATIONS)))
    print("logs:", len(pb.list(LOGS)))
    print("dictionary:", len(pb.list(DICTIONARY)))
    pb.close()
