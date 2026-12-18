"""Coordinate one forest, its shared grammar and the ordered actions of its players."""
import copy, hashlib, hmac, json, secrets, sys, threading, time, traceback
from dataclasses import asdict, dataclass, replace
from queue import Queue
from typing import NamedTuple

import actions
import chronicle
from language import (
    HOW, KNOWN, bare_name, clarification, color_family, command, concrete, conversation, correction,
    definition, describe, heard, ordinary_action, ordinary_word, pattern_prefix, phrase_name, plain,
    portable, split, told, whole,
)
from spark import Spark
from world import (
    BLAZING_SECONDS, BOARD_LIMIT, BUILDABLE, BUILT, FIRE_TEXT, LICHEN, PILE, SKY, WILD, CannotTend, Change, World,
    catches, ecology, fire, fire_hazards, lit, location, logs, look as seen_in, map_mark, names, place_name,
    sign_line, valid_sign, valid_title,
)


WORLD = None


def start(world: World):
    """Start the single writer for this process after local recovery."""
    global WORLD, SPARK, WORKER
    if WORLD is not None:
        raise RuntimeError("A forest is already running")
    WORLD = world
    SPARK = Spark(world.root / "grammar.json", lambda rows: WORLD.put(WORLD.root / "grammar.json", rows))
    WORKER = threading.Thread(target=_drain, name="forest-actions", daemon=True)
    WORKER.start()


def stop():
    """Allow a short drain, then leave interrupted actions to startup recovery."""
    PENDING.put(None)
    WORKER.join(timeout=5)
    SPARK.close()


def forecast(mine, steps, now):
    """Resolve the entire cast on a copy. A blocked step cancels even an earlier fire."""
    try:
        after = actions.resolve(mine, steps, now)
    except CannotTend as missing:
        return False, f" {missing}", ()
    change = Change(mine, after)
    note = "" if change else " It’s like that here already."
    return change.rekindled, note, tuple(fire_hazards(after, now))


def forest_warning(fuel, *, trial=False):
    if not fuel: return ""
    materials = {"brush": "dry brush", "branches": "low branches", "hay": "hay"}
    remaining = " and ".join(materials[item] for item in fuel)
    warning = "If we try it here, we’d lose the forest." if trial else "We’d lose the forest here."
    return f"{warning} The {remaining} would catch fire. "


class Lesson(NamedTuple):
    form: str
    steps: list
    body: list
    original: str
    definition: str
    revisions: dict
    context: list
    prompt: str
    examples: dict | None = None
    trial_fuel: tuple = ()
    trial_steps: list | None = None


@dataclass(frozen=True)
class Question:
    asked: str
    request: str
    inventing: bool = False
    lesson: Lesson | None = None
    memory: int | None = None
    interrupted_by: int | None = None

    @property
    def version(self):
        """The reviewed meaning, recomputable from the tab's words and the current grammar."""
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()

    def ask(self, line, **details):
        return {"reply": line, "ask": True, **details}

    def demonstration(self):
        """Only show a complete visual lesson. Never illustrate part of a longer request.

        Built things are listed once each, in order. The browser pictures the
        lesson only if it can draw every one of them."""
        lesson = self.lesson
        if not lesson or lesson.context != [None]:
            return None
        effects = {}
        for step in lesson.steps:
            tool, thing = step["tool"], step["thing"]
            if tool == "tint" and thing in LICHEN:
                effects["lichen"] = thing
            elif tool in ("build", "clear") and thing in SKY:
                effects[thing] = tool == "build"
            elif tool == "build" and thing in BUILT:
                things = effects.setdefault("things", [])
                if thing not in things: things.append(thing)
            else:
                return None
        return effects

    def review(self, notice=""):
        # Only a completed review carries a proposal. export() supplies the
        # words needed to reconstruct this tab's question on the next turn.
        warning = forest_warning(self.lesson.trial_fuel, trial=True)
        return {"reply": warning + notice + self.lesson.prompt, "warning": warning,
                "confirm": True, "proposal": self.version,
                "definition": self.lesson.original, "forest_loss": bool(self.lesson.trial_fuel)}


# A public turn number identifies a change. Only the submitting response
# carries its proof. It never enters a save, a log or a public snapshot.
_UNDO_KEY = secrets.token_bytes()


def _undo_proof(turn):
    return hmac.digest(_UNDO_KEY, f"{turn['mark']}:{turn['id']}".encode(), "sha256").hex()


PENDING = Queue()
SUBMIT_LOCK = threading.Lock()  # assign issue IDs and enqueue in the same order
ACTION_LOCK = threading.Lock()  # one draft at a time, so a check sees only its own change


def start_action(issue):
    PENDING.put(issue)


def log_failure():
    """Report where a handler failed. Exception messages can contain a player's words."""
    error = sys.exception()
    frames = traceback.extract_tb(error.__traceback__)
    path = " -> ".join(f"{frame.name}:{frame.lineno}" for frame in frames)
    print(type(error).__name__, path, file=sys.stderr)


def _drain():
    while True:
        issue = PENDING.get()
        try:
            if issue is None: return
            if not WORLD.failed:
                work(issue)
        except Exception:
            log_failure()
            if not WORLD.failed and issue["status"] in ("open", "building"):
                WORLD.update(issue, status="refused", line="I couldn't finish that. Please try again.")
        finally:
            PENDING.task_done()


def work(issue):
    """Run one queued turn through the world's draft and commit path."""
    where = issue["clearing"]
    with ACTION_LOCK:
        if WORLD.over() or issue not in WORLD.current():
            return WORLD.update(issue, status="refused", line="That forest is gone.")
        try:
            failed = bool(WORLD.build(issue, actions.apply, finish_action))
        except CannotTend as exc:
            line = str(exc)
            if issue.get("source") == "confirmation":
                line = f"I learned the spell. {exc}"
            elif issue["phrase"] and fire(WORLD.named(where)) == "cold":
                line = f"I remember those words. {exc}"
            WORLD.update(issue, status="refused", line=line)
            return
        except Exception:
            if WORLD.failed: raise
            log_failure()
            failed = True
    if failed:
        WORLD.update(issue, status="refused", line="That went wrong, so I left everything as it was. I'm sorry.")


def finish_action(issue, was, now):
    """Finalize standing and feedback inside the same save as the world change."""
    ref = issue["place"]
    over = "stood" in issue
    changed = Change.recorded(issue)
    # A mixed request records mentions, but its net effect cannot establish
    # which independent clause helped or caused the loss.
    if changed and issue.get("spoken"):
        # A faithful reading can still end the forest. That is evidence about
        # this place, not permission to replace a shared definition.
        SPARK.record(issue["used"], "world" if over else "ok", ref)
    issue["outcome"] = "lost" if over else "changed" if changed else "unchanged"
    if over:
        line = lost(issue)["line"]
    elif not changed:
        line = "It's like that already."
    else:
        line = chronicle.passage(issue, changed, speaker="I")
        if _third_time(issue):
            issue["repetition"] = True
            line += " We’ve done this before."
        elif lit(now) and not lit(was):
            line += " Save a log for later." if logs(now) else " Let's gather wood for later."
        elif changed.fed and lit(now):
            line += " The embers caught!" if fire(was) == "embers" else " The new log is catching."
        elif changed.logs > 0 and fire(now) == "blazing":
            line += " We can build while the fire is strong."
    # Only a single spell that changed the clearing is named on the receipt.
    if (not over and issue.get("source") == "confirmation" and issue["phrase"]
            and not (changed and issue.get("spoken"))):
        line = f'I learned “{plain(issue["phrase"]["form"], now)}”. {line}'
    issue["line"] = line
    issue["resolved_at"] = time.time()


def lost(issue):
    """The end of a forest, as everyone is told it: how long it stood and how many fires remained, then the action that ended it."""
    def some(n, what): return f"{n} {what}{'' if n == 1 else 's'}"
    minutes, seconds = divmod(int(issue["stood"]), 60)
    hours, minutes = divmod(minutes, 60)
    duration = " ".join(some(n, unit) for n, unit in ((hours, "hour"), (minutes, "minute"), (seconds, "second")) if n)
    total = some(issue["fires"], "lit clearing") if "fires" in issue else some(issue.get("places", issue.get("players", 0)), "clearing")
    # A public ending can outlive the speaker. Never quote the raw request.
    words = issue.get("spoken") or describe(issue.get("steps", []))
    account = f" The last action {location(issue)} was “{words}”." if words else ""
    return {"score": f"Stood {duration or 'less than a second'}, {total}.", "from": issue["clearing"],
            "line": f"{issue['caught']} The forest is gone.{account} I still remember the words."}


def read(text, ref, mine, *, everyday=False, teaching=False, grammar=None):
    """Try the whole expression first. Split only when the grammar cannot read it."""
    if grammar is None:
        grammar = SPARK

    def dry(step, place=mine["name"]):
        thing = step["args"]["thing"]
        allowed = {"feed": ("log",), "tint": LICHEN, "build": BUILDABLE, "clear": KNOWN}
        return step["args"]["place"] == place and thing in allowed.get(step["tool"], ())
    request = whole(text, mine)
    got = grammar.read(request, ref, dry)
    if got["status"] == "unread":
        # Terrain wording affects parsing. Retry only an exact local lesson
        # with a neutral place, keeping the kernel's own validated plan.
        form = portable(request, mine)
        if form.endswith(" at {P}") and any(concrete(p["form"], text) == form for p in grammar.known()):
            local = grammar.read(form.removesuffix("{P}") + "the clearing", ref,
                                 lambda step: dry(step, "clearing"))
            if local["status"] == "steps" and exact_phrase(local, text, mine):
                got = dict(local, steps=[dict(step, place=mine["name"]) for step in local["steps"]])
    if got["status"] == "steps" and got["steps"]: return {**got, "parts": [text]}
    places = {s["place"] for s in got.get("steps", [])} & {c["name"] for c in WORLD.clearings()} - {mine["name"]}
    if places: return {"elsewhere": places.pop()}
    line = text.lower().strip(" .!?")
    parts = split(line)
    if len(parts) < 2:
        if (everyday or teaching) and (action := ordinary_action(text, teaching=teaching)):
            return read(action, ref, mine, grammar=grammar)
        return {"lost": text}
    steps, clauses, used, segments = [], [], [], []
    phrase = None
    for part in parts:
        clause = read(part, ref, mine, everyday=everyday, teaching=teaching, grammar=grammar)
        if "steps" not in clause:
            if (everyday or teaching) and "lost" in clause:
                clause["preceding"] = len(clauses) + clause.get("preceding", 0)
            return clause
        steps.extend(clause["steps"])
        clauses.extend(clause["parts"])
        if "segments" in clause:
            segments.extend(clause["segments"])
        else:
            # Only a public phrase or a canonical action can enter a shared draft.
            if clause["phrase"]:
                form = clause["phrase"]["form"]
                words = plain(concrete(form, part), mine) if exact_phrase(clause, part, mine) else None
            else:
                words = describe(clause["steps"])
            segments.append((len(clause["steps"]), words))
        used.extend(clause["used"])
        phrase = phrase or clause["phrase"]
    return {"steps": steps, "parts": clauses, "segments": segments, "used": list(dict.fromkeys(used)), "phrase": phrase}


def exact_phrase(got, words, mine):
    """A phrase inside a longer request cannot authorize that whole request."""
    phrase = got.get("phrase")
    return bool(phrase and concrete(phrase["form"], words) == portable(whole(heard(words), mine), mine))


def reading(got, fuel=(), *, request=None):
    """Bind a preview to its meaning, nested lessons and the fire risk shown here."""
    versions = lesson_revisions(got["phrase"]["form"], got["used"]) if got["phrase"] else {}
    plan = [got["steps"], got["used"], versions, fuel]
    if request is not None:  # A whole request is never interchangeable with a single spell.
        plan.append(request)
    return hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()


def turn_phrases(got, ref, learned):
    """Attribute a turn to an explicit lesson or a single expression.
    Preserve independent mentions without crediting them for the whole result."""
    if not got["used"]: return None, [], []
    if len(got["parts"]) == 1:
        # The kernel already returned the outer expression followed by its dependencies.
        inside = [SPARK.phrase(i) for i in got["used"][1:]]
        chronicle.attribute(WORLD, [got["phrase"], *inside])
        return got["phrase"], inside, []
    phrases = {i: SPARK.phrase(i) for i in got["used"]}
    chronicle.attribute(WORLD, phrases.values())
    target = next((i for i, p in phrases.items() if p["form"] == learned), None)
    phrase = phrases.pop(target, None)
    nested = SPARK.used([target], ref) if phrase else []
    inside = [phrases.pop(i) for i in nested if i in phrases]
    return phrase, inside, list(phrases.values())


def _turn(here, turns, number=None):
    """Latest or specified turn, always scoped to the current forest and clearing."""
    if not here:
        return None
    return next((turn for turn in reversed(turns)
                 if turn["clearing"] == here["name"] and (number is None or turn["id"] == number)), None)


def last(ref):
    return _turn(WORLD.of(ref), WORLD.current())


def _undo_target(here, turns):
    """Skip refusals and unchanged turns. Pending work and undo both end the search."""
    if not here: return None
    for turn in reversed(turns):
        if turn["clearing"] != here["name"] or turn["status"] == "refused":
            continue
        if turn["status"] != "merged" or "stood" in turn:
            return None
        if Change.recorded(turn):
            return turn


def calls(steps):
    """Steps as the kernel's own tool calls, in whichever clearing they are said."""
    return [{"call": s["tool"], "args": {"thing": s["thing"], "place": "{P}"}} for s in steps]


def request_context(pending, ref, mine):
    """Freeze the other clauses that confirmation will replay, separately from
    the definition. They belong to this turn, not to the new expression."""
    def clauses(text):
        if whole(text, mine) == pending.asked:
            yield None  # position of the proposed meaning
            return
        # Confirmation repeats the original request through Dialogue.say.
        got = read(text, ref, mine, everyday=True)
        # A correction can already be read in full using its old meaning.
        parts = split(text.lower().strip(" .!?")) if "lost" in got else got.get("parts", [])
        if len(parts) > 1:
            for part in parts:
                yield from clauses(part)
            return
        yield (got.get("steps", []), reading(got) if got.get("phrase") else None)
    return list(clauses(heard(pending.request)))


def mist_steps(color, mine):
    return [dict(tool="tint", thing=color, place=mine["name"]),
            dict(tool="build", thing="mist", place=mine["name"])]


def color_examples(color, tail, ref, mine):
    """Only direct, current, confirmed lessons can seed a family."""
    latest = {row["form"]: row for row in chronicle.lessons(WORLD)}
    examples = {}
    for other in LICHEN:
        if other == color:
            continue
        words = f"{other} {tail}"
        form = words + " at {P}"
        row = latest.get(form)
        if not row or not row.get("revision") or row.get("woven_from"):
            return None
        got = read(words, ref, mine)
        if (got.get("steps") != mist_steps(other, mine) or not got.get("phrase")
                or got["phrase"]["form"] != form or len(got["used"]) != 1 or SPARK.wary(got["used"])):
            return None
        examples[form] = row["revision"]
    return examples if len(examples) >= 2 else None


def lesson_revisions(form, used):
    """Include the form being replaced and the nested lessons in its proposed meaning."""
    forms = {form, *(SPARK.phrase(i)["form"] for i in used)}
    return {r["form"]: r.get("revision") for r in chronicle.lessons(WORLD) if r["form"] in forms}


def retry_words(mine):
    """A new clearing with the same name can revisit the words that ended the last forest."""
    ended = next((i for i in reversed(WORLD.issues) if "stood" in i), None)
    if not ended or ended.get("retired") or ended.get("title") != mine["title"] or not ended.get("used"): return None
    live = {row.id for row in SPARK.rows()}
    if not live.issuperset(ended["used"]): return None
    form = SPARK.wary(ended["used"])
    if form:
        words = concrete(form, ended["said"])
        if "{X}" not in words: return plain(words, mine)


def place_memory(place, turns, *, enduring=False, after=None):
    """A greeting needs a surviving trace. An explicit map lookup can also recall the past."""
    local = [i for i in reversed(turns) if i["clearing"] == place["name"]]
    if not any(i.get("phrase") for i in local): return None
    live = {row.id for row in SPARK.rows()}

    def witnessed_words(issue):
        phrase = issue.get("phrase")
        if (not phrase or not phrase.get("revision") or not issue.get("title")
                or "{X}" in phrase["form"] or not issue.get("used") or not live.issuperset(issue["used"])):
            return None
        words = plain(phrase["form"], place)
        if chronicle.exact_use(issue, words) and not SPARK.wary(issue["used"]):
            return words

    # Ordinary turns can replace a spell's effect without inheriting its credit.
    memory = chronicle.place_memory(WORLD, place, ((witnessed_words(i), i) for i in local),
                                    enduring=enduring, after=after)
    if enduring and memory:
        # Let the trace stand in for the scenery, keeping heat, hazards and directions.
        conditions = [FIRE_TEXT.get(place["fire"], "It’s cold tonight.")]
        conditions.extend(WILD[t] for t in catches(place["things"]))
        if "sign" in place: conditions.append(sign_line(place["sign"]))
        memory["conditions"] = " ".join(conditions)
    return memory


def at(mark, clearings=None):
    """Public map coordinates. A place with the same name after regrowth is distinct."""
    if not mark: return ""
    if clearings is None: clearings = WORLD.map_places()
    return next((c["ref"] for c in clearings if c["mark"] == mark), "")


def _current_origin(phrase):
    """A historical name can only direct a visitor to the original place."""
    origin = phrase.get("origin")
    if origin and phrase.get("mark"):
        source = WORLD.find(origin)
        if not source or map_mark(source) != phrase["mark"]:
            return None
    return origin


def forest(ref="", since=None, *, known=(), find="", focus="", issue=None, mark=None, after=None):
    # The worker lands the clearing, standing and reply together under this lock.
    # A poll must never report a finished turn alongside the previous clearing.
    with WORLD.lock:
        clearings = WORLD.map_places()
        if mark is not None: ref = at(mark, clearings)
        return _forest(ref, since, known, find, focus, issue, clearings, WORLD.current(), after)


def _visible_clearings(clearings, ref, known, wanted, now, over):
    """Annotate only the copies in this snapshot. A search must match a full name."""
    known, match, visible = set(known), None, []
    for c in clearings:
        if wanted and any(wanted == n.casefold() for n in names(c)):
            match = c["name"]
        if c["ref"] != ref and c["name"] != match and c.get("mark") not in known:
            continue
        c = copy.deepcopy(c)
        stage = fire(c, now) if not over else None
        c.update(ecology=ecology(c, now), look=(seen_in(c) + " " + FIRE_TEXT.get(stage, "")).strip(), fire=stage,
                 lit=stage in ("blazing", "burning", "embers"), burned=bool(over))
        visible.append(c)
    return visible, match


def _local_words(mine, turns):
    if not mine: return []
    mark = map_mark(mine)
    words = dict.fromkeys(row["words"] for row in chronicle.lessons(WORLD) if row.get("mark") == mark)
    for turn in turns:
        if turn["clearing"] == mine["name"] and turn.get("spoken") and chronicle.witnessed_change(turn):
            words[turn["spoken"]] = None
    return list(words)


def _fire_care(stage, stock, ideas):
    if not stage:
        return []
    if stage == "cold":
        return ["relight the fire"]
    care = ["add a log" if stock else HOW["log pile"]]
    if stage == "blazing" and stock:
        for item in ("bench", "lantern", "rug", "kettle"):
            if HOW[item] in ideas:
                care.insert(0, HOW[item])
                break
    if 0 < stock < PILE:
        care.append(HOW["log pile"])
    return care


def _actions(mine, over, turns):
    """Keep the full teaching vocabulary separate from actions useful right now."""
    local = _local_words(mine, turns)
    ideas = [how for t, how in HOW.items() if mine and t not in SKY and t not in mine["things"]]
    care = []
    if mine and not over:
        stage, stock = mine["fire"], logs(mine)
        care = _fire_care(stage, stock, ideas)
        # Offer one build before the weather and color choices.
        weather = [f"clear the {k}" if mine.get(k) else HOW[k] for k in SKY]
        colors = [f"wear {color}" for color in LICHEN if color != mine.get("lichen", "green")]
        ideas[1:1] = weather + colors
        if stock < PILE and HOW["log pile"] not in ideas:
            ideas.append(HOW["log pile"])
        ideas.extend(f"clear the {item}" for item in WILD if item in mine["things"])
    asks = list(dict.fromkeys([*care, *ideas]))
    if mine and not over:
        # Teaching can include steps that are already complete or not yet possible here.
        ideas.extend(how for how in HOW.values() if how not in ideas)
        ideas.extend(f"clear the {item}" for item in WILD if item not in mine["things"])
        if "add a log" not in ideas: ideas.append("add a log")
        ideas.append(f'wear {mine.get("lichen", "green")}')
    return {"phrases": local, "ideas": ideas, "asks": asks}


def _recent_clauses(mine, turns):
    """Read the latest uninterrupted run here, newest public clause first."""
    newer = None
    for turn in reversed(turns):
        if turn["clearing"] != mine["name"]:
            # Other visitors can act elsewhere after this run, but never join two runs.
            if newer is not None: break
            continue
        at = turn.get("at")
        if newer is not None and (at is None or not 0 <= newer - at < BLAZING_SECONDS):
            break
        if turn.get("retired") or turn["status"] != "merged" or turn.get("outcome") != "changed":
            break
        steps = turn["steps"]
        if not steps or any("sign" in s or s["tool"] not in ("build", "clear", "tint", "feed") for s in steps):
            break
        if "performed" in turn:
            if not turn["performed"] or not all(turn["performed"]): break
            yield from reversed(turn["performed"])
        elif turn.get("spoken"):
            yield turn["spoken"]
        elif not turn.get("used"):
            for step in reversed(steps):
                yield describe([step])
        else:
            # Older mixed turns do not record which public clauses took effect.
            break
        if at is None: break
        newer = at


def recent_sequence(mine, turns, *, single=False):
    """The steps here the spirit can still name. Learning words here closes the run before them."""
    if not mine:
        return None
    mark = map_mark(mine)
    named = max((row.get("after_issue", 0) for row in WORLD.lessons if row.get("mark") == mark), default=0)
    return _sequence(mine, [turn for turn in turns if turn["id"] > named], single=single)


def _sequence(mine, turns, *, single=False):
    """Keep the longest suffix that fits. Only an explicit request can name one clause."""
    if not mine:
        return None
    parts = []
    remaining = 200
    for words in _recent_clauses(mine, turns):
        if len(words) > remaining: break
        parts.append(words)
        remaining -= len(words) + len(", then ")
    if len(parts) >= 2 or (single and parts):
        return ", then ".join(reversed(parts))
    return None


def _routine(turn, prior):
    """Recognize only a sequence the ordinary naming interaction can reproduce."""
    def eligible(t):
        return (t and t.get("at") is not None and t.get("outcome") == "changed"
                and t["status"] == "merged" and not t.get("retired") and not t.get("used")
                and all(step["thing"] != "sign" for step in t["steps"]))

    if not eligible(turn):
        return None
    # Recognition still compares one compound request or a pair of nearby turns.
    mine = {"name": turn["clearing"]}
    words = _sequence(mine, [turn])
    if words or not eligible(prior):
        return words
    return _sequence(mine, [prior, turn])


def _already_named(words):
    # Use the latest public definition, including object patterns taught by example.
    latest = {lesson["form"]: lesson["meaning"] for lesson in chronicle.lessons(WORLD)}
    for form, meaning in latest.items():
        if words == meaning:
            return True
        if "{X}" in form:
            action, _, rest = words.partition(", then ")
            if action in HOW.values() and rest == meaning.partition(", then ")[2]:
                return True
    return False


def _third_time(issue):
    """Count distinct occasions across this forest. Never look ahead to queued turns."""
    if issue.get("used"):
        return False
    turns = WORLD.current()
    here = issue["clearing"]
    prior = next((t for t in reversed(turns) if t["id"] < issue["id"] and t["clearing"] == here), None)
    words = _routine(issue, prior)
    if not words:
        return False

    previous, seen = {}, {}
    occasions = 0
    for turn in turns:
        if turn["id"] > issue["id"]:
            break
        place = turn["clearing"]
        earlier = previous.get(place)
        previous[place] = turn
        if turn.get("repetition") and place == here and issue["at"] - turn["at"] < BLAZING_SECONDS:
            return False
        # Most of a long history ends in a different action. Skip reconstructing it.
        if not issue.get("performed") and not turn.get("performed") and turn.get("steps"):
            last, wanted = turn["steps"][-1], issue["steps"][-1]
            if last.get("tool") != wanted["tool"] or last.get("thing") != wanted["thing"]:
                continue
        if _routine(turn, earlier) != words:
            continue
        last_time = seen.get(place)
        seen[place] = turn["at"]
        if last_time is None or turn["at"] - last_time >= BLAZING_SECONDS:
            occasions += 1
            if occasions == 3:
                return turn["id"] == issue["id"] and not _already_named(words)
    return False


def public_line(turn):
    """Old sign receipts may contain an inscription. Narrate the change afresh."""
    if "stood" in turn:
        return lost(turn)["line"]
    if turn["status"] == "merged" and "after" in turn:
        change = Change.recorded(turn)
        if change.sign or turn.get("retired"):
            return chronicle.passage(turn, change) or "Nothing changed."
    return turn.get("line")


def _receipt(turn):
    if not turn:
        return None
    line = "That change was taken back." if turn["status"] in ("not like that", "undone") else public_line(turn)
    receipt = {"id": turn["id"], "status": turn["status"], "line": line}
    if "stood" in turn:
        return dict(receipt, outcome="lost", line=lost(turn)["line"])
    # Describe this turn even if a visitor has since changed the clearing.
    if chronicle.witnessed_change(turn):
        receipt["changed"] = True
        if words := turn.get("spoken"):
            revision = turn["phrase"].get("revision")
            receipt.update(spell=words, learned=turn.get("source") == "confirmation",
                           sprig=chronicle.sprigs(chronicle.lessons(WORLD)).get(revision))
    return receipt


def _latest_change(turn, undo):
    if not turn:
        return None
    change = Change.recorded(turn)
    merged = turn["status"] == "merged"
    return {
        "id": turn["id"], "status": turn["status"], "line": public_line(turn),
        "undoable": undo and undo["id"],
        "composed": bool(merged and "stood" not in turn and change and turn.get("inside")),
        "change": chronicle.passage(turn, change) if merged and change else "",
    }


def _forest(ref, since, known, find, focus, issue, clearings, turns, after):
    over = next((turn for turn in turns if "stood" in turn), None)
    now = time.time()
    wanted = place_name(find).casefold() if not over else ""
    visible, match = _visible_clearings(clearings, ref, known, wanted, now, over)
    # A focus can select only an already discovered place. Never search by marker alone.
    mine = next((c for c in visible if c["ref"] == ref), None)
    undo = _undo_target(mine, turns) if not over else None
    if wanted:
        target = next((c for c in visible if c["name"] == match), None)
    else:
        target = next((c for c in visible if focus and c.get("mark") == focus), None)
    # A later visit can land a turn before this tab receives its own result.
    return {
        "you": mine and mine["name"],
        "mark": mine and mine["mark"],
        "last": _latest_change(_turn(mine, turns), undo),
        "sequence": recent_sequence(mine, turns) if not over else None,
        "receipt": _receipt(_turn(mine, turns, issue)) if issue else None,
        "clearings": visible,
        "match": match,
        "memory": place_memory(target, turns) if target and not over else None,
        "arrival_memory": place_memory(mine, turns, enduring=True, after=after) if mine and not over else None,
        "echoes": list(chronicle.echoes(turns, mine["name"], map_mark(mine), since))
                  if mine and not over and since is not None else [],
        "free": [] if mine else WORLD.free()[:1],
        "fires": over.get("fires") if over else sum(lit(c, now) for c in clearings),
        "rings": sum(bool(i.get("regrown")) for i in WORLD.issues),
        "over": lost(over) if over else None,
        **_actions(mine, over, turns),
    }


def look(ref="", find="", issue=None, *, mark=None):
    """An agent can also look up a place by its public name."""
    seen = forest(ref, find=find, issue=issue, mark=mark)
    mine = next((c for c in seen["clearings"] if c["name"] == seen["you"]), None)
    if seen["over"]: return {"receipt": seen["receipt"], "look": "There's nothing left but ash.", "over": f"{seen['over']['score']} {seen['over']['line']}"}
    if not mine: return {"expired": True, "reply": "Find a clearing by name first."}

    def view(c):
        return {"clearing": c["name"], "title": c.get("title"), "look": c["look"], "here": c["things"], "ecology":c["ecology"],
                "fire": c["fire"], "logs": logs(c),
                **({"sign": c["sign"]} if "sign" in c else {})}

    near = [c for c in seen["clearings"] if c["name"] != seen["you"]]
    return {**view(mine), "mark": seen["mark"], "last": seen["last"], "receipt": seen["receipt"], "neighbours": [view(c) for c in near],
            "sequence": seen["sequence"], "phrases": [], "ideas": seen["asks"], "parts": seen["ideas"]}


def enter(text, *, create=False):
    """Opening a place has no side effects. Creating a missing place is a separate choice."""
    try:
        title = valid_title(text)
    except ValueError as error:
        return {"reply": str(error)}
    with ACTION_LOCK, WORLD.lock:
        over = WORLD.over()
        here = None if over else WORLD.find(title)
        if not here and not create:
            return {"missing": True, "title": title, "reply": f"Shall we make “{title}”?\nAnyone who finds it can change the clearing."}
        created = not here
        if created:
            with WORLD.batch():
                if over:
                    WORLD.regrow()
                here = WORLD.join(title)
        return {"title": here["title"], "mark": map_mark(here), "clearing": here["name"], "created": created}


def name_clearing(ref, text):
    """Serialize naming with drafts, which replace the entire clearing when they land."""
    if not ACTION_LOCK.acquire(blocking=False):
        return {"reply": "I’m still working. Try the name again in a moment."}
    try:
        pending = last(ref)
        if pending and pending["status"] in ("open", "building"):
            return {"reply": "Let me finish your last request first."}
        try:
            title = WORLD.name_clearing(ref, text)
        except ValueError as error:
            return {"reply": str(error)}
        return {"title": title, "reply": f"We’ll call this place {title}. Its earlier names still lead here."}
    finally:
        ACTION_LOCK.release()


def book(ref):
    mine = WORLD.of(ref)
    live = {p["form"] for p in SPARK.known()}
    return chronicle.book(WORLD, ref, live, lambda form, said: plain(concrete(form, said), mine), lost)


def whisper(place):
    """One detail the spirit can notice here, without offering a solution."""
    heat = fire(place)
    things = place["things"]
    if heat == "cold":
        return "I curled up in the ashes. They’re cold all the way through."
    if heat == "embers":
        return "There’s a little red heart beating under the ash."
    if heat and "kettle" in things:
        return "Listen. The kettle is singing almost the same note as the fire."
    if place.get("mist") and "lantern" in things:
        return "The mist has made a little moon of the lantern."
    if place.get("aurora"):
        return "When the sky moves like that, I can’t help swaying with it."
    if "bench" in things:
        return "There’s room for two on the bench. I don’t take up much space."
    if heat:
        return "I can feel the fire all the way out to the tips of my lichen."
    if place.get("mist"):
        return "Be very still. You can feel the mist gathering on your eyelashes."
    if "flowers" in things:
        return "I’m trying to learn the names the bees have for these flowers."
    return {
        "pines": "When the wind moves through the pines, I can hear the sea.",
        "birch": "Put an ear to a birch. I like to listen to the water climbing.",
        "meadow": "The grass bends in waves. From down here it’s a green sea.",
        "river": "The river keeps saying something. I almost have it.",
        "barn": "I like the little stripes of moonlight between the boards.",
        "ridge": "Up here I can hear the wind coming before it reaches us.",
    }[place["terrain"]]


@dataclass
class Dialogue:
    """One conversation at a place. HTTP reconstructs it from this tab's words on each turn."""
    ref: str
    agent: bool = False
    # Only an in-process study replay can cast without the forest-loss review.
    scripted: bool = False
    question: Question | None = None
    about: str | None = None

    def respond(self, action, body):
        """Rebuild a review from text only. Never execute client-supplied plans or share pending words."""
        text = str(body.get("text", "")).strip()
        if len(text) > 200 or (action == "confirm" and len(str(body.get("definition", ""))) > 200):
            return {"failed": True, "reply": "Please shorten that to 200 characters or fewer."}
        here = WORLD.of(self.ref)
        if action in ("teach", "confirm"):
            problem = self._restore_question(body.get("question"), here)
            if problem:
                return problem
            if action == "confirm":
                if body["question"].get("color_pattern"):
                    review = self.color_review(here)
                    if not review or body.get("definition") != review["definition"]:
                        self.cancel()
                        return {"stale": True, "reply": "Those words have changed. Ask me again."}
                else:
                    review = self.teach(str(body.get("definition", "")))
                if not review.get("confirm"): return self.export(review, here)
                # Older clients used source="save" to opt out of a trial.
                try_now = body.get("try_now", body.get("source") != "save")
                answer = self.confirm(body.get("proposal"), try_now=try_now is True)
            else:
                previous = body.get("definition")
                if not previous and self.question.memory and not self.question.interrupted_by:
                    previous = recent_sequence(here, WORLD.current(), single=True)
                if (text.lower().startswith(("just ", "only ")) and
                        isinstance(previous, str) and 0 < len(previous) <= 200):
                    prior = definition(previous, plain(self.question.asked, here))
                    text = correction(text, read(prior, self.ref, here, teaching=True).get("steps", []))
                answer = self.teach(text)
        elif action in ("say", "command"):
            source = body.get("source")
            if action == "say" and source == "lookup":
                # A taught name takes precedence over the browser's map shortcut.
                form = portable(whole(heard(text), here), here)
                if not any(row["form"] == form for row in SPARK.known()):
                    return {"reply": "", "lookup": True}
                source = "input"
            self.about = str(body.get("about") or "") or None
            if self.about and len(self.about) > 200: self.about = None
            answer = self.say(text, source if source in ("book", "input", "echo", "map") else "api",
                              body.get("reading"), body.get("hearth"), command_only=action == "command",
                              review_risk=not self.scripted,
                              observed=body.get("observed"), arrival=body.get("arrival"), after=body.get("after"))
        elif action == "undo": answer = self.undo(body.get("issue"), body.get("undo"))
        elif action == "listen": answer = self.listen()
        elif action == "preview": answer = self.preview(text)
        elif action == "invent":
            answer = self.invent(text)
            if answer.get("ask") and body.get("sequence"):
                if body["sequence"] != recent_sequence(here, WORLD.current()):
                    return {"name_needed": True, "stale": True, "reply": "Something changed while we were talking. I kept your draft so we can check the steps together."}
                self.question = replace(self.question, memory=last(self.ref)["id"])
                answer = self.teach(body["sequence"])
        elif action == "cancel": return self.cancel()
        elif action == "book": return book(self.ref)
        elif action == "name":
            if body.get("previous") != here["title"]:
                return {"failed": True, "reply": "The name has changed. Cancel and tap the new name to try again."}
            return name_clearing(self.ref, text)
        else: raise ValueError("Unknown move")
        if answer.get("confirm") and body.get("visual") is True and self.question:
            if effects := self.question.demonstration():
                answer["demonstration"] = effects
        return self.export(answer, here)

    def _restore_question(self, q, here):
        """Reconstruct the question from this tab's words and the public record."""
        if not isinstance(q, dict) or q.get("mark") != map_mark(here):
            return {"reply": "Ask me again in this clearing.", "stale": True}
        request, words = q.get("request"), q.get("words")
        if "correction" in q or not all(isinstance(t, str) and 0 < len(t) <= 200 for t in (request, words)):
            return {"reply": "Which words should I learn?", "stale": True}
        elif q.get("inventing"):
            if request != words: return {"reply": "Give that phrase a name again.", "stale": True}
            result = self.invent(words)
            if not self.question: return result
            if "memory" in q:
                return self._check_memory(here, q["memory"])
        else:
            self.question = Question(whole(words, here), request)
            if None not in request_context(self.question, self.ref, here):
                return {"reply": "Those words have changed. Ask me again.", "stale": True}

    def _check_memory(self, here, memory):
        """A later turn changes the approval, never the steps being named."""
        turns = WORLD.current()
        if type(memory) is not int or not _turn(here, turns, memory):
            self.cancel()
            return {"reply": "The clearing has changed. Ask me again.", "stale": True}
        latest = _turn(here, turns)["id"]
        changed = latest != memory or not recent_sequence(here, turns, single=True)
        self.question = replace(self.question, memory=memory, interrupted_by=latest if changed else None)

    def export(self, answer, here):
        if self.question and (answer.get("ask") or answer.get("confirm")):
            q = self.question
            answer["question"] = {"words": plain(q.asked, here), "mark": map_mark(here),
                                  "request": q.request, "inventing": q.inventing}
            if q.lesson and q.lesson.examples:
                answer["question"]["color_pattern"] = True
            if q.memory:
                answer["question"]["memory"] = q.memory
        if self.about: answer["about"] = self.about
        return answer

    def _arrival_reply(self, changes, observed, arrival, after):
        """Recall the greeting, or the latest local change since the previous visit."""
        self.about = None
        if type(after) is not int or after < 0:
            after = None
        with WORLD.lock:
            visit = forest(self.ref, after=after)
            memory, latest = visit["arrival_memory"], visit["last"]
            # Undo can replace a trace without changing the latest turn number.
            if ((observed is not None and observed != (latest["id"] if latest else 0))
                    or (arrival is not None and arrival != (memory["trace"] if memory else ""))
                    or (arrival is None and observed is not None and latest and latest["status"] == "undone")):
                return {"reply": "The clearing has changed. Ask me again." if changes
                        else "I can’t tell which words they used here."}
            if changes:
                recent = next((i for i in reversed(WORLD.current()) if i["id"] > (after or 0)
                               and i["clearing"] == visit["you"] and chronicle.witnessed_change(i)), None)
                if not recent:
                    return {"reply": "It’s quiet here. Nothing has changed."}
                # A plain action or a removal can leave an older spell visible.
                # Never credit that spell for the newer change.
                if not memory or not memory["trace"].startswith(f"{recent['id']}:"):
                    line = chronicle.passage(recent)
                    if memory and memory.get("woven") and after is not None:
                        line = f'{memory["woven"]} {line}'
                    return {"reply": line}
            if not memory:
                return {"reply": "I can’t tell which words they used here."}
            self.about = memory["words"]
            line = memory.get("woven") or f'{memory["change"]} They said “{self.about}”.'
            return {"reply": line, "arrival": memory["trace"], "sprig": memory["sprig"]}

    def _run_command(self, intent, said, source, mine, observed=None, arrival=None, after=None):
        """Only a recognized command gets here. Literal arguments never become build instructions."""
        kind, subject, resource = intent
        if kind == "needs":
            return {"reply": ecology(mine, time.time())["line"]}
        if kind in ("arrival", "changes"):
            return self._arrival_reply(kind == "changes", observed, arrival, after)
        if kind == "rename":
            return {"previous": mine["title"], "naming": subject, "reply": "What shall we call this place?"}
        if kind == "supply":
            now = time.time()
            local = ecology(mine, now)
            donor = WORLD.find(subject)
            if not donor:
                return {"failed": True, "reply": "I can’t find that source. Check its full name."}
            offer = ecology(donor, now)["offer"]
            if offer != resource or resource != local["need"] or local["supplied_by"]:
                return {"failed": True, "reply": f'{donor["title"]} offers {offer}. {local["line"]}'}
            step = dict(tool="supply", thing=resource, source=donor["title"], until=local["renews"], place=mine["name"])
        elif kind in ("point", "message"):
            if kind == "point":
                target = WORLD.find(subject)
                if not target:
                    return {"failed": True, "reply": "I can’t find that clearing. Check its full name."}
                sign = {"to": target["title"]}
            else:
                sign = {"text": subject}
                if not valid_sign(sign):
                    return {"failed": True, "reply": f"Write 1–{BOARD_LIMIT} characters on the sign, without angle brackets or hidden characters."}
            step = dict(tool="build", thing="sign", place=mine["name"], sign=sign)
            if self.agent and kind == "point":
                step["if_blank"] = True
        else:
            if subject.lower() in ("that", "it", "those words", "this expression", "its meaning"):
                subject = self.about
                if not subject:
                    return {"reply": "Which words do you mean?"}
            if kind in ("meaning", "teacher"):
                return self.preview(subject, teacher_only=kind == "teacher")
            if kind == "why":
                turn = last(self.ref)
                if (not turn or not turn.get("spoken") or turn["spoken"] != subject or
                        turn["status"] != "merged" or turn.get("retired")):
                    return {"reply": "Which words do you mean?"}
                return {"reply": f'I heard “{subject}”. At the time, that meant “{describe(turn["steps"])}”.'}
            return self.trace(subject, kind)

        self.about = None
        self.cancel()
        return self._submit(mine, said, source, {"steps": [step], "used": []})

    def trace(self, words, topic="all"):
        mine = WORLD.of(self.ref)
        got = read(heard(words), self.ref, mine)
        if not exact_phrase(got, words, mine):
            return {"reply": f"I haven't been taught “{words}”."}
        phrase = got["phrase"]
        self.about = words
        if topic in ("last", "remember"):
            spoken = plain(concrete(phrase["form"], words), mine)
            if topic == "remember":
                memory = chronicle.recollection(WORLD, mine, phrase["form"], spoken, got["steps"])
                account = f'Today “{spoken}” means {describe(got["steps"])}. ' + memory
            else:
                account = chronicle.last_telling(WORLD, spoken)
            return {"reply": account}

        def descendants():
            children = SPARK.dependents(got["used"][0], self.ref)
            return [f'“{plain(SPARK.phrase(row.id)["form"], mine)}”' for row in children]

        if topic == "woven":
            names = descendants()
            return {"reply": ("I hear those words in " + ", ".join(names) + ".") if names
                    else "I don’t know another spell that uses those words yet."}
        trail = chronicle.provenance(WORLD, phrase["form"], chronicle.lessons(WORLD),
                                     [SPARK.phrase(i)["form"] for i in got["used"][1:]],
                                     lambda form, said: plain(concrete(form, said), mine))
        rows = trail["editions"]
        trail["current"] = describe(got["steps"])
        def where(r):
            return f'{r["title"]} (Forest {r["forest"]})'
        parts = [f'“{r["words"]}” from {where(r)}' for r in trail["dependencies"]]
        places = list(dict.fromkeys(where(r) for r in trail["uses"] if not r["nested"]))
        changes = [f'At {where(r)} I learned to {r["meaning"]}.' for r in rows]
        if not rows or trail["current"] != rows[-1]["meaning"]:
            changes.append(f'Now I {trail["current"]}.')
        answers = {
            "origin": f'First taught at {where(rows[0])}.' if rows else "I have no record of the first lesson.",
            "parts": "It uses " + ", ".join(parts) + "." if parts else "It calls no other taught expressions.",
            "places": "It changed " + ", ".join(places) + "." if places else "I have no direct, lasting use on record.",
            "history": " ".join(changes),
        }
        if topic == "all":
            # Tell the first lesson once. A living connection isn't evidence of a cast.
            story = [answers["origin"]]
            if rows:
                story.append(f'I learned to {rows[0]["meaning"]}.')
            if rows and places == [where(rows[0])]:
                story.append("I saw it change that clearing.")
            elif places:
                story.append(answers["places"])
            story.extend(changes[1:] if rows else changes)
            if parts:
                story.append("It follows changes to " + ", ".join(parts) + ".")
            if names := descendants():
                story.append("I hear those words in " + ", ".join(names[:3]) + ".")
            line = " ".join(story)
        else:
            line = answers[topic]
        return {"reply": f'“{words}” · {line}', "provenance": trail}

    def preview(self, words, teacher_only=False, *, alternative=None):
        mine = WORLD.of(self.ref)
        got = read(heard(words), self.ref, mine)
        if not exact_phrase(got, words, mine):
            return {"reply": f"I haven't been taught “{words}”."}
        phrase = got["phrase"]
        # An unresolved choice must preserve the subject of “trace that”.
        if not alternative:
            self.about = words
        history = chronicle.lessons(WORLD)
        chronicle.attribute(WORLD, [phrase], history)
        origin = _current_origin(phrase)
        if origin:
            credit = f"I learned those words at {origin}."
        elif phrase.get("origin"):
            credit = f"I learned those words at {phrase['origin']} in an earlier forest."
        else:
            credit = "Those words came from an earlier telling."
        if teacher_only: return {"reply": credit}
        now = time.time()
        relight, note, fuel = forecast(mine, got["steps"], now)
        warning = forest_warning(fuel)
        meaning = describe(got["steps"], relight=relight)
        notice = "These words also have a lesson. " if alternative else ""
        line = f"{warning}{notice}“{words}” means {meaning}. {credit}{note}"
        # Publish only the same actions described in the preview. The reading
        # still binds a later request to the exact lesson that was shown.
        steps = [{"tool": step["tool"], "thing": step["thing"]} for step in got["steps"]]
        answer = {"reply": line, "reading": reading(got, fuel), "words": words, "origin": origin, "steps": steps,
                  "forest_loss": bool(fuel), "warning": warning,
                  "sprig": chronicle.sprigs(history).get(phrase.get("revision"))}
        if any(step["tool"] == "feed" for step in steps):
            answer["hearth"] = actions.hearth(mine, now)
        if alternative:
            answer["command"] = alternative.label
        return answer

    def cancel(self):
        self.question = None
        return {"reply": "Never mind, then. What would you like?"}

    def name_taken(self):
        self.cancel()
        return {"reply": "Those words already mean something to me. What else could we call it?", "name_needed": True}

    def reserved_name(self):
        self.cancel()
        return {"reply": "I use those words as a command. What else could we call it?", "name_needed": True}

    def _check_name(self, pending, mine):
        """Only the spirit's request to repair failed words can replace a live meaning."""
        words = plain(pending.asked, mine)
        got = read(words, self.ref, mine)
        if not pending.inventing and got.get("used"):
            failed = SPARK.wary(got["used"])
            if failed and concrete(failed, words) == portable(pending.asked, mine):
                return
        if command(words) or command(pending.request):
            return self.reserved_name()
        # A second visitor can finish teaching while this question is still open.
        if got.get("lost") != words:
            return self.name_taken()

    def invent(self, words):
        """Reserve no names and never act on a proposed name, even if it already works."""
        self.cancel()
        mine = WORLD.of(self.ref)
        name = phrase_name(words)
        if not name:
            if command(words):
                return self.reserved_name()
            return {"reply": "Give it a short name of its own.", "name_needed": True}
        if ordinary_word(name):
            return self.name_taken()
        asked = whole(heard(name), mine)
        if asked != f"{name} at the {mine['name']}" or read(name, self.ref, mine).get("lost") != name:
            return self.name_taken()
        self.question = Question(asked, name, inventing=True)
        return self.question.ask(f'“{name}” … What shall I do when I hear it?')

    def name_memory(self, name, mine, observed):
        """Offer a reading of a local memory. Only confirmation can publish it."""
        if ordinary_word(name.lower()):
            return {"reply": "I already know that word. What else shall we call it?"}
        answer = self.invent(name)
        if not answer.get("ask"):
            return {"reply": answer["reply"]}
        sequence = recent_sequence(mine, WORLD.current(), single=True)
        if not sequence:
            return answer
        turn = last(self.ref)
        if observed is not None and observed != turn["id"]:
            self.cancel()
            return {"reply": "The clearing has changed. Which steps did you mean?"}
        self.question = replace(self.question, memory=turn["id"])
        return self.teach(sequence)

    def say(self, text, source="input", expected=None, hearth=None, *, learned=None, command_only=False,
            observed=None, arrival=None, after=None, reviewed_fuel=None, reviewed_steps=None, review_risk=False):
        mine, said = WORLD.of(self.ref), text
        if hearth is not None and hearth != actions.hearth(mine, time.time()):
            return {"reply": "The fire has changed. Ask me again."}

        # A reviewed phrase can only execute its reviewed meaning. A command button
        # can only run a command. Neither may fall through to the other on failure.
        intent = command(said) if expected is None and learned is None else None
        if command_only and not intent:
            return {"failed": True, "reply": "I can’t use those words as a command."}
        if intent:
            if not command_only:
                # Older grammars can contain names now reserved for commands.
                form = portable(whole(heard(said), mine), mine)
                if any(row["form"] == form for row in SPARK.known()):
                    return self.preview(said, alternative=intent)
            if intent.kind == "spell":
                return self.name_memory(intent.subject, mine, observed)
            if intent.kind == "define":
                answer = self.invent(intent.subject)
                if answer.get("ask"):
                    answer = self.teach(intent.detail)
                return {**answer, "definition": intent.detail}
            return self._run_command(intent, said, source, mine, observed, arrival, after)

        previous_topic, self.about = self.about, None
        self.cancel()
        text = heard(said)
        got = read(text, self.ref, mine, everyday=True)
        if expected is not None and "steps" not in got:
            return self.preview(said)
        if "elsewhere" in got: return {"reply": "Open that clearing on the map first. I can only work where we are."}
        if "lost" in got:
            # A specific request such as “could you gather …” takes precedence
            # over a generic question. Keep whole accounts ahead of list repair.
            detail = clarification(text, got["lost"], got.get("preceding", 0))
            if detail and got["lost"] == text:
                return {"reply": detail}
            if reply := conversation(said, mine=mine, observation=whisper(mine), about=previous_topic):
                return {"reply": reply}
            if detail:
                return {"reply": detail}
            if name := bare_name(said):
                if ordinary_word(name):
                    return {"reply": f"What would you like to do with {name}?"}
                if name == heard(name) and recent_sequence(mine, WORLD.current()):
                    return self.name_memory(name, mine, observed)
            words = whole(got["lost"], mine)
            if command(plain(words, mine)):
                return self.reserved_name()
            self.question = Question(words, said)
            if review := self.color_review(mine):
                return review
            return self.question.ask(f"“{plain(words, mine)}” is new to me.\nWhat does it mean?")
        if reviewed_steps is not None and got["steps"] != reviewed_steps:
            return {"reply": "The request has changed. Ask me again."}
        # Speech, suggestions and agent moves use the same whole-turn forecast as
        # the book. Even a safe direct cast carries the empty risk to the worker, so
        # another visitor cannot turn it into an unreviewed loss while queued.
        if expected is not None or review_risk:
            now = time.time()
            _, _, reviewed_fuel = forecast(mine, got["steps"], now)
            if exact_phrase(got, said, mine):
                if (reviewed_fuel or expected is not None) and reading(got, reviewed_fuel) != expected:
                    revised = self.preview(said)
                    if not revised.get("forest_loss"):
                        revised["reply"] = "Something has changed. " + revised["reply"]
                    return revised
            elif reviewed_fuel:
                # A built-in step or a list has no single Chronicle entry.
                token = reading(got, reviewed_fuel, request=said)
                if expected != token:
                    warning = forest_warning(reviewed_fuel)
                    return {"reply": warning + "I’d " + describe(got["steps"]) + ".",
                            "words": said, "reading": token, "hearth": actions.hearth(mine, now),
                            "forest_loss": True, "warning": warning, "whole_request": True}
            elif expected is not None:
                return {"reply": "The request has changed. Ask me again."}
        if wary := SPARK.wary(got["used"]):  # words that have gone wrong as often as well are taught again before they are used
            words = concrete(wary, said).replace("{P}", f"the {mine['name']}")
            self.question = Question(words, said)
            if None not in request_context(self.question, self.ref, mine):
                # A failing phrase can be nested inside a longer routine. Repair
                # just that phrase without replaying unreviewed outer steps.
                self.question = Question(words, plain(words, mine))
            return self.question.ask(f"I've done “{plain(words, mine)}” before, and it went wrong. What should I do instead?",
                                     review=plain(words, mine) == retry_words(mine))
        return self._submit(mine, said, source, got, learned, hearth, reviewed_fuel)

    def _submit(self, mine, said, source, got, learned=None, hearth=None, reviewed_fuel=None):
        phrase, inside, alongside = turn_phrases(got, self.ref, learned)
        if phrase:
            self.about = plain(concrete(phrase["form"], said), mine)
        # Store only the canonical public expression from a single reading.
        # An explicit null distinguishes a mixed use from a legacy turn.
        spoken = None
        if phrase and len(got["parts"]) == 1 and exact_phrase(got, said, mine):
            spoken = plain(concrete(phrase["form"], said), mine)
        with SUBMIT_LOCK:
            issue = WORLD.add_issue({"place": self.ref, "mark": map_mark(mine), "source": source,
                                     "agent": self.agent, "clearing": mine["name"], "title": mine.get("title"),
                                     "said": said, "spoken": spoken, "steps": got["steps"],
                                     **({"segments": got["segments"]} if got.get("segments") else {}),
                                     **({"hearth": hearth} if hearth is not None else {}),
                                     **({"reviewed_fuel": list(reviewed_fuel)} if reviewed_fuel is not None else {}),
                                     "status": "open", "phrase": phrase, "inside": inside,
                                     "alongside": alongside, "used": got["used"], "at": time.time()})
            start_action(issue)
        origin = _current_origin(phrase) if phrase and phrase.get("mark") != map_mark(mine) else None
        line = f"I learned those words at {origin}. Watch." if origin else "Watch."
        answer = {"reply": line, "issue": issue["id"]}
        if not self.agent: answer["undo"] = _undo_proof(issue)
        return answer

    def undo(self, expected, proof):
        """Restore this change alone. The lesson and its standing survive."""
        if not ACTION_LOCK.acquire(timeout=1):
            return {"failed": True, "reply": "I’m in the middle of something. Try again in a moment."}
        try:
            with WORLD.lock:
                turn = _undo_target(WORLD.of(self.ref), WORLD.current())
                eligible = (turn and type(expected) is int and turn["id"] == expected
                            and turn.get("mark") and isinstance(proof, str) and proof.isascii()
                            and hmac.compare_digest(proof, _undo_proof(turn)))
                if not eligible or not WORLD.undo(turn):
                    return {"stale": True, "reply": "That change can’t be undone anymore."}
                reply = "I’ve put it back the way it was."
                if turn["used"]:
                    reply += " I still remember the words."
                return {"reply": reply}
        finally:
            ACTION_LOCK.release()

    def color_review(self, mine):
        pending = self.question
        words = plain(pending.asked, mine)
        family = color_family(words)
        if (not family or pending.inventing or phrase_name(pending.request) != words
                or whole(heard(words), mine) != pending.asked):
            return None
        color, tail = family
        examples = color_examples(color, tail, self.ref, mine)
        if not examples:
            return None
        steps = mist_steps(color, mine)
        meaning = describe(steps)
        lesson = Lesson(form="{C} " + tail + " at {P}", steps=steps,
                        body=["wear {C} at {P}", "build mist at {P}"],
                        original=meaning, definition=heard(meaning), revisions={}, context=[None],
                        prompt=f"{color.capitalize()} this time, with the mist around us. Shall I remember the pattern for the whole forest and try it here?",
                        examples=examples)
        self.question = replace(pending, lesson=lesson)
        return self.question.review()

    def teach(self, meaning):
        """A new meaning for the words, in every clearing: the words belong to the forest."""
        pending, mine = self.question, WORLD.of(self.ref)
        if not pending: return {"reply": "Tell me what you'd like."}
        asked = pending.asked
        # Editing a proposal invalidates the previous confirmation, even if the edit fails.
        pending = replace(pending, lesson=None)
        self.question = pending
        if problem := self._check_name(pending, mine):
            return problem
        original = meaning
        meaning = definition(original, plain(asked, mine))
        got = read(meaning, self.ref, mine, teaching=True)
        if "steps" not in got:
            return self.question.ask(f"I don't follow “{got.get('lost', meaning)}”. Can you say that part another way?")
        words, body = portable(asked, mine), []
        for part in got["parts"]:
            clause = portable(whole(part, mine), mine)
            if clause == words:
                # Capture the previous meaning so an edit cannot refer to itself.
                body.extend(calls(read(part, self.ref, mine)["steps"]))
            else:
                body.append(clause)
        prefix = None if pending.inventing else pattern_prefix(words, body[0])
        if prefix:
            words = prefix + " {X} at {P}"
            body[0] = "build {X} at {P}"
        elif any("{X}" in p["form"] and concrete(p["form"], words) == words for p in SPARK.known()):
            return self.question.ask("Start by building the thing you named. What should go with it?")
        parents = [form for i in got["used"] if (form := SPARK.phrase(i)["form"]) != words]
        problems = SPARK.validate(words, body, self.ref)
        if problems and any(clause in parents for clause in body) and all(
                "does not read in the live grammar" in problem for problem in problems):
            # The kernel can read “nightfall at the P” where “nightfall at P”
            # fails. Keep the parent reference and validate the whole lesson again.
            body = [clause.replace(" at {P}", " at the {P}") if clause in parents else clause
                    for clause in body]
            problems = SPARK.validate(words, body, self.ref)
        if any("already the live" in p for p in problems):
            return pending.ask("That's what I do already. What else could I do?")
        if problems:
            return pending.ask("I can't learn it that way. Try other words.")
        revisions = lesson_revisions(words, got["used"])
        notice = "This will change the meaning for everyone. " if words in revisions else ""
        if pending.interrupted_by:
            prompt = f"The clearing changed. Shall I still remember “{plain(asked, mine)}” as “{describe(got['steps'])}”?"
        elif pending.memory and original == recent_sequence(mine, WORLD.current(), single=True):
            # Offer the reading of recent steps as a guess the visitor can correct.
            prompt = f"“{plain(asked, mine)}”… for what we just did: “{describe(got['steps'])}”?"
        elif pending.memory:
            prompt = f"“{plain(asked, mine)}”… So that means “{describe(got['steps'])}”."
        elif prefix:
            # Keep the variable while showing the concrete effects of this example,
            # including the current meanings of any phrases woven into it.
            prompt = f"{notice}“{prefix}…” builds whatever you name. Here I'll {describe(got['steps'])}."
        else:
            effect = describe(got["steps"]) if got["used"] else ", then ".join(told(p) for p in got["parts"])
            prompt = f"{notice}“{plain(asked, mine)}” means {effect}."
        context = request_context(pending, self.ref, mine)
        trial_fuel = ()
        steps = []
        if prefix and len(context) > 1:
            # The new pattern can give meaning to other clauses in this same turn.
            def read_request(grammar):
                return read(heard(pending.request), self.ref, mine, everyday=True, grammar=grammar)

            with WORLD.lock:
                trial = SPARK.read_proposed(words, body, self.ref, read_request)
            steps = trial.get("steps", [])
        elif None in context and all(c is None or c[0] for c in context):
            steps = [s for c in context for s in (got["steps"] if c is None else c[0])]
        if steps:
            if len(context) > 1:
                prompt += f" For the whole request I'll {describe(steps)}."
            if not pending.memory:  # Naming a demonstration never repeats it.
                _, _, trial_fuel = forecast(mine, steps, time.time())
        if parents:
            prompt += " This follows changes to " + ", ".join(f"“{plain(p, mine)}”" for p in parents) + "."
        if not pending.interrupted_by:
            # The question says what yes does. A risky trial needs an explicit request.
            prompt += (" Shall I remember it for the whole forest?" if pending.memory else
                       " Shall I remember it for the whole forest, without trying it here?" if trial_fuel else
                       " Shall I remember it for the whole forest and try it here?")
        lesson = Lesson(form=words, body=body, steps=got["steps"], original=original, definition=meaning,
                        revisions=revisions, context=context, prompt=prompt, trial_fuel=trial_fuel,
                        trial_steps=steps if len(context) > 1 else None)
        self.question = replace(pending, lesson=lesson)
        return self.question.review()

    def confirm(self, proposal, *, try_now=True):
        """Publish a reviewed lesson. Only a requested trial earns action feedback."""
        pending = self.question
        if not pending or not pending.lesson:
            return {"reply": "That lesson is no longer waiting."}
        asked, request, lesson = pending.asked, pending.request, pending.lesson
        if proposal != pending.version:
            if pending.interrupted_by:
                return pending.review()
            return pending.review("The lesson has changed. ")
        mine = WORLD.of(self.ref)
        if problem := self._check_name(pending, mine):
            return problem
        if lesson.examples:
            color, tail = color_family(plain(asked, mine))
            if color_examples(color, tail, self.ref, mine) != lesson.examples:
                self.cancel()
                return {"stale": True, "reply": "Those words have changed. Ask me again."}
        current = read(lesson.definition, self.ref, mine, teaching=True)
        if (current.get("steps") != lesson.steps or
                lesson_revisions(lesson.form, current["used"]) != lesson.revisions or
                request_context(pending, self.ref, mine) != lesson.context):
            self.question = replace(pending, lesson=None)
            if "steps" not in current:
                return self.question.ask("Those words have changed. What should I do now?")
            revised = self.teach(lesson.original)
            if revised.get("confirm"):
                return self.question.review("Those words have changed. ")
            return revised
        with WORLD.batch():
            if pending.memory:
                if problem := self._check_memory(mine, pending.memory):
                    return problem
                if self.question.interrupted_by != pending.interrupted_by:
                    return self.teach(lesson.original)

            def reads_back(new):
                if lesson.examples:
                    for shade in LICHEN:
                        test = read(f"{shade} {tail}", self.ref, mine)
                        expected = lesson.form if shade == color else f"{shade} {tail} at {{P}}"
                        if (test.get("steps") != mist_steps(shade, mine) or not test.get("phrase")
                                or test["phrase"]["form"] != expected):
                            return False
                got = read(heard(plain(asked, mine)), self.ref, mine)
                return got.get("steps") == lesson.steps and got["used"][:1] == [new]

            if not SPARK.confirm(lesson.form, lesson.body, self.ref, verify=reads_back):
                self.question = None
                return {"name_needed": True, "reply": "I couldn't read those words back. What else could we call it?"}
            bloom = chronicle.remember(WORLD, mine, lesson.form, plain(asked, mine), describe(lesson.steps),
                                       lesson.examples or lesson.revisions, map_mark(mine), self.agent)
        if pending.memory or not try_now:
            self.question = None
            self.about = plain(asked, mine)
            return {"learned": True, "sprig": bloom, "reply": f"I’ll remember “{self.about}” wherever I grow."}
        reply = self.say(request, "confirmation", learned=lesson.form, reviewed_fuel=lesson.trial_fuel,
                         reviewed_steps=lesson.trial_steps)
        return {**reply, "learned": True, "sprig": bloom, "reply": "I’ll remember. " + reply["reply"]}

    def listen(self):
        """Describe the clearing without choosing words for the visitor."""
        pending = last(self.ref)
        if pending and pending["status"] in ("open", "building"):
            return {"reply": "I’m still working on your last request.", "cue": "pause"}
        mine = WORLD.of(self.ref)
        return {"reply": whisper(mine), "cue": "observe"}
