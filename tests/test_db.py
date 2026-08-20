"""Tests for the SQLite persistence kernel."""

import os
import tempfile

import pytest

# Use a temp database for tests
_TMP_DB = tempfile.mktemp(suffix=".db")
os.environ["VALORIC_TEST_DB"] = _TMP_DB

# Patch the db module to use the test DB
import valoric_reflex.db as _db

_db._DB_PATH = _TMP_DB


@pytest.fixture(autouse=True)
def _clean_db():
    """Remove the test DB before each test."""
    if os.path.exists(_TMP_DB):
        os.remove(_TMP_DB)
    yield
    if os.path.exists(_TMP_DB):
        os.remove(_TMP_DB)


def test_init_db_idempotent():
    """init_db creates the schema and is safe to call twice."""
    _db.init_db()
    _db.init_db()
    projects = _db.list_projects()
    assert projects == []


def test_create_and_list_projects():
    """Creating a project persists it and list_projects returns it."""
    _db.init_db()
    pid = _db.create_project("Test Project")
    assert pid != ""
    projects = _db.list_projects()
    assert len(projects) == 1
    assert projects[0]["name"] == "Test Project"
    assert projects[0]["id"] == pid


def test_list_projects_newest_first():
    """list_projects returns projects newest-first."""
    _db.init_db()
    _db.create_project("First")
    _db.create_project("Second")
    _db.create_project("Third")
    projects = _db.list_projects()
    assert len(projects) == 3
    assert projects[0]["name"] == "Third"
    assert projects[-1]["name"] == "First"


def test_rename_project():
    """Renaming a project updates the name and updated_at."""
    _db.init_db()
    pid = _db.create_project("Original")
    _db.rename_project(pid, "Renamed")
    proj = _db.get_project(pid)
    assert proj is not None
    assert proj["name"] == "Renamed"


def test_delete_project():
    """Deleting a project removes it from the list."""
    _db.init_db()
    pid = _db.create_project("To Delete")
    _db.delete_project(pid)
    assert _db.get_project(pid) is None
    assert _db.list_projects() == []


def test_delete_cascades_events():
    """Deleting a project also deletes its events."""
    _db.init_db()
    pid = _db.create_project("With Events")
    _db.append_event(pid, {"kind": "add", "writer": "human"})
    _db.append_event(pid, {"kind": "set", "writer": "human"})
    assert _db.event_count(pid) == 2
    _db.delete_project(pid)
    assert _db.event_count(pid) == 0


def test_append_and_load_events():
    """Events are persisted in seq order and can be loaded back."""
    _db.init_db()
    pid = _db.create_project("Event Test")
    seq0 = _db.append_event(pid, {"kind": "add", "writer": "human", "payload": {"child": "hero"}})
    seq1 = _db.append_event(pid, {"kind": "set", "writer": "human", "payload": {"node": "hero"}})
    assert seq0 == 0
    assert seq1 == 1
    events = _db.load_events(pid)
    assert len(events) == 2
    assert events[0]["kind"] == "add"
    assert events[1]["kind"] == "set"


def test_ensure_default_project():
    """ensure_default_project creates one if none exist, returns existing otherwise."""
    _db.init_db()
    pid1, name1 = _db.ensure_default_project()
    assert name1 == "My First Project"
    pid2, name2 = _db.ensure_default_project()
    assert pid1 == pid2  # same project returned
    assert name1 == name2


def test_event_count():
    """event_count returns the number of events for a project."""
    _db.init_db()
    pid = _db.create_project("Count Test")
    assert _db.event_count(pid) == 0
    _db.append_event(pid, {"kind": "add"})
    _db.append_event(pid, {"kind": "set"})
    assert _db.event_count(pid) == 2


def test_clear_events():
    """clear_events removes all events but keeps the project."""
    _db.init_db()
    pid = _db.create_project("Clear Test")
    _db.append_event(pid, {"kind": "add"})
    _db.append_event(pid, {"kind": "set"})
    assert _db.event_count(pid) == 2
    _db.clear_events(pid)
    assert _db.event_count(pid) == 0
    assert _db.get_project(pid) is not None
