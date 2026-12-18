"""Private test world. Pipe in game moves and return only the next observation and metrics."""

import csv
import json
from pathlib import Path

import chronicle
import game
from world import World

HOME = "Glen"


def founder(inherit):
    with (Path(__file__).resolve().parents[1] / "eight/events.csv").open() as f:
        for r in csv.DictReader(f):
            if r["run"] != "T1" or int(r["turn"]) < 13:
                continue
            if not inherit and r["move"] in ("invent", "confirm"):
                yield dict(actor=-1, move="wait")
            else:
                move = dict(actor=-1, move=r["move"], text=r["text"])
                if r["proposal"] == "1":
                    move["sequence"] = r["available_sequence"]
                yield move


def start():
    game.enter(HOME, create=True)
    return game.look(HOME)


def act(move, prev, home=HOME):
    op, text = move["move"], move.get("text", "")
    if op == "actions":
        return {"actions": True}
    if op == "wait":
        return {"reply": "You waited."}
    body = {"text": text}
    if op == "save":
        op, body["source"] = "confirm", "save"
    if op == "invent" and move.get("sequence"):
        body["sequence"] = move["sequence"]
    if op not in ("say", "listen", "teach", "confirm", "cancel", "preview", "invent", "book"):
        return {"reply": "Unknown move."}
    if op in ("teach", "confirm"):
        body["question"] = prev.get("question")
    if op == "confirm":
        for key in ("definition", "proposal"):
            body[key] = prev.get(key)
    if op == "say" and text == prev.get("words"):
        body["reading"] = prev.get("reading")
    if op == "say" and text in (prev.get("action"), prev.get("words")):
        body["hearth"] = prev.get("hearth")
    reply = game.Dialogue(home, agent=True, scripted=True).respond(op, body)
    game.PENDING.join()
    if "issue" in reply:
        turn = game.WORLD.issues[-1]
        assert turn["id"] == reply["issue"]
        return {"reply": turn.get("line"), "outcome": turn.get("outcome", turn["status"])}
    if op == "book":
        return {"pages": reply["pages"], "words": [w["notes"] for w in reply["words"]]}
    return reply


def fresh(root, n):
    # Empty grammar, standing, lessons, and issues.
    game.WORLD = World(root / str(n))
    game.SPARK.load_grammar(game.WORLD.root / "grammar.json")


def aftermath(lost):
    # Regrowth replaces the scene, but the speaker still gets the settled result.
    return dict(outcome="lost", reply=f'{lost["caught"]} The forest is gone.',
                last_action=lost["said"])


def experimental_look(home):
    """Earlier inheritance studies explicitly presented the available lessons."""
    look = game.look(home)
    if "ideas" in look:
        words = list(dict.fromkeys(row["words"] for row in chronicle.lessons(game.WORLD)))
        look["phrases"] = words
        look["ideas"].extend(words)
        look["parts"].extend(words)
    return look


def trial(root, arm, commands, *, arrivals=None):
    fresh(root, 1)
    history, replies, generation = [], {}, 1
    yield dict(look=start(), history=[])
    home = HOME
    if arrivals is None:
        arrivals = {6: "Vale", 12: "Brook"}
    for n, cmd in enumerate(commands, 1):
        who = cmd["actor"]
        prior = len(game.WORLD.issues)
        reply = act(cmd, replies.get(who, {}), home)
        replies[who] = reply
        issue = game.WORLD.issues[-1] if len(game.WORLD.issues) > prior else {}
        event = dict(
            forest=generation,
            outcome=issue.get("outcome"),
            steps=issue.get("steps", []),
            learned=issue.get("source") == "confirmation" or bool(reply.get("learned")),
            expression=(issue.get("phrase") or {}).get("form"),
            before=issue.get("before"),
            after=issue.get("after"),
        )
        if arm == "T":
            event["home"] = home
            if event["learned"]:
                lesson = chronicle.lessons(game.WORLD)[-1]
                event.update(expression=lesson["form"], parents=lesson["woven_from"],
                             revision=lesson["revision"], meaning=lesson["meaning"])
            event["used"] = [p.get("revision") for p in
                             [issue.get("phrase"), *issue.get("inside", []), *issue.get("alongside", [])] if p]
        if lost := game.WORLD.over():
            event.update(caught=lost["caught"], stood=lost["stood"])
            if arm != "A":
                book = game.book(home)
                history.append(
                    dict(
                        ending=game.lost(lost)["line"],
                        pages=[p["line"] for p in book["pages"]],
                        lessons=[w["notes"] for w in book["words"]],
                    )
                )
            replies = {}
            generation += 1
            if arm not in ("C", "T"):
                fresh(root, generation)
            game.enter(home, create=True)
            reply = aftermath(lost)
        if arm == "T" and n in arrivals:
            home = arrivals[n]
            game.enter(home, create=True)
        look = experimental_look(home) if arm == "T" else game.look(home)
        # Issue numbers and review hashes are internal, not inherited evidence.
        visible = {k: v for k, v in reply.items() if k not in ("question", "proposal", "reading", "hearth")}
        yield dict(look=look, history=history.copy(), reply=visible, event=event)


if __name__ == "__main__":
    import sys
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        game.start(World(root / "init"))
        try:
            for row in trial(root, sys.argv[1], map(json.loads, sys.stdin)):
                print(json.dumps(row), flush=True)
        finally:
            game.stop()
