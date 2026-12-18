"""Offline intervention on what a returning inhabitant can read and execute."""
import json
import time
from copy import deepcopy

import actions
import agents
import chronicle
import game
from language import command, describe
from research.common.forest import act, aftermath, experimental_look, fresh
from research.eleven.metrics import HOMES
from world import CannotTend, World, catches, lit

ROUNDS = ((0, 1, 2), (0, 1, 2), (3, 1, 2), (3, 4, 2), (3, 4, 5), (3, 4, 5))
BUDGET = 8
GOAL = "Keep a shared hearth alight and a lantern hanging here tonight."
FILES = ("grammar.json", "lessons.json")


def complete(place):
    return lit(place) and "lantern" in place["things"]


def regrow():
    for home in HOMES:
        game.enter(home, create=True)


def switch(saved):
    # Only in a disposable world, between visits, after all actions have settled.
    world = game.WORLD
    for name in FILES:
        world.put(world.root / name, saved.get(name, []))
    # Reload the resident's lesson history alongside their executable grammar.
    game.WORLD = World(world.root)
    game.SPARK.load_grammar(world.root / FILES[0])


def snapshot():
    return {name: json.loads((game.WORLD.root / name).read_text()) for name in FILES}


def respond(move, prior, home, pages):
    op, text = move["move"], move.get("text", "")
    if op == "find":
        place = game.WORLD.find(text)
        if not place:
            return {"reply": "No such clearing."}
        return dict(title=place["title"], here=place["things"],
                    history=[page for title, page in pages if title in (None, place["title"])])
    # Keep the same public record boundary for typed commands and menu selections.
    if op == "say" and (intent := command(text)) and intent.kind not in ("message", "point", "supply", "needs"):
        return {"reply": "Use find with an exact clearing name."}
    if op not in ("say", "invent", "teach", "save", "confirm", "cancel", "wait", "preview"):
        return {"reply": "Unknown move."}
    return act(move, prior, home)


def improvement(before, lesson, editions, home):
    """Would one use of the current parent also have finished from this state?"""
    if len(lesson["woven_from"]) != 1:
        return None
    parent = editions[lesson["woven_from"][0]]
    reading = game.read(parent["words"], home, before)
    phrase = reading.get("phrase")
    if not phrase:
        return None
    chronicle.attribute(game.WORLD, [phrase])
    if phrase.get("revision") != parent["revision"]:
        return None
    try:
        alternative = actions.resolve(before, reading["steps"], time.time())
    except CannotTend:
        return None
    if not complete(alternative) and not (lit(alternative) and catches(alternative["things"])):
        return parent


def run(root, arm, decide, clock):
    if (root / arm).exists():
        raise ValueError("Every run needs an unused study directory")
    if arm not in ("A", "B", "C"):
        raise ValueError("Expected A, B or C")
    fresh(root, arm)
    regrow()
    pages, editions, memories, stores, events = [], {}, {}, {}, []
    for night, cohort in enumerate(ROUNDS, 1):
        clock.return_value += 1200
        if night == 4:
            # Matched external shock. No resident is charged a move or shown a recipe.
            game.enter("Storm", create=True)
            act(dict(move="say", text="build a fire pit"), {}, "Storm")
            assert game.WORLD.over()
            regrow()
            events.append(dict(night=night, shock=True))
            pages.append((None, "The forest was lost and regrew."))
        for seat, (home, actor) in enumerate(zip(HOMES, cohort)):
            if arm != "C":
                switch(stores.get(actor, {}))
            here = game.WORLD.of(home)
            if "lantern" in here["things"]:
                here["things"].remove("lantern")
                game.WORLD.keep(here)
            assert not complete(here)
            memory = memories.setdefault(actor, dict(intention="", visits=0))
            memory["visits"] += 1
            prior = {}
            # Hold exposure fixed at arrival for the descriptive step-match measure.
            exposed = [r["meaning"] for r in editions.values() if r["actor"] != actor
                       and (arm != "A" or r["title"] == home)]
            steps = []
            for turn in range(1, BUDGET + 1):
                look = experimental_look(home)
                view = agents.menu(look, prior, f"11/{night}/{seat}/{turn}")
                public = {k: v for k, v in prior.items() if k not in ("proposal", "question", "reading", "hearth")}
                history = [p for title, p in pages if arm != "A" or title in (None, home)]
                obs = dict(goal=GOAL, night=night, turn=turn, remaining=BUDGET-turn+1,
                           look=view, response=public, chronicle=history, **memory)
                choice = decide(deepcopy(obs))
                if choice is None:  # leave early
                    if turn == 1:
                        events.append(dict(night=night, home=home, actor=actor, left=True))
                    break
                move = agents.select(choice, view)
                if "intention" in choice:
                    memory["intention"] = choice["intention"]
                before = game.WORLD.of(home)
                count = len(game.WORLD.issues)
                prior = respond(move, prior, home, pages)
                issue = game.WORLD.issues[-1] if len(game.WORLD.issues) > count else {}
                event = dict(night=night, home=home, actor=actor, turn=turn, move=move["move"],
                             text=move.get("text", ""), loss=False, matched=False, reuse=False, survived=False,
                             improved=False, returned=False)
                if prior.get("learned") or issue.get("source") == "confirmation":
                    lesson = chronicle.lessons(game.WORLD)[-1]
                    editions[lesson["revision"]] = dict(lesson, actor=actor, number=len(editions) + 1)
                    event["lesson"] = len(editions)
                    pages.append((home, dict(words=lesson["words"], meaning=lesson["meaning"])))
                if lost := game.WORLD.over():
                    steps.clear()
                    prior = aftermath(lost)
                    memory["last_loss"] = prior
                    event["loss"] = True
                    pages.append((None, prior["reply"]))
                    regrow()
                elif issue.get("outcome") == "changed":
                    phrase = issue.get("phrase") or {}
                    revision = phrase.get("revision")
                    lesson = editions.get(revision)
                    if issue.get("used") or phrase or issue.get("alongside") or move["move"] != "say":
                        steps.clear()
                    else:
                        steps.extend(issue["steps"])
                        event["matched"] = any(describe(steps[i:]) in exposed for i in range(len(steps)))
                    change = dict(change=chronicle.passage(issue))
                    if lesson:
                        change["words"] = lesson["words"]
                    pages.append((home, change))
                    # Only a standalone invocation can earn direct credit.
                    if (lesson and move["move"] == "say" and not issue.get("alongside")
                            and move["text"].casefold().strip(" .!?") == lesson["words"].casefold()):
                        event["used"] = lesson["number"]
                        event["reuse"] = lesson["actor"] != actor
                        event["survived"] = lesson["actor"] not in cohort
                        if not complete(before) and complete(game.WORLD.of(home)):
                            parent = improvement(before, lesson, editions, home)
                            if parent:
                                event["improved"] = True
                                event["returned"] = event["reuse"] and parent["actor"] == actor
                else:
                    steps.clear()
                event["goal"] = complete(game.WORLD.of(home))
                events.append(event)
            if arm != "C":
                stores[actor] = snapshot()
    return events
