"""Real-time collaboration backbone: a Redis-shared event ledger + pub/sub.

A *room* is one shared document. Many users join one room; every accepted edit
is appended to the room's append-only event ledger (a Redis list, position =
seq) and broadcast on a Redis pub/sub channel. Each connected client runs a
``@rx.event(background=True)`` listener that applies remote events to its local
ledger, so every client folds the *same* ordered event stream and all views
converge to one document — the existing Event ledger is the ideal collaboration
primitive (total order on seq, deterministic fold).

Presence is a Redis ZSET scored by expiry timestamp (member = user_id) plus a
parallel HASH of payloads {name, color, cursor_node}. Heartbeats refresh the
score; listing filters out the expired and prunes them.

The store is a module-level Redis connection pool — NOT Reflex state, so it
crosses the serializable boundary safely (same pattern as store_state.py's
per-call clients, but pooled for the long-lived pub/sub listener).
"""

from __future__ import annotations

import asyncio
import json
import os
import time
from typing import AsyncIterator

import redis.asyncio as redis

from .events import Event

# Connection
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

# Presence TTL (seconds). A user is "away" if they miss two heartbeats.
PRESENCE_TTL = 15.0
PRESENCE_HEARTBEAT = 6.0

# Key schema
_LEDGER = lambda rid: f"room:{rid}:events"  # LIST[str]  (the shared log)
_CHANNEL = lambda rid: f"room:{rid}:events"  # pub/sub channel (same name is fine)
_PRESENCE = lambda rid: f"room:{rid}:presence"  # ZSET {user_id: expiry}
_PRESENCE_DATA = lambda rid: f"room:{rid}:pdata"  # HASH {user_id: json}
_ROOM_META = lambda rid: f"room:{rid}:meta"  # HASH {title, created_by, seed}


class RoomStore:
    """Redis-backed shared room: ledger + pub/sub + presence.

    One instance per process (a module-level singleton is exposed below). The
    connection pool is created lazily on first use so importing this module is
    cheap and safe under test."""

    def __init__(self, url: str = REDIS_URL) -> None:
        self.url = url
        self._pool: redis.ConnectionPool | None = None

    async def _redis(self) -> redis.Redis:
        if self._pool is None:
            self._pool = redis.ConnectionPool.from_url(
                self.url, decode_responses=True
            )
        return redis.Redis(connection_pool=self._pool)

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.disconnect()
            self._pool = None

    # ------------------------------------------------------------------
    # Room lifecycle
    # ------------------------------------------------------------------
    async def create_room(
        self, room_id: str, title: str = "Untitled", created_by: str = "", seed: str = "blank"
    ) -> None:
        """Create a room with an empty ledger + metadata. Idempotent-ish: only
        initializes metadata if the room doesn't already exist."""
        r = await self._redis()
        if await r.exists(_ROOM_META(room_id)):
            return
        await r.hset(
            _ROOM_META(room_id),
            mapping={"title": title, "created_by": created_by, "seed": seed},
        )

    async def room_exists(self, room_id: str) -> bool:
        r = await self._redis()
        return bool(await r.exists(_ROOM_META(room_id)))

    async def meta(self, room_id: str) -> dict:
        r = await self._redis()
        return await r.hgetall(_ROOM_META(room_id))

    # ------------------------------------------------------------------
    # Ledger (the shared log)
    # ------------------------------------------------------------------
    async def append(self, room_id: str, by: str, event_dict: dict) -> int:
        """Append an event to the shared ledger and broadcast it.

        Assigns ``seq`` = current list length (the canonical index), stamps the
        sender ``by`` for echo-suppression, RPUSHes the JSON, and PUBLISHes the
        wrapped payload. Returns the assigned seq."""
        r = await self._redis()
        seq = await r.llen(_LEDGER(room_id))
        event_dict = dict(event_dict)  # never mutate the caller's dict
        event_dict["seq"] = seq
        event_dict["by"] = by
        payload = json.dumps(event_dict, default=str)
        pipe = r.pipeline(transaction=False)
        pipe.rpush(_LEDGER(room_id), payload)
        pipe.publish(_CHANNEL(room_id), payload)
        await pipe.execute()
        return seq

    async def events(self, room_id: str) -> list[dict]:
        """The full ledger, in order (seq 0..n)."""
        r = await self._redis()
        raw = await r.lrange(_LEDGER(room_id), 0, -1)
        return [json.loads(x) for x in raw]

    async def events_since(self, room_id: str, seq: int) -> list[dict]:
        """Events strictly after ``seq`` (for reconnection / catch-up)."""
        r = await self._redis()
        raw = await r.lrange(_LEDGER(room_id), seq + 1, -1)
        return [json.loads(x) for x in raw]

    async def length(self, room_id: str) -> int:
        r = await self._redis()
        return int(await r.llen(_LEDGER(room_id)))

    # ------------------------------------------------------------------
    # Pub/sub listener (for the background task)
    # ------------------------------------------------------------------
    async def subscribe(self, room_id: str) -> AsyncIterator[dict]:
        """Yield ``{"by","event",...}`` payloads from the room's channel.

        Uses a dedicated connection (pub/sub blocks a connection) that is
        closed when the generator is exited. Each yielded item is the broadcast
        payload with ``by`` and the full event dict.

        The connection is drawn from the same pool as everything else when one
        exists; otherwise it falls back to a standalone client (tests patch
        ``_redis`` to return a shared fakeredis client, so this path reuses it)."""
        if self._pool is not None:
            r: redis.Redis = redis.Redis(connection_pool=self._pool)
            owns = True
        else:
            r = await self._redis()
            owns = False  # shared client — do NOT close it on exit
        pubsub = r.pubsub()
        await pubsub.subscribe(_CHANNEL(room_id))
        try:
            async for msg in pubsub.listen():
                if msg is None:
                    continue
                kind = msg.get("type")
                if kind == "message":
                    data = msg.get("data")
                    if isinstance(data, str):
                        try:
                            yield json.loads(data)
                        except json.JSONDecodeError:
                            continue
                # "subscribe"/"unsubscribe" confirmations are ignored
        finally:
            await pubsub.unsubscribe(_CHANNEL(room_id))
            try:
                await pubsub.aclose()
            except (AttributeError, RuntimeError):
                try:
                    await pubsub.close()
                except (AttributeError, RuntimeError):
                    pass
            if owns:
                await r.aclose()

    # ------------------------------------------------------------------
    # Presence
    # ------------------------------------------------------------------
    async def presence_join(self, room_id: str, user_id: str, payload: dict) -> None:
        """Register/refresh a user's presence with a live cursor payload."""
        r = await self._redis()
        expiry = time.time() + PRESENCE_TTL
        pipe = r.pipeline(transaction=False)
        pipe.zadd(_PRESENCE(room_id), {user_id: expiry})
        pipe.hset(_PRESENCE_DATA(room_id), user_id, json.dumps(payload, default=str))
        await pipe.execute()

    async def presence_heartbeat(self, room_id: str, user_id: str, payload: dict | None = None) -> None:
        """Refresh liveness (and optionally the payload / cursor)."""
        r = await self._redis()
        expiry = time.time() + PRESENCE_TTL
        pipe = r.pipeline(transaction=False)
        pipe.zadd(_PRESENCE(room_id), {user_id: expiry})
        if payload is not None:
            pipe.hset(_PRESENCE_DATA(room_id), user_id, json.dumps(payload, default=str))
        await pipe.execute()

    async def presence_leave(self, room_id: str, user_id: str) -> None:
        r = await self._redis()
        pipe = r.pipeline(transaction=False)
        pipe.zrem(_PRESENCE(room_id), user_id)
        pipe.hdel(_PRESENCE_DATA(room_id), user_id)
        await pipe.execute()

    async def presence_list(self, room_id: str) -> list[dict]:
        """All currently-live users, pruned of the expired. Each entry:
        {"id","name","color","cursor_node","ts"}."""
        r = await self._redis()
        now = time.time()
        # live members = score (expiry) >= now
        live = await r.zrangebyscore(_PRESENCE(room_id), min=now, max="+inf")
        if not live:
            # prune stale so the ZSET doesn't grow unbounded
            await r.zremrangebyscore(_PRESENCE(room_id), "-inf", now)
            return []
        data = await r.hmget(_PRESENCE_DATA(room_id), live)
        out: list[dict] = []
        stale: list[str] = []
        for uid, raw in zip(live, data):
            if not raw:
                stale.append(uid)
                continue
            try:
                p = json.loads(raw)
            except json.JSONDecodeError:
                stale.append(uid)
                continue
            out.append({"id": uid, **p})
        if stale:
            await r.zrem(_PRESENCE(room_id), *stale)
        return out


# Module-level singleton (one pool per process).
store = RoomStore()


def rebuild_log(events: list[dict]) -> "Log":
    """Rebuild a pristine engine ``Log`` from a list of event dicts (as returned
    by ``events()`` / ``events_since()``). Re-numbers seq/parent/sha so the
    local Log's chain matches the shared ledger exactly."""
    from .log import Log

    log = Log()
    for d in events:
        # the broadcast payload carries seq/by; Event itself ignores unknown
        # fields via extra='ignore' is NOT set, so strip non-Event keys.
        ev = Event(
            writer=d.get("writer", "human"),
            kind=d.get("kind", "set"),
            payload=d.get("payload", {}),
        )
        log.append(ev)
    return log
