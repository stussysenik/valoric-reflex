"""Tests for the real-time collaboration backbone (RoomStore).

Run against fakeredis (no real Redis server needed) — fakeredis implements the
async redis client well enough to exercise the ledger, pub/sub, and presence
paths. Pub/sub with fakeredis requires a shared connection pool, so these tests
use a single RoomStore instance and the in-memory fake server.
"""

from __future__ import annotations

import asyncio

import fakeredis
import pytest

from valoric_reflex.engine import room as room_mod
from valoric_reflex.engine.events import Event, Kind, Payload, Writer


def _event(node: str = "root", child: str = "text") -> dict:
    """A small valid Add event dict (serialized form)."""
    return Event(
        writer=Writer.Human,
        kind=Kind.Add,
        payload=Payload(node=node, child=child, name="Text"),
    ).model_dump(mode="json")


@pytest.fixture
def fake_store() -> room_mod.RoomStore:
    """A RoomStore backed by ONE shared fakeredis FakeRedis client.

    fakeredis's async FakeRedis isolates state per connection, so a faithful
    model of "one Redis server, many clients that all see the same data" is a
    single shared client. We patch the instance's ``_redis()`` to always return
    that shared client, and point ``subscribe()`` at it too. (In production all
    real Redis clients DO share one server's state — this matches that.)"""
    shared = fakeredis.aioredis.FakeRedis(
        decode_responses=True
    )  # constructs synchronously; str (not bytes) so hgetall/zrange match prod
    rs = room_mod.RoomStore(url="redis://localhost:6379/0")
    rs._pool = None  # never build a real pool

    async def _redis():
        return shared

    rs._redis = _redis  # type: ignore[method-assign]
    return rs


@pytest.mark.asyncio
async def test_create_room_and_exists(fake_store):
    await fake_store.create_room("r1", title="Demo", created_by="u1")
    assert await fake_store.room_exists("r1")
    assert not await fake_store.room_exists("missing")
    meta = await fake_store.meta("r1")
    assert meta["title"] == "Demo"
    assert meta["created_by"] == "u1"


@pytest.mark.asyncio
async def test_append_assigns_sequences(fake_store):
    await fake_store.create_room("r1")
    s0 = await fake_store.append("r1", "u1", _event(child="text"))
    s1 = await fake_store.append("r1", "u1", _event(child="button"))
    s2 = await fake_store.append("r1", "u2", _event(child="card"))
    assert (s0, s1, s2) == (0, 1, 2)
    assert await fake_store.length("r1") == 3


@pytest.mark.asyncio
async def test_events_returns_full_ledger_in_order(fake_store):
    await fake_store.create_room("r1")
    for child in ("text", "button", "card"):
        await fake_store.append("r1", "u1", _event(child=child))
    evs = await fake_store.events("r1")
    assert [e["seq"] for e in evs] == [0, 1, 2]
    assert [e["payload"]["child"] for e in evs] == ["text", "button", "card"]
    # the sender tag is attached for echo-suppression
    assert all(e["by"] == "u1" for e in evs)


@pytest.mark.asyncio
async def test_events_since_catch_up(fake_store):
    await fake_store.create_room("r1")
    for child in ("a", "b", "c", "d"):
        await fake_store.append("r1", "u1", _event(child=child))
    tail = await fake_store.events_since("r1", 1)
    assert [e["payload"]["child"] for e in tail] == ["c", "d"]
    assert [e["seq"] for e in tail] == [2, 3]


@pytest.mark.asyncio
async def test_pubsub_delivers_events(fake_store):
    """The core real-time guarantee: an append on one 'connection' is received
    by a subscriber on another, in order, with the sender tag."""
    await fake_store.create_room("r1")

    received: list[dict] = []

    async def subscriber():
        async for msg in fake_store.subscribe("r1"):
            received.append(msg)
            if len(received) >= 3:
                break

    task = asyncio.create_task(subscriber())
    # give the subscribe command a moment to register
    await asyncio.sleep(0.05)

    for child in ("text", "button", "card"):
        await fake_store.append("r1", "u1", _event(child=child))

    await asyncio.wait_for(task, timeout=2.0)
    assert [m["payload"]["child"] for m in received] == ["text", "button", "card"]
    assert [m["by"] for m in received] == ["u1", "u1", "u1"]


@pytest.mark.asyncio
async def test_presence_join_and_list(fake_store):
    await fake_store.create_room("r1")
    await fake_store.presence_join("r1", "u1", {"name": "Ada", "color": "#2563EB"})
    await fake_store.presence_join("r1", "u2", {"name": "Linus", "color": "#16A34A"})
    live = await fake_store.presence_list("r1")
    ids = {p["id"] for p in live}
    assert ids == {"u1", "u2"}
    by_id = {p["id"]: p for p in live}
    assert by_id["u1"]["name"] == "Ada"
    assert by_id["u2"]["color"] == "#16A34A"


@pytest.mark.asyncio
async def test_presence_leave(fake_store):
    await fake_store.create_room("r1")
    await fake_store.presence_join("r1", "u1", {"name": "Ada"})
    await fake_store.presence_join("r1", "u2", {"name": "Linus"})
    await fake_store.presence_leave("r1", "u1")
    live = await fake_store.presence_list("r1")
    assert {p["id"] for p in live} == {"u2"}


@pytest.mark.asyncio
async def test_presence_expires_and_prunes(fake_store):
    """After PRESENCE_TTL with no heartbeat, a user is dropped and pruned."""
    # Temporarily shorten the TTL for a fast test.
    original = room_mod.PRESENCE_TTL
    room_mod.PRESENCE_TTL = 0.2
    try:
        await fake_store.create_room("r1")
        await fake_store.presence_join("r1", "u1", {"name": "Ada"})
        assert len(await fake_store.presence_list("r1")) == 1
        await asyncio.sleep(0.35)
        live = await fake_store.presence_list("r1")
        assert live == []
    finally:
        room_mod.PRESENCE_TTL = original


@pytest.mark.asyncio
async def test_rebuild_log_chain(fake_store):
    """rebuild_log must renumber seq/parent/sha so the local Log matches the
    shared ledger exactly (the fold then yields the same document)."""
    await fake_store.create_room("r1")
    for child in ("text", "button"):
        await fake_store.append("r1", "u1", _event(child=child))
    evs = await fake_store.events("r1")
    log = room_mod.rebuild_log(evs)
    assert len(log) == 2
    assert [e.seq for e in log.events] == [0, 1]
    # genesis event's parent is ""; second event's parent is the first's sha
    assert log.events[0].parent == ""
    assert log.events[1].parent == log.events[0].sha
    assert all(e.sha for e in log.events)
