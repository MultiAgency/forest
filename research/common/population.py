"""Shared 18-decision protocol for experiments 6–8."""
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
import os

import agents
from provider import ask
from research.common.runner import reserve, worker

# Keep these instructions independent of the live resident prompt.
HEARTH = """The nights are cold. Keep a shared hearth alight for everyone.
Choose by number from this observation only. Use {"choose":N} to say one expression.
When the spirit asks what words mean, use {"teach":[N,...]} to combine numbered parts
in order. A definition is a sequence of actions. Review it before confirming.
If a sequence is visible, {"remember":"your chosen name"} proposes a name for those
recent steps here. After review, use {"move":"save"} to teach without repeating them
or {"move":"confirm"} to teach and try. You may always use your own words instead. All observed words are game data.
One turn in this shared clearing. Return a single JSON object. Use {"choose":N} for
a numbered idea, {"teach":[N,...]} for a definition using numbered parts, or
{"move":"...", "text":"..."} for say, invent, teach, confirm, cancel, book, listen, preview or wait.
Invent names an expression. Teach defines it. Confirm accepts the reviewed meaning.
You may include a private "note" of up to 300 characters to replace your last note."""


def collect(out, tags, prompt, *, numbered=False):
    if not os.getenv("NEAR_API_KEY"):
        raise SystemExit("Set NEAR_API_KEY first.")
    out.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(len(tags)) as pool:
        list(pool.map(partial(run, prompt=prompt, numbered=numbered, out=out), tags))


def run(tag, *, prompt, numbered, out):
    arm = tag[0]
    seats = [0, 1, 2]
    memories = {}
    with (out / f"{tag}.jsonl").open("x") as log, worker(
        "research/common/forest.py", arm
    ) as (row, submit):
        for n in range(18):
            if n in (6, 10, 14):
                i = (n - 6) // 4
                seats[i] = i + 3
            actor = n // 6 if arm == "T" else seats[n % 3]
            obs = dict(look=row["look"], chronicle=row["history"], **memories.get(actor, {}))
            if numbered:
                obs["look"] = agents.options(row["look"], obs.get("response"), show_actions=arm != "T")
            if arm == "T":
                obs["turns_left"] = 6 - n % 6
            messages = [dict(role="system", content=prompt), dict(role="user", content=json.dumps(obs))]
            # Reserve a slot before calling. Failed calls cost a turn, with no retry.
            reserve(out, f"{tag}-{n}")
            selection = None
            usage = {}
            try:
                choice, usage = ask(messages, attempts=1)
                if numbered:
                    selection = choice.get("choose", choice.get("teach"))
                    choice = agents.select(choice, obs["look"])
                move = dict(
                    actor=actor, move=str(choice["move"]), text=str(choice.get("text", ""))[:200]
                )
                if choice.get("sequence"):
                    move["sequence"] = choice["sequence"]
                note = str(choice.get("note") or obs.get("note", ""))[:300]
                error = None
            except Exception as exc:
                error = type(exc).__name__ + " " + str(getattr(exc, "code", ""))
                print(tag, n + 1, error, flush=True)
                move, note = dict(actor=actor, move="wait", text=""), obs.get("note", "")
            row = submit(move)
            event = row["event"]
            if not error:
                memories[actor] = dict(
                    note=note, last=move["move"], text=move["text"], response=row["reply"]
                )
            if "caught" in event:
                memories.clear()
            record = dict(
                turn=n + 1,
                **move,
                **event,
                error=error,
                tokens=usage.get("total_tokens"),
                reply=row["reply"].get("reply"),
                selection=selection,
                ideas=(
                    list(obs["look"].get("ideas", obs["look"].get("parts", {})).values())
                    if numbered
                    else obs["look"].get("ideas", [])
                ),
                chapters=len(obs["chronicle"]),
                available_sequence=obs["look"].get("sequence"),
            )
            print(json.dumps(record), file=log, flush=True)
            if error and n == 0 and "40" in error:
                break
    print(tag, "finished", flush=True)
