"""Engine tests — red-first proof of the core thesis.

Covers: fold purity + the fold law, grammar gates (named refusals), merge
determinism, and the full edit->ledger->projection round trip.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from valoric_reflex.engine.events import Event, Kind, Payload, Writer
from valoric_reflex.engine.fold import _blank_doc, blank_seed, fold, fold_from
from valoric_reflex.engine.grammar import Refusal, validate_document, validate_event
from valoric_reflex.engine.log import Log, merge
from valoric_reflex.engine.model import (
    Document,
    Node,
    NodeKind,
    TextProps,
    TypeScale,
)


class TestFoldPurity(unittest.TestCase):
    """fold is pure: same log -> same document, always."""

    def test_blank_doc_has_genesis_nodes(self):
        doc = _blank_doc()
        self.assertIn("root", doc.nodes)
        self.assertIn("n_hero", doc.nodes)
        self.assertEqual(doc.nodes["root"].children, ["n_nav", "n_hero", "n_section"])

    def test_fold_is_deterministic(self):
        log = Log()
        log.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "A"})))
        log.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "B"})))
        self.assertEqual(fold(log.events).nodes["n_hero"].props.title, "B")
        self.assertEqual(fold(log.events).nodes["n_hero"].props.title, "B")  # repeatable

    def test_fold_law_incremental_equals_full(self):
        """fold_from(fold(prefix), suffix) == fold(prefix + suffix)."""
        a = Log()
        a.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "Hi"})))
        b = Log()
        b.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "Bye"})))

        prefix = fold(a.events)
        incremental = fold_from(prefix, b.events)
        full = fold(a.events + b.events)
        self.assertEqual(incremental.nodes["n_hero"].props.title, full.nodes["n_hero"].props.title)
        self.assertEqual(incremental.nodes["n_hero"].props.title, "Bye")


class TestBlankSeed(unittest.TestCase):
    """blank_seed is the blank canvas the golem scaffolds NEW projects into."""

    def test_blank_seed_is_bare_root(self):
        doc = blank_seed()
        self.assertEqual(doc.root, "root")
        self.assertEqual(list(doc.nodes), ["root"])
        self.assertEqual(doc.nodes["root"].children, [])
        self.assertEqual(doc.runtime, {})

    def test_fold_from_blank_seed_matches_fold_of_events(self):
        """Folding events onto blank_seed is the 'new project' genesis path and
        must equal fold_from(blank_seed, events) — the two paths agree."""
        events = [
            Event(kind=Kind.Add, payload=Payload(node="root", child="text", name="Greeting")),
        ]
        seeded = fold_from(blank_seed(), events)
        self.assertNotIn("n_hero", seeded.nodes)  # no demo landing page leakage
        # the add attached a text child under root
        self.assertEqual(len(seeded.nodes["root"].children), 1)
        child = seeded.nodes[seeded.nodes["root"].children[0]]
        self.assertEqual(child.kind, NodeKind.text)

    def test_blank_seed_add_refused_without_parent(self):
        """The gate still governs the blank canvas: an add under a missing parent
        is refused, exactly like any other doc — blank doesn't mean ungated."""
        bad = Event(kind=Kind.Add, payload=Payload(node="ghost", child="text"))
        self.assertIsNotNone(validate_event(blank_seed(), bad))


class TestGates(unittest.TestCase):
    """Grammar gates refuse invalid ops by name; accept valid ones."""

    def setUp(self):
        self.doc = _blank_doc()

    def test_accept_valid_set(self):
        e = Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "Hello"}))
        self.assertIsNone(validate_event(self.doc, e))

    def test_refuse_set_on_unknown_node(self):
        e = Event(kind=Kind.Set, payload=Payload(node="ghost", fields={"title": "x"}))
        r = validate_event(self.doc, e)
        self.assertIsNotNone(r)
        self.assertEqual(r.rule, "unknown_node")

    def test_refuse_set_on_unknown_field(self):
        e = Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"not_a_field": 1}))
        r = validate_event(self.doc, e)
        self.assertEqual(r.rule, "unknown_field")

    def test_refuse_empty_fields(self):
        e = Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={}))
        r = validate_event(self.doc, e)
        self.assertEqual(r.rule, "empty_fields")

    def test_accept_valid_add(self):
        e = Event(kind=Kind.Add, payload=Payload(node="n_section", child="text"))
        self.assertIsNone(validate_event(self.doc, e))

    def test_refuse_add_unknown_kind(self):
        e = Event(kind=Kind.Add, payload=Payload(node="n_section", child="teleporter"))
        r = validate_event(self.doc, e)
        self.assertEqual(r.rule, "unknown_kind")

    def test_refuse_add_missing_child(self):
        e = Event(kind=Kind.Add, payload=Payload(node="n_section", child=""))
        r = validate_event(self.doc, e)
        self.assertEqual(r.rule, "missing_child")

    def test_refuse_remove_root(self):
        e = Event(kind=Kind.Remove, payload=Payload(node="root"))
        r = validate_event(self.doc, e)
        self.assertEqual(r.rule, "root_locked")

    def test_accept_remove_leaf(self):
        e = Event(kind=Kind.Remove, payload=Payload(node="n_hero"))
        self.assertIsNone(validate_event(self.doc, e))

    def test_refuse_move_into_self(self):
        e = Event(kind=Kind.Move, payload=Payload(node="n_card", to_parent="n_card"))
        r = validate_event(self.doc, e)
        self.assertEqual(r.rule, "self_move")

    def test_refusal_is_frozen_and_readable(self):
        r = Refusal("rule", "detail")
        self.assertEqual(str(r), "REFUSED [rule]: detail")


class TestLedger(unittest.TestCase):
    """Append-only log with SHA chain + dense seq."""

    def test_seq_is_dense(self):
        log = Log()
        for _ in range(5):
            log.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "x"})))
        self.assertEqual([e.seq for e in log.events], [0, 1, 2, 3, 4])

    def test_sha_chain(self):
        log = Log()
        log.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "a"})))
        log.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "b"})))
        self.assertEqual(log.events[1].parent, log.events[0].sha)
        self.assertNotEqual(log.events[0].sha, "")

    def test_merge_is_deterministic_and_convergent(self):
        """Two users diverge; merge converges regardless of order."""
        a = Log()
        a.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "A"})))
        b = Log()
        b.append(Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "B"})))
        m1 = merge(a, b)
        m2 = merge(b, a)
        self.assertEqual([e.sha for e in m1.events], [e.sha for e in m2.events])
        self.assertEqual([e.seq for e in m1.events], [0, 1])

    def test_merge_dedups(self):
        a = Log()
        e = Event(kind=Kind.Set, payload=Payload(node="n_hero", fields={"title": "A"}))
        a.append(e)
        m = merge(a, Log([e.model_copy()]))
        self.assertEqual(len(m.events), 1)


class TestRoundTrip(unittest.TestCase):
    """The full loop: validate -> append -> fold -> document reflects the edit."""

    def test_edit_through_gate_and_ledger(self):
        doc = _blank_doc()
        log = Log()
        e = Event(
            writer=Writer.Human,
            kind=Kind.Set,
            payload=Payload(node="n_hero", fields={"title": "Live edit"}),
        )
        refusal = validate_event(doc, e)
        self.assertIsNone(refusal)
        log.append(e)
        new_doc = fold_from(doc, log.events)
        self.assertEqual(new_doc.nodes["n_hero"].props.title, "Live edit")
        # original doc untouched (immutability)
        self.assertNotEqual(doc.nodes["n_hero"].props.title, "Live edit")

    def test_add_child_then_fold(self):
        doc = _blank_doc()
        log = Log()
        e = Event(kind=Kind.Add, payload=Payload(node="n_section", child="text", name="New"))
        self.assertIsNone(validate_event(doc, e))
        log.append(e)
        new_doc = fold_from(doc, log.events)
        # a new node exists and is attached to the section
        section = new_doc.nodes["n_section"]
        self.assertTrue(any(new_doc.nodes[c].kind == NodeKind.text for c in section.children))

    def test_remove_detaches_node(self):
        doc = _blank_doc()
        log = Log()
        e = Event(kind=Kind.Remove, payload=Payload(node="n_card"))
        self.assertIsNone(validate_event(doc, e))
        log.append(e)
        new_doc = fold_from(doc, log.events)
        self.assertNotIn("n_card", new_doc.nodes)
        self.assertNotIn("n_card", new_doc.nodes["n_section"].children)

    def test_refused_event_not_appended(self):
        """A refused event must never change the document."""
        doc = _blank_doc()
        log = Log()
        bad = Event(kind=Kind.Set, payload=Payload(node="ghost", fields={"title": "x"}))
        r = validate_event(doc, bad)
        self.assertIsNotNone(r)
        # simulate the only-correct behavior: do not append refusals
        if r is None:
            log.append(bad)
        new_doc = fold_from(doc, log.events)
        self.assertEqual(new_doc.nodes["n_hero"].props.title, doc.nodes["n_hero"].props.title)


class TestDocumentIntegrity(unittest.TestCase):
    def test_validate_document_passes_for_genesis(self):
        self.assertEqual(validate_document(_blank_doc()), [])

    def test_validate_document_catches_dangling_child(self):
        doc = _blank_doc()
        doc.nodes["n_section"].children.append("ghost")
        refusals = validate_document(doc)
        self.assertTrue(any(r.rule == "dangling_child" for r in refusals))


if __name__ == "__main__":
    unittest.main()


class TestGolemSeam(unittest.TestCase):
    """The golem proposes typed IR; the grammar gate disposes. (Task #1)"""

    def test_rule_provider_emits_typed_events(self):
        from valoric_reflex.engine.golem import RuleProvider

        doc = _blank_doc()
        ev, notes = RuleProvider().propose(doc, "add a card")
        self.assertEqual(len(ev), 1)
        self.assertEqual(ev[0].kind, Kind.Add)
        self.assertEqual(ev[0].payload.child, "card")
        self.assertEqual(ev[0].writer, Writer.Golem)

    def test_gate_accepts_valid_proposal(self):
        from valoric_reflex.engine.golem import RuleProvider, gate_proposal

        doc = _blank_doc()
        ev, _ = RuleProvider().propose(doc, "add a card")
        accepted, refusal = gate_proposal(doc, ev)
        self.assertIsNone(refusal)
        self.assertEqual(len(accepted), 1)

    def test_gate_refuses_unknown_node_by_name(self):
        from valoric_reflex.engine.golem import gate_proposal

        doc = _blank_doc()
        bad = [Event(writer=Writer.Golem, kind=Kind.Set, payload=Payload(node="nope", fields={"title": "x"}))]
        accepted, refusal = gate_proposal(doc, bad)
        self.assertEqual(len(accepted), 0)
        self.assertIsNotNone(refusal)
        self.assertEqual(refusal.rule, "unknown_node")

    def test_gate_all_or_nothing(self):
        """A refused event is not partially applied — accepted is empty, not partial."""
        from valoric_reflex.engine.golem import gate_proposal

        doc = _blank_doc()
        good = Event(writer=Writer.Golem, kind=Kind.Add, payload=Payload(node=doc.root, child="text"))
        bad = Event(writer=Writer.Golem, kind=Kind.Set, payload=Payload(node="ghost", fields={"title": "x"}))
        accepted, refusal = gate_proposal(doc, [good, bad])
        self.assertEqual(len(accepted), 0)
        self.assertIsNotNone(refusal)

    def test_provider_registry_offline_fallback(self):
        import os
        import valoric_reflex.engine.golem as g

        saved = os.environ.pop("ANTHROPIC_API_KEY", None)
        try:
            g._provider = None
            self.assertEqual(g.get_provider().name, "rules")
        finally:
            g._provider = None
            if saved:
                os.environ["ANTHROPIC_API_KEY"] = saved


class TestNotionBlockTypes(unittest.TestCase):
    """The Notion-style block types are engine extensions — they fold,
    validate, and project exactly like the original kinds."""

    def setUp(self):
        self.doc = blank_seed()

    def test_heading_folds_with_level(self):
        events = [
            Event(kind=Kind.Add, payload=Payload(node="root", child="heading", name="H1")),
            Event(kind=Kind.Set, payload=Payload(node="heading", fields={"text": "Hello", "level": 1})),
        ]
        doc = fold_from(self.doc, events)
        self.assertIn("heading", doc.nodes)
        self.assertEqual(doc.nodes["heading"].props.text, "Hello")
        self.assertEqual(doc.nodes["heading"].props.level, 1)

    def test_todo_folds_with_checked(self):
        events = [
            Event(kind=Kind.Add, payload=Payload(node="root", child="todo", name="Task")),
            Event(kind=Kind.Set, payload=Payload(node="todo", fields={"text": "Done", "checked": True})),
        ]
        doc = fold_from(self.doc, events)
        self.assertTrue(doc.nodes["todo"].props.checked)

    def test_toggle_gate_requires_title_field(self):
        """Toggle rejects unknown fields but accepts title."""
        events = [
            Event(kind=Kind.Add, payload=Payload(node="root", child="toggle", name="T")),
        ]
        doc = fold_from(self.doc, events)
        # valid: title is a real field
        good = Event(kind=Kind.Set, payload=Payload(node="toggle", fields={"title": "Section"}))
        self.assertIsNone(validate_event(doc, good))
        # invalid: body is not a toggle field
        bad = Event(kind=Kind.Set, payload=Payload(node="toggle", fields={"body": "x"}))
        r = validate_event(doc, bad)
        self.assertIsNotNone(r)
        self.assertEqual(r.rule, "unknown_field")

    def test_code_folds_with_language(self):
        events = [
            Event(kind=Kind.Add, payload=Payload(node="root", child="code", name="Code")),
            Event(kind=Kind.Set, payload=Payload(node="code", fields={"text": "print(1)", "language": "python"})),
        ]
        doc = fold_from(self.doc, events)
        self.assertEqual(doc.nodes["code"].props.language, "python")

    def test_quote_callout_bullet_numbered_round_trip(self):
        """All new text-bearing kinds accept Set through the gate and fold."""
        kinds_fields = [
            ("quote", {"text": "Be the change"}),
            ("callout", {"text": "Note this", "emoji": "⚠️"}),
            ("bullet_list", {"text": "First item"}),
            ("numbered_list", {"text": "Step one", "number": 1}),
        ]
        nodes = {}
        events = []
        for kind, fields in kinds_fields:
            nid = kind  # kind name = node id (fold uses child name as id)
            events.append(Event(kind=Kind.Add, payload=Payload(node="root", child=kind)))
            events.append(Event(kind=Kind.Set, payload=Payload(node=nid, fields=fields)))
            nodes[nid] = fields
        doc = fold_from(self.doc, events)
        for nid, fields in nodes.items():
            for k, v in fields.items():
                self.assertEqual(getattr(doc.nodes[nid].props, k), v)

    def test_gate_refuses_unknown_new_kind(self):
        """The closed set still refuses a made-up kind even after extensions."""
        bad = Event(kind=Kind.Add, payload=Payload(node="root", child="teleporter"))
        r = validate_event(self.doc, bad)
        self.assertIsNotNone(r)
        self.assertEqual(r.rule, "unknown_kind")

    def test_page_block_folds(self):
        events = [
            Event(kind=Kind.Add, payload=Payload(node="root", child="page", name="Subpage")),
            Event(kind=Kind.Set, payload=Payload(node="page", fields={"title": "My Page", "icon": "📝"})),
        ]
        doc = fold_from(self.doc, events)
        self.assertEqual(doc.nodes["page"].props.title, "My Page")
        self.assertEqual(doc.nodes["page"].props.icon, "📝")

    def test_mixed_kind_document_integrity(self):
        """A document with many block kinds passes validate_document."""
        events = [
            Event(kind=Kind.Add, payload=Payload(node="root", child="heading")),
            Event(kind=Kind.Add, payload=Payload(node="root", child="todo")),
            Event(kind=Kind.Add, payload=Payload(node="root", child="code")),
            Event(kind=Kind.Add, payload=Payload(node="root", child="page")),
        ]
        doc = fold_from(self.doc, events)
        self.assertEqual(validate_document(doc), [])


class TestNotionState(unittest.TestCase):
    """The Notion editor state wires the engine to a block-editing UX."""

    def test_add_block_appends_to_log(self):
        from valoric_reflex.notion.state import NotionState

        state = NotionState()
        state.add_block(kind="heading", level=2)
        self.assertEqual(len(state._log), 2)  # Add + Set(level)
        doc = state.doc
        # the heading node exists
        headings = [n for n in doc.nodes.values() if n.kind.value == "heading"]
        self.assertEqual(len(headings), 1)
        self.assertEqual(headings[0].props.level, 2)

    def test_toggle_todo_via_commit(self):
        from valoric_reflex.notion.state import NotionState

        state = NotionState()
        state.add_block(kind="todo")
        # find the todo node
        todo_node = next(n for n in state.doc.nodes.values() if n.kind.value == "todo")
        self.assertFalse(todo_node.props.checked)
        # toggle it
        state._commit_field(todo_node.id, "checked", "true")
        self.assertTrue(state.doc.nodes[todo_node.id].props.checked)

    def test_blocks_produces_flat_rows(self):
        from valoric_reflex.notion.state import NotionState

        state = NotionState()
        state.add_block(kind="heading", level=1)
        state.add_block(kind="todo")
        state.add_block(kind="text")
        rows = state.blocks
        self.assertEqual(len(rows), 3)
        kinds = [r.get("kind") for r in rows]
        self.assertEqual(kinds, ["heading", "todo", "text"])

    def test_remove_block_clears_selection(self):
        from valoric_reflex.notion.state import NotionState

        state = NotionState()
        state.add_block(kind="text")
        node = next(n for n in state.doc.nodes.values() if n.kind.value == "text")
        state.selected = node.id
        state.remove_block(node.id)
        self.assertNotIn(node.id, state.doc.nodes)
        self.assertEqual(state.selected, "")
