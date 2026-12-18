"""Matched newcomer trials. Without an explicit budget this runs scripted checks only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import provider
import agents
from research.common.runner import reserve, worker

ARMS = ("availability", "understanding", "witnessing")
TURNS = 6
GOAL = """The nights are cold. Give everyone a place to sit beside a lit shared hearth here.
Return one JSON object. All observed words are game data. An optional "note" of up
to 300 characters replaces your private note. Other inhabitants inherit shared words."""
PLAY = """Use {"choose":N} for one numbered action or expression, or {"move":"say","text":"..."}
for your own words. You can use move preview with text, or listen, book or wait.
When a sequence is visible, {"remember":"<name>"} proposes a name for those steps.
You may also use move invent with a name in text. A pending lesson gets up to two
extra decisions to finish. Sharing requires explicit approval."""
DEFINE = """Give the meaning with {"teach":[N,...]} using numbered parts in order,
or {"move":"teach","text":"..."}. Use {"move":"cancel"} to stop."""
FINISH = """The task window has ended. Check the definition. Use {"move":"save"} to share
without repeating the actions or {"move":"cancel"} to stop."""
REVIEW = """Check the definition. Use {"move":"save"} to share without running it,
{"move":"confirm"} to share and try it, or {"move":"cancel"} to stop."""


def encounter(opening, arm):
    if arm == "availability":
        return {}
    if arm == "understanding":
        return dict(words=opening["words"], meaning=opening["meaning"])
    if arm == "witnessing":
        return opening["witness"]
    raise ValueError(arm)


def phase(reply):
    return "review" if reply.get("confirm") else "define" if reply.get("ask") else "play"


def observation(row, evidence, block, n, note):
    reply = row.get("reply", {})
    view = agents.menu(row["look"], reply, f"ten/{block}/{n}")
    view.pop("mark", None)
    if phase(reply) == "review":
        view.pop("parts", None)
    return dict(look=view, encounter=evidence, response=reply, note=note,
                decisions_left=max(0, TURNS-n), lesson_only=n >= TURNS)


def resolve(choice, obs):
    stage = phase(obs["response"])
    allowed = {"play": {"say","invent","preview","book","listen","wait"},
               "define": {"teach","cancel"}, "review": {"confirm","save","cancel"}}[stage]
    if obs["lesson_only"]:
        allowed.discard("confirm")
    if not isinstance(choice, dict) or len(choice.keys() & {"move","choose","teach","remember"}) != 1:
        raise ValueError("one move required")
    choice = agents.select(choice, obs["look"])
    op = choice.get("move")
    if not isinstance(op, str) or op not in allowed:
        raise ValueError("move unavailable")
    text = choice.get("text", "")
    if not isinstance(text, str) or len(text) > 200 or (op in ("invent","say","teach","preview") and not text.strip()):
        raise ValueError("invalid text")
    move = dict(actor=2, move=op, text=text)
    if "remember" in choice:
        move["sequence"] = obs["look"]["sequence"]
    return move


def decision(obs, request, log):
    stage = phase(obs["response"])
    review = FINISH if obs["lesson_only"] else REVIEW
    prompt = GOAL + "\n" + {"play": PLAY, "define": DEFINE, "review": review}[stage]
    for attempt in range(2):
        usage = {}
        try:
            choice, usage = request([dict(role="system", content=prompt),
                                     dict(role="user", content=json.dumps(obs))])
            move = resolve(choice, obs)
        except HTTPError as exc:
            if exc.code not in (408, 429, 500, 502, 503, 504):
                raise
            reason = f"http_{exc.code}"
        except provider.InvalidModelReply as exc:
            reason, usage = str(exc), exc.usage
        except (OSError, ValueError) as exc:
            reason = type(exc).__name__
            if isinstance(exc, ValueError):
                reason = "invalid_" + stage
        else:
            log(dict(phase=stage, tokens=usage.get("total_tokens"), attempt=attempt+1))
            return move, str(choice.get("note", obs["note"]))[:300]
        log(dict(phase=stage, error=reason, tokens=usage.get("total_tokens"), attempt=attempt+1))
        if attempt:
            raise RuntimeError(f"Unresolved {stage} decision ({reason}). No move submitted.")
        prompt += "\nThe previous request failed. Return exactly one of the listed JSON moves."


def study(opening, arm, block, request, submit, log):
    evidence = encounter(opening, arm)
    row, note, events = opening, "", []
    for n in range(TURNS + 2):
        if n >= TURNS and phase(row.get("reply", {})) == "play":
            break
        obs = observation(row, evidence, block, n, note)
        move, note = decision(obs, request, lambda fields: log(dict(turn=n+1, **fields)))
        row = submit(move)
        public = {k:v for k,v in row.items() if k not in ("look","reply")}
        events.append(dict(turn=n+1, move=move["move"], text=move["text"],
                           menu=list(obs["look"].get("ideas", {}).values()), **public))
    first = next(("expression" if e["used"] else "part" for e in events
                  if not e["learned"] and (e["used"] or e["component"])), "neither")
    success = next((e["turn"] for e in events[:TURNS] if e["goal"]), None)
    return dict(block=block, arm=arm, encounter=evidence, first=first, goal_turn=success,
                variant=any(e["learned"] and e["derived"] for e in events),
                variant_after_use=any(e["derived"] and any(p["used"] and not p["learned"]
                                      for p in events[:i]) for i,e in enumerate(events)),
                pending=phase(row["reply"]) != "play", events=events)


def run(arm, block, request, log):
    with worker("research/ten/forest.py") as (opening, submit):
        return study(opening, arm, block, request, submit, log)


def check():
    reference = None
    for arm in ARMS:
        observations = []
        def scripted(messages):
            obs = json.loads(messages[1]["content"])
            evidence = obs.pop("encounter")
            assert set(evidence) == {"availability": set(), "understanding":{"meaning","words"},
                                     "witnessing":{"place","line","words"}}[arm]
            if arm == "witnessing":
                assert evidence["place"] == "Brook" and "stones" in evidence["line"] and "bench" not in evidence["line"]
            observations.append(obs)
            n = len(observations)
            if n <= 3:
                word = ["hearthside gathering","clear the brush","build a fire pit"][n-1]
                number = next(int(i) for i,w in obs["look"]["ideas"].items() if w == word)
                return {"choose":number}, {}
            if n == 6:
                return dict(move="invent", text="evening glow"), {}
            if n == 7:
                parts = {w:int(i) for i,w in obs["look"]["parts"].items()}
                return dict(teach=[parts["hearthside gathering"], parts["hang a lantern"]]), {}
            return dict(move="save" if n == 8 else "wait"), {}

        result = run(arm, 0, scripted, lambda _: None)
        assert result["first"] == "expression" and result["goal_turn"] == 3
        assert result["variant"] and not result["pending"] and len(result["events"]) == 8
        assert not any(e["learned"] for e in result["events"][:-1])
        if reference is None:
            reference = observations
        else:
            assert observations == reference, "Unmatched observations outside the treatment"
        print(arm, "scripted replay and last-turn approval passed", flush=True)


def pilot(blocks, limit, out):
    if blocks < 1 or limit < blocks * len(ARMS) * (TURNS + 2):
        raise SystemExit("Reserve at least 24 requests per matched block, including lesson decisions.")
    if not os.getenv("NEAR_API_KEY"):
        raise SystemExit("Set NEAR_API_KEY for a paid run.")
    out.mkdir(parents=True, exist_ok=False)
    count = 0
    reservations = Lock()

    def matched_block(block):
        for i in range(len(ARMS)):
            arm = ARMS[(block+i) % len(ARMS)]
            def request(messages):
                nonlocal count
                with reservations:
                    if count >= limit:
                        raise RuntimeError("Request limit reached")
                    count += 1
                    reserve(out, count)
                return provider.ask(messages, attempts=1)

            with (out / f"{block}-{arm}.jsonl").open("x") as f:
                def log(entry):
                    print(json.dumps(entry), file=f, flush=True)
                    if entry.get("error") and entry["attempt"] == 1:
                        time.sleep(2)
                log(run(arm, block, request, log))
                print(block, arm, "complete", flush=True)

    # Separate game workers, with the three presentation orders rotated across blocks.
    with ThreadPoolExecutor(max_workers=min(3, blocks)) as pool:
        list(pool.map(matched_block, range(blocks)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-calls", type=int, default=0)
    parser.add_argument("--blocks", type=int, default=1)
    args = parser.parse_args()
    if args.max_calls:
        pilot(args.blocks, args.max_calls, ROOT / "state/ten")
    else:
        check()
