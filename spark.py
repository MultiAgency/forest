"""Read and teach shared constructions through Bonfires Memory Kernel.

Only an unambiguous use gives the outer expression success or failure.
Corrections travel through dependent expressions and reset their standing.
"""
import asyncio, json, tempfile, threading
from contextlib import ExitStack
from copy import copy
from dataclasses import replace
from pathlib import Path

from kernel_runtime import start_engine
from memory_kernel.runtime.api import Runtime, default_registry
from memory_kernel.runtime.catalogue import parse_catalogue
from memory_kernel.runtime.constructions import CxnSpec, Standing
from memory_kernel.runtime.executor import Turn
from memory_kernel.runtime.lexicon import Lexicon, QuestionMap
from memory_kernel.runtime.store import ConstructionStore, load_store
from memory_kernel.runtime.teach import FORM, TEACHER, TeachRequest, confirm, expand, resolver, teach
from memory_kernel.serve.runtime import EmptyReader

FOREST = "spark"
CATALOGUE = {"schema_version": "kernel-catalogue/v1", "tools": [
    {"name": "tint", "description": "Change the lichen spirit's color.",
     "input_schema": {"type": "object", "properties": {"thing": {"type": "string", "description": "a color"},
                                                       "place": {"type": "string", "description": "which clearing"}},
                      "required": ["thing", "place"]},
     "x-args": {"thing": {"role": "theme"}, "place": {"role": "location"}}, "x-side-effect": True,
     "x-consent": "speaker_turn", "x-forms": ["wear {thing} at {place}"]},
    {"name": "build", "description": "Build a thing in a clearing.",
     "input_schema": {"type": "object", "properties": {"thing": {"type": "string", "description": "what to build"},
                                                       "place": {"type": "string", "description": "which clearing"}},
                      "required": ["thing", "place"]},
     "x-args": {"thing": {"role": "theme"}, "place": {"role": "location"}}, "x-side-effect": True,
     "x-consent": "speaker_turn", "x-forms": ["build {thing} at {place}", "build {thing} in {place}", "put {thing} at {place}"]},
    {"name": "feed", "description": "Add a log to the fire in a clearing.",
     "input_schema": {"type": "object", "properties": {"thing": {"type": "string", "description": "a log"},
                                                       "place": {"type": "string", "description": "which clearing"}},
                      "required": ["thing", "place"]},
     "x-args": {"thing": {"role": "theme"}, "place": {"role": "location"}}, "x-side-effect": True,
     "x-consent": "speaker_turn", "x-forms": ["add {thing} at {place}"]},
    {"name": "clear", "description": "Clear a thing away from a clearing.",
     "input_schema": {"type": "object", "properties": {"thing": {"type": "string", "description": "what to clear"},
                                                       "place": {"type": "string", "description": "which clearing"}},
                      "required": ["thing", "place"]},
     "x-args": {"thing": {"role": "theme"}, "place": {"role": "location"}}, "x-side-effect": True,
     "x-consent": "speaker_turn", "x-forms": ["clear {thing} from {place}", "clear {thing} at {place}", "remove {thing} from {place}", "remove {thing} at {place}"]},
    {"name": "douse", "description": "Put out the fire in a clearing, keeping the pit and the wood.",
     "input_schema": {"type": "object", "properties": {"thing": {"type": "string", "description": "a fire"},
                                                       "place": {"type": "string", "description": "which clearing"}},
                      "required": ["thing", "place"]},
     "x-args": {"thing": {"role": "theme"}, "place": {"role": "location"}}, "x-side-effect": True,
     "x-consent": "speaker_turn", "x-forms": ["douse {thing} at {place}"]},
    {"name": "gather", "description": "Gather wild growth in a clearing into firewood.",
     "input_schema": {"type": "object", "properties": {"thing": {"type": "string", "description": "wild growth"},
                                                       "place": {"type": "string", "description": "which clearing"}},
                      "required": ["thing", "place"]},
     "x-args": {"thing": {"role": "theme"}, "place": {"role": "location"}}, "x-side-effect": True,
     "x-consent": "speaker_turn", "x-forms": ["gather {thing} at {place}", "gather {thing} from {place}"]}]}


LOCK = threading.RLock()  # the lock: one use of the engine at a time


class LocalGrammar:
    """ConstructionStore holds the live rows. World.batch persists them with the turn.

    Returning empty counter updates lets the kernel compute standing in memory.
    Writing through to another store here would bypass the forest's save journal.
    """
    def __init__(self, rows):
        self.rows = rows

    def phrases(self):
        return (CxnSpec.from_json(row) for row in self.rows)

    def update(self, *, puts=(), removes=(), confirmed=()):
        pass

    def add_uses(self, deltas):
        return {}

    def add_choices(self, deltas):
        return {}


class Spark:
    def __init__(self, grammar: Path, persist):
        self.persist = persist
        with ExitStack() as resources:
            output = resources.enter_context(tempfile.TemporaryDirectory())
            self.engine = start_engine(Path(output))
            resources.callback(self.engine.stop)
            self.runner = asyncio.Runner()
            resources.callback(self.runner.close)
            self.load_grammar(grammar)
            self.resources = resources.pop_all()

    def close(self):
        with LOCK:
            self.resources.close()

    def load_grammar(self, grammar: Path):
        """Replace the complete grammar on an idle engine, including phrase standing."""
        self.grammar = grammar
        # Each save owns one shared grammar. Its forest ID is metadata, not
        # part of the player's words or the links between learned phrases.
        rows = json.loads(grammar.read_text()) if grammar.exists() else []
        migrated = False
        for row in rows:
            if row["kind"] == "taught" and row["provenance"].get("chat_id") != FOREST:
                row["provenance"]["chat_id"] = FOREST
                migrated = True
        self._load_rows(rows)
        if migrated:
            self.persist(rows)

    def _load_rows(self, rows):
        cat = parse_catalogue(json.dumps(CATALOGUE).encode(), f"{FOREST}-catalogue")
        self.store = ConstructionStore(LocalGrammar(rows))
        self.rt = Runtime(FOREST, self.engine, EmptyReader(), default_registry(list(cat.tools)), store=self.store,
                          lexicon=Lexicon([], QuestionMap.load()), cards=cat.cards, record_standing=False)
        self.rt.start()

    def read(self, text, player, apply):
        """Read a turn and walk its program, each step through ``apply(step) -> bool`` (the architect's dry run).
        Only a fully answered plan may become a build. Keep refused steps to identify other clearings."""
        async def walk():
            plan = await self.rt.plan(Turn(text=text, speaker=player, addressee=None, participants=(player,),
                                           chat_id=FOREST, message_id=None), window=0)
            if plan.status == "unread": return plan, []
            steps = []
            while plan.status == "needs_tools":
                rows = []
                for step in plan.tool_steps:
                    ok = apply(step); steps.append({"tool": step["tool"], **step["args"]})
                    rows.append({"step_id": step["step_id"], "tool": step["tool"], "args": step["args"],
                                 "verdict": "committed" if ok else "precondition_failed", "value": None, "detail": None if ok else "not possible"})
                plan = await self.rt.resume(plan.plan_id, rows)
            return plan, steps
        with LOCK: plan, steps = self.runner.run(walk())
        if plan.status == "unread": return {"status": "unread", "left": " ".join(plan.left) if plan.left else text}
        if plan.status != "answered": return {"status": "repair", "steps": steps}
        used = self.used([row["id"] for row in plan.hand], player)
        return {"status": "steps", "steps": steps, "phrase": self.phrase(used[0]) if used else None, "used": used}

    def used(self, ids, player):
        """The taught phrases among these, then those inside them, as they stand now."""
        ids = [i for i in ids if self.store.get(i)]
        for i in list(ids): ids += expand(self.store.get(i).meaning, resolver(self.store, FOREST, player), root=i)[1]
        return list(dict.fromkeys(self.store.live_successor(i) or i for i in ids))

    def dependents(self, target, player):
        """Live spells that invoke this construction, even through another spell."""
        return [row for row in self.rows() if row.id != target and target in self.used([row.id], player)]

    def phrase(self, i):
        row = self.store.get(i)
        return {"form": row.provenance[FORM], "by": row.provenance[TEACHER], "ok": row.standing.uses_ok, "wrong": row.standing.uses_failed}

    def rows(self): return [row for row in self.store.live() if row.kind == "taught"]

    def known(self): return [self.phrase(row.id) for row in self.rows()]

    def record(self, used, outcome, player):
        """Score only the invoked routine, never its ingredients independently."""
        if not used:
            return
        with LOCK:
            outer = used[0]
            if not self.store.get(outer) or self.used([outer], player) != used:
                return  # a newer lesson superseded the queued reading
            self.store.record_uses({outer: outcome})
            self.save()

    def wary(self, used):
        """The innermost of these phrases that has gone wrong at least as often as well, if any."""
        return next((p["form"] for p in map(self.phrase, reversed(used)) if p["wrong"] >= max(1, p["ok"])), None)

    def save(self): self.persist([row.to_json() for row in self.rows()])

    def draft(self, form, body, player):
        return teach(self.store, self.engine, TeachRequest([form], body, {}, player, FOREST, replace=True), registry=self.rt.registry)

    def validate(self, form, body, player):
        """The problems with a meaning. It is only tried here: nothing is read through it until it is confirmed."""
        with LOCK:
            draft = self.draft(form, body, player)
            if not draft.problems:
                self.store.update(removes=[s.id for s in draft.specs], replacing_taught=True)
                load_store(self.store, self.engine)
        return list(draft.problems)

    def read_proposed(self, form, body, player, read):
        """Read in a private store without saving. Restore the shared engine before releasing it."""
        with LOCK:
            trial = copy(self)
            try:
                trial._load_rows([row.to_json() for row in self.rows()])
                draft = trial.draft(form, body, player)
                if draft.problems:
                    return {}
                confirm(trial.store, trial.engine, draft.draft_id, by=player)
                return read(trial)
            finally:
                load_store(self.store, self.engine)

    def confirm(self, form, body, player, *, verify=None):
        """The phrase is the forest's, in place of the one it had; what is built on it starts afresh too."""
        with LOCK:
            draft = self.draft(form, body, player)
            if draft.problems: return False
            new = confirm(self.store, self.engine, draft.draft_id, by=player)[0].id
            # The kernel accepts some constructions it cannot read. The
            # on-disk grammar is still the last committed one at this point.
            if verify is not None and not verify(new):
                self.load_grammar(self.grammar)
                return False
            built_on = self.dependents(new, player)
            if built_on:
                self.store.update(puts=[replace(row, standing=Standing()) for row in built_on],
                                  removes=[row.id for row in built_on], replacing_taught=True)
                load_store(self.store, self.engine)
            self.save()
            return True
