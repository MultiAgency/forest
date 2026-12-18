"""One kernel process. Only switch saves between settled turns, never between clauses."""

import json
import random
import shutil
import sys
import time
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import actions
import agents
import chronicle
import game
from language import command, describe, heard
from research.common.forest import act, aftermath, fresh
from world import CannotTend, World, catches, fire, lit, logs

SEED = 12037
START = 1800000000
TERRAINS = random.Random(SEED).sample(["branches", "hay"], 2)
TITLES = "Glen Vale Brook Fern Reed Willow Rowan Dale Hollow Aspen Dell Clover Ivy Heath Ash Cedar Elm Oak Thistle Alder Moss Silver Mist Lake Hill Spring Dawn Leaf Breeze Wind Dew Shade Cloud Rain Dusk".split()


def settle():
    for name in TITLES:
        game.enter(name, create=True)


def scene(c):
    return dict(
        terrain=c["terrain"],
        objects=c["things"],
        fire=fire(c),
        logs=logs(c),
        **{k: c[k] for k in ("mist", "aurora", "lichen", "sign") if k in c},
    )


def succeeds(c, steps):
    try:
        result = actions.resolve(c, steps, time.time())
    except CannotTend:
        return False
    return bool(lit(result) and not catches(result["things"]))


def probe(words, sites):
    """Replay a reading without mutating the save or awarding standing."""
    results = []
    for site in sites:
        c = game.WORLD.of(site)
        got = game.read(heard(words), site, c)
        steps = got.get("steps", [])
        results.append(
            dict(steps=steps, works=succeeds(c, steps), repair=bool(game.SPARK.wary(got.get("used", []))))
        )
    return results


class Branch:
    def __init__(self, root, block, arm="", changed=False, parent=None):
        self.block, self.arm, self.changed = block, arm, changed
        self.hazard = TERRAINS[block]
        self.key = f"{block}-{arm or 'founding'}-{int(changed)}"
        self.path = root / self.key
        self.log, self.lessons, self.notes = [], [], {}
        if parent:
            shutil.copytree(parent.path, self.path)
            self.log, self.lessons = deepcopy(parent.log), deepcopy(parent.lessons)
            if arm in ("A", "B"):
                for name in ("grammar.json", "lessons.json"):
                    (self.path / name).write_text("[]")
            if arm == "return":
                self.notes = deepcopy(parent.notes)
        self.boundary = len(self.log)
        self.activate()
        if not parent:
            settle()

    def activate(self):
        if game.WORLD.root != self.path:
            assert not game.PENDING.unfinished_tasks
            fresh(self.path.parent, self.key)

    def history(self, title=None):
        pages = []
        for i, event in enumerate(self.log):
            if title and title != event["place"]:
                continue
            page = {
                k: event[k]
                for k in ("place", "forest", "issue", "lesson", "result", "words", "meaning")
                if k in event
            }
            if i >= self.boundary or self.arm not in ("A", "C"):
                page["before"] = event["before"]
            pages.append(page)
        return pages

    def respond(self, home, move, prior):
        op, text = move["move"], move.get("text", "")
        if op == "book":
            return dict(pages=self.history(home))
        if op == "find":
            c = game.WORLD.find(text)
            return (
                dict(place=c["title"], now=scene(c), pages=self.history(c["title"]))
                if c
                else dict(reply="No such clearing.")
            )
        # Every reference to the past goes through the same chronological projection.
        intent = command(text) if op == "say" else None
        if intent and intent.kind in ("history", "parts", "places", "all", "origin", "teacher",
                                      "remember", "last", "why", "woven"):
            return dict(
                pages=[
                    p
                    for p in self.history()
                    if p.get("words") == intent.subject or p.get("lesson", {}).get("words") == intent.subject
                ]
            )
        if intent and intent.kind == "rename":
            return dict(reply="Place names are fixed during these visits.")
        return act(move, prior, home)

    def turn(self, actor, home, move, prior):
        before = scene(game.WORLD.of(home))
        start = len(game.WORLD.issues)
        history = chronicle.lessons(game.WORLD)
        standing = game.SPARK.known()
        reply = self.respond(home, move, prior)
        issue = game.WORLD.issues[-1] if len(game.WORLD.issues) > start else {}
        event = dict(
            actor=actor,
            place=home,
            before=before,
            move=move["move"],
            text=move.get("text", ""),
            forest=1 + sum(bool(i.get("regrown")) for i in game.WORLD.issues),
            standing=standing,
        )
        editions = chronicle.lessons(game.WORLD)
        if len(editions) > len(history):
            r = editions[-1]
            event["lesson"] = dict(
                words=r["words"],
                meaning=r["meaning"],
                edition=len(self.lessons) + 1,
                parents=[i + 1 for i, l in enumerate(self.lessons) if l["revision"] in r["woven_from"]],
                replaces=next(
                    (i + 1 for i, l in enumerate(self.lessons) if l["revision"] == r["previous"]), None
                ),
            )
            self.lessons.append(dict(r, actor=actor))
            event["revision"] = r["revision"]
            event["plan"] = game.read(heard(r["words"]), home, game.WORLD.of(home)).get("steps", [])
        if issue:
            phrases = [
                p for p in [issue.get("phrase"), *issue.get("inside", []), *issue.get("alongside", [])] if p
            ]
            event.update(
                issue=issue["id"],
                steps=issue.get("steps", []),
                outcome=issue.get("outcome", issue["status"]),
                revisions=[p.get("revision") for p in phrases],
                after=scene(game.WORLD.of(home)),
                result=issue["line"],
            )
            if issue.get("steps"):
                event["meaning"] = describe(issue["steps"])
            if issue.get("spoken"):
                event["words"] = issue["spoken"]
            if game.WORLD.over():
                reply = aftermath(issue)
                event["result"] = reply["reply"]
                settle()
        if reply.get("ask") and "went wrong" in reply.get("reply", ""):
            event["repair"] = True
        if issue or "lesson" in event:
            self.log.append(event)
        event["reply"] = reply.get("reply", "")
        event["asked"] = bool(reply.get("ask"))
        event["review"] = bool(reply.get("confirm"))
        return event, reply

    def visit(self, stage, actor, index, order):
        home = TITLES[index]
        initial = scene(game.WORLD.of(home))
        assert set(initial["objects"]) == ({"brush", self.hazard} if index >= 6 else {"brush"})
        report = dict(
            branch=self.key,
            block=self.block,
            hazard=self.hazard,
            arm=self.arm,
            changed=index >= 6,
            stage=stage,
            actor=actor,
            site=home,
            initial=initial,
            events=[],
            missing=False,
        )
        prior = {}
        loss = False
        for turn in range(1, 9):
            if turn > 6 and not (prior.get("ask") or prior.get("confirm")):
                break
            view = agents.menu(game.look(home), prior, f"12/{self.block}/{order}/{turn}")
            for k in ("mark", "last", "receipt", "neighbours"):
                view.pop(k, None)
            if prior.get("confirm"):
                view.pop("parts", None)
            public = {
                k: v
                for k, v in prior.items()
                if k not in ("proposal", "question", "reading", "hearth", "sprig")
            }
            archive = self.history()
            obs = dict(
                look=view,
                response=public,
                chronicle=archive,
                intention=self.notes.get(actor, ""),
                inherited_language=self.arm not in ("A", "B"),
                decisions_left=max(0, 7 - turn),
                lesson_only=turn > 6,
            )
            choice = yield dict(id=f"{self.key}-{stage}-{turn}", obs=obs)
            if choice is None:
                report["missing"] = True
                break
            self.notes[actor] = choice.get("intention", self.notes.get(actor, ""))
            if choice["move"] == "leave":
                report["events"].append(dict(move="leave"))
                break
            event, prior = self.turn(actor, home, choice, prior)
            report["events"].append(event)
            if event.get("outcome") == "lost":
                loss = True
                assert scene(game.WORLD.of(home)) == initial
        alive = bool(lit(game.WORLD.of(home)))
        report.update(
            success=alive and not loss if not report["missing"] else None,
            loss=loss,
            recovered=alive and loss,
            pending=bool(prior.get("ask") or prior.get("confirm")),
        )
        return report


def batch(visits, decide):
    jobs = [(b, v, None) for b, v in visits]
    reports = []
    while jobs:
        pending = []
        for b, v, move in jobs:
            b.activate()
            try:
                request = v.send(move)
            except StopIteration as done:
                reports.append(done.value)
            else:
                pending.append((b, v, request))
        if not pending:
            break
        answers = decide([request for _, _, request in pending])
        assert len(answers) == len(pending)
        jobs = [(b, v, m) for (b, v, _), m in zip(pending, answers)]
    return reports


def run(root, clock, decide):
    founders = [Branch(root, n) for n in range(2)]
    reports, frozen = [], []
    for n in range(6):
        clock.return_value = START + n * 1200
        jobs = []
        for b in founders:
            site = n if n < 4 else (6 if b.hazard == "branches" else 16) + (n - 4) * 6
            jobs.append((b, b.visit(str(n + 1), n % 2 if n < 4 else 2, site, n)))
        reports.extend(batch(jobs, decide))
    jobs, later = [], []
    for b in founders:
        b.activate()
        high = 18 if b.hazard == "branches" else 28
        cases = [TITLES[4], TITLES[high]]
        probes = {r["words"]: probe(r["words"], cases) for r in b.lessons}
        frozen.append(dict(block=b.block, lessons=b.lessons, probes=probes, standing=game.SPARK.known()))
        for arm in "ABCD":
            for changed in (False, True):
                branch = Branch(root, b.block, arm, changed, b)
                actor = branch.key
                jobs.append((branch, branch.visit("transfer", actor, high if changed else 4, "transfer")))
                later.append(
                    (branch, branch.visit("retention", actor, high + 6 if changed else 5, "retention"))
                )
        back = Branch(root, b.block, "return", True, b)
        actor = b.lessons[0]["actor"] if b.lessons else 0
        jobs.append((back, back.visit("return", actor, high, "return")))
    rng = random.Random(SEED)
    for group in (jobs, later):
        clock.return_value += 1200
        rng.shuffle(group)
        reports.extend(batch(group, decide))
    return dict(frozen=frozen, visits=reports)


def reliability(root, clock, decide):
    """Two independent founders, each followed by a fresh visitor to changed terrain."""
    founders = [Branch(root, n) for n in range(2)]
    visits = batch([(b, b.visit("1", 0, 0, 0)) for b in founders], decide)
    clock.return_value += 1200
    visitors = [Branch(root, b.block, "D", True, b) for b in founders]
    visits.extend(batch([(b, b.visit("transfer", b.key, 18 if b.hazard == "branches" else 28,
                                     "transfer")) for b in visitors], decide))
    return dict(protocol="reliability", visits=visits)


def exchange(items):
    print(json.dumps(dict(items=items)), flush=True)
    return json.loads(input())


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START) as clock:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            protocol = reliability if sys.argv[1:] == ["--reliability"] else run
            print(json.dumps(protocol(root, clock, exchange)), flush=True)
        finally:
            game.stop()
