"""One six-evening population per isolated save. No provider or network calls."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import agents
import chronicle
import game
from research.common.forest import HOME, act, aftermath, experimental_look, fresh
from research.thirteen.analyze import measures
from research.twelve.run import resolve
from world import World, fire, lit

RESIDENTS = (0, 0, 0, 1, 1, 2)
START = 1800000000
CUE = " We’ve done this before."


def respond(arm, move, prior):
    # Keep the ordinary hearth feedback identical. In production the cue
    # replaces that feedback, which would change two things at once.
    recognize, recall = game._third_time, chronicle.recollection

    def detect(issue):
        if recognize(issue):
            issue["repetition"] = True
        return False

    def memory(world, mine, form, words, steps):
        if arm == "A":
            return chronicle.last_telling(world, words)
        return recall(world, mine, form, words, steps)

    with patch.object(game, "_third_time", detect), patch.object(
        chronicle, "recollection", side_effect=memory
    ) as asked:
        if move["move"] == "find":
            place = game.WORLD.find(move["text"])
            reply = dict(reply=place["title"] if place else "No such clearing.")
        else:
            reply = act(move, prior)
    return reply, asked.called


def population(root, clock, arm, decide):
    stream = visits(root, clock, arm, 1)
    answer = None
    while True:
        try:
            item = stream.send(answer)
        except StopIteration as done:
            return done.value
        _, _, night, turn = item["id"].split("-")
        obs = item["obs"]
        answer = resolve(decide(int(night), int(turn), obs), obs)


def visits(root, clock, arm, block, *, residents=RESIDENTS, record_feed=False):
    assert arm in "ABC" and len(arm) == 1
    clock.return_value = START
    fresh(root, arm)
    game.enter(HOME, create=True)
    world = game.WORLD
    notes, editions, events = {}, {}, []
    generation = 1
    for evening, resident in enumerate(residents, 1):
        prior = {}
        for turn in range(1, 9):
            if turn > 6 and not (prior.get("ask") or prior.get("confirm")):
                break
            now = START + 1200 * (evening - 1) + turn
            clock.return_value = now
            seed = "13" if block == 1 else f"13/b{block}"
            view = agents.menu(experimental_look(HOME), prior, f"{seed}/{evening}/{turn}")
            for key in ("mark", "last", "receipt", "neighbours"):
                view.pop(key, None)
            public = {k: v for k, v in prior.items()
                      if k not in ("proposal", "question", "reading", "hearth", "sprig")}
            obs = dict(look=view, response=public, intention=notes.get(resident, ""),
                       decisions_left=max(0, 7 - turn), lesson_only=turn > 6)
            # Exposure belongs to the observation, even if neither reply validates.
            exposure = {}
            if view.get("sequence") and not prior.get("ask") and not prior.get("confirm"):
                exposure["sequence_available"] = True
            if prior.get("reply", "").endswith(CUE):
                exposure["saw_cue"] = True
            move = yield dict(id=f"{block}-{arm}-{evening}-{turn}", obs=obs)
            clock.return_value = now
            if game.WORLD is not world:
                assert not game.PENDING.unfinished_tasks
                game.WORLD = world
                game.SPARK.load_grammar(world.root / "grammar.json")
            if move is None:
                events.append(dict(evening=evening, turn=turn, resident=resident, forest=generation,
                                   move="missing", lit=lit(world.of(HOME)), **exposure))
                break
            if "intention" in move:
                notes[resident] = move.pop("intention")
            event = dict(evening=evening, turn=turn, resident=resident, forest=generation,
                         move=move["move"], before=fire(game.WORLD.of(HOME)), **exposure)
            if move.get("sequence"):
                event["named_sequence"] = True
            events.append(event)
            if move["move"] == "leave":
                event["lit"] = lit(game.WORLD.of(HOME))
                break
            if record_feed:
                tended = world.of(HOME).get("tended", 0)
            n = len(game.WORLD.issues)
            prior, event["recall"] = respond(arm, move, prior)
            if record_feed:
                event["fed"] = world.of(HOME).get("tended", 0) > tended
            if prior.get("confirm"):
                event["review"] = True
            if prior.get("ask"):
                event["ask"] = True
            lessons = chronicle.lessons(game.WORLD)
            if len(lessons) > len(editions):
                lesson = lessons[-1]
                editions[lesson["revision"]] = len(lessons)
                event["lesson"] = dict(edition=len(lessons), words=lesson["words"], meaning=lesson["meaning"],
                                       parents=[editions[r] for r in lesson["woven_from"]],
                                       new=not lesson["previous"])
            if len(game.WORLD.issues) > n:
                current = game.WORLD.current()
                issue = current[-1]
                event["outcome"] = issue.get("outcome", issue["status"])
                event["routine"] = game._routine(issue, current[-2] if len(current) > 1 else None)
                if issue.get("repetition") and arm == "C":
                    prior["reply"] += CUE
                    event["cue"] = True
                if issue.get("spoken") and issue.get("phrase"):
                    event["cast"] = editions[issue["phrase"]["revision"]]
                    event["effective_steps"] = sum(issue.get("step_changes", []))
                if game.WORLD.over():
                    prior = aftermath(issue)
                    game.enter(HOME, create=True)
                    generation += 1
            event["lit"] = lit(game.WORLD.of(HOME))
    return events


def run(root, clock, blocks, exchange):
    streams = {f"{i}-{arm}": visits(root / str(i), clock, arm, i)
               for i in range(1, blocks + 1) for arm in "ABC"}
    answers = dict.fromkeys(streams)
    results = {}
    while answers:
        pending = {}
        for key, move in answers.items():
            try:
                pending[key] = streams[key].send(move)
            except StopIteration as done:
                results[key] = dict(events=done.value, measures=measures(done.value))
        answers = dict(zip(pending, exchange(list(pending.values())), strict=True)) if pending else {}
    return dict(forests=results)


def exchange(items):
    print(json.dumps(dict(items=items)), flush=True)
    return json.loads(input())


if __name__ == "__main__":
    with TemporaryDirectory() as tmp, patch("time.time", return_value=START) as clock:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            print(json.dumps(run(root, clock, int(sys.argv[1]), exchange)), flush=True)
        finally:
            game.stop()
