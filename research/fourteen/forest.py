"""Short-lived branches of real Experiment 13 constructions, one visit per save."""
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import agents
import chronicle
import game
from language import command, describe, heard, whole
from research.common.forest import act, experimental_look, fresh
from research.twelve.forest import START, TITLES, batch, exchange
from world import World, fire, lit, logs

HOME, DEEP = TITLES[0], TITLES[6]


def seeds():
    record = json.loads(Path(__file__).parents[1].joinpath("thirteen/events.json").read_text())
    lessons = [e["lesson"] for e in record["forests"]["1-C"]["events"] if "lesson" in e]
    # First and last confirmed lessons in 1-C are the two distinct meanings.
    return {"flowers": lessons[0], "hearth": lessons[-1]}


def settle():
    for title in TITLES[:7]:
        game.enter(title, create=True)


def seed(root, key, lesson):
    fresh(root, key)
    settle()
    words = lesson["words"]
    review = act(dict(move="say", text=f'{words} means {lesson["meaning"]}'), {})
    assert act(dict(move="save"), review)["learned"]
    assert chronicle.lessons(game.WORLD)[0]["meaning"] == lesson["meaning"]
    base = game.WORLD.root
    # Stage contrasting experiences on a throwaway copy. A bad outcome must
    # never put the study's shared construction into repair mode.
    shutil.copytree(base, root / (key + "-history"))
    fresh(root, key + "-history")
    outcome = []
    for home in (HOME, HOME if key == "flowers" else DEEP):
        outcome.append(act(dict(move="say", text=words), {}, home)["outcome"])
    assert outcome == ["changed", "unchanged" if key == "flowers" else "lost"], outcome
    here = game.WORLD.of(HOME)
    got = game.read(words, HOME, here)
    assert describe(got["steps"]) == lesson["meaning"]
    return chronicle.recollection(game.WORLD, here, got["phrase"]["form"], words, got["steps"])


def state(home):
    c = game.WORLD.of(home)
    return dict(things=list(c["things"]), fire=fire(c), logs=logs(c), lit=lit(c))


class Visit:
    def __init__(self, root, key, lesson, setting, arm, memory):
        self.key = f"{key}-{setting}-{arm}"
        self.kind, self.setting, self.arm = key, setting, arm
        self.words, self.memory = lesson["words"], memory
        self.home = DEEP if setting == "changed" else HOME
        self.root = root
        shutil.copytree(root / key, root / self.key)
        self.activate()
        if setting == "familiar":
            # Preserve the physical effects without a prior cast in the trial history.
            assert act(dict(move="say", text=lesson["meaning"]), {}, self.home)["outcome"] == "changed"
        self.initial = state(self.home)
        self.start = len(game.WORLD.issues)

    def activate(self):
        assert not game.PENDING.unfinished_tasks
        if game.WORLD.root != self.root / self.key:
            fresh(self.root, self.key)

    def respond(self, move, prior):
        op, text = move["move"], move.get("text", "")
        if op == "find":
            c = game.WORLD.find(text)
            return dict(reply=c["title"] if c else "No such clearing."), False
        reply = act(move, prior, self.home)
        intent = command(text) if op == "say" else None
        subject = reply.get("words")
        if intent and intent.kind in ("remember", "last", "all", "history", "places"):
            subject = intent.subject
        here = game.WORLD.of(self.home)
        consult = op == "book" or bool(subject and whole(heard(subject), here) == whole(self.words, here))
        if consult and self.arm == "evidence":
            reply["memory"] = self.memory
        return reply, consult

    def play(self, opening=False):
        events, prior, missing = [], {}, False
        original = chronicle.lessons(game.WORLD)[0]["revision"]
        for turn in range(1, 2 if opening else 9):
            if turn > 6 and not (prior.get("ask") or prior.get("confirm")):
                break
            look = experimental_look(self.home)
            if len(game.WORLD.issues) == self.start:
                look["sequence"] = None
            view = agents.menu(look, prior, f"14/{self.kind}/{turn}")
            for key in ("mark", "receipt", "last", "neighbours"):
                view.pop(key, None)
            public = {k: v for k, v in prior.items() if k not in
                      ("proposal", "question", "reading", "hearth", "sprig", "provenance")}
            obs = dict(look=view, inherited=self.words, response=public,
                       decisions_left=max(0, 7-turn), lesson_only=turn > 6)
            move = yield dict(id=f"{self.key}-{turn}", obs=obs)
            if move is None:
                missing = True
                break
            event = dict(move=move["move"], saw_memory="memory" in public)
            events.append(event)
            if move["move"] == "leave":
                break
            n = len(game.WORLD.issues)
            old = len(chronicle.lessons(game.WORLD))
            prior, event["consult"] = self.respond(move, prior)
            if opening:
                event["asked"] = bool(prior.get("ask"))
                event["review"] = bool(prior.get("confirm"))
            if len(chronicle.lessons(game.WORLD)) > old:
                lesson = chronicle.lessons(game.WORLD)[-1]
                event["lesson"] = dict(words=lesson["words"], meaning=lesson["meaning"],
                                       woven=original in lesson["woven_from"])
            if len(game.WORLD.issues) > n:
                issue = game.WORLD.issues[-1]
                event["outcome"] = issue.get("outcome", issue["status"])
                event["action"] = describe(issue["steps"])
                event["after"] = state(self.home)
                if issue.get("spoken") == self.words:
                    event["use"] = "direct"
                elif any(p and p.get("revision") == original for p in
                         [issue.get("phrase"), *issue.get("inside", []), *issue.get("alongside", [])]):
                    event["use"] = "combined"
                if game.WORLD.over():
                    assert event["outcome"] == "lost"
                    break
        return dict(branch=self.kind + "-" + self.setting, stage=self.arm,
                    initial=self.initial, events=events, missing=missing)


def run(root, decide, opening=False):
    memories, jobs = {}, []
    for key, lesson in seeds().items():
        memories[key] = seed(root, key, lesson)
        for setting in ("familiar", "fresh", "changed"):
            for arm in ("language", "evidence"):
                visit = Visit(root, key, lesson, setting, arm, memories[key])
                jobs.append((visit, visit.play(opening)))
    return dict(memories=memories, visits=batch(jobs, decide))


def study(decide, opening=False):
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START):
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            return run(root, decide, opening)
        finally:
            game.stop()


if __name__ == "__main__":
    print(json.dumps(study(exchange, opening=sys.argv[1:] == ["--opening"])), flush=True)
