"""Clearing rules and journaled storage for one forest."""
import copy, hashlib, json, math, os, threading, time, unicodedata
from pathlib import Path
from contextlib import contextmanager

# name and what you see
TERRAIN = {
    "pines": ("pine clearing", "The old pines are still."),
    "birch": ("birch clearing", "Pale birches lean in to listen."),
    "meadow": ("meadow", "The stars come low over the meadow."),
    "river": ("river clearing", "The river runs cold and loud."),
    "barn": ("old barn", "Moonlight slips through the boards."),
    "ridge": ("ridge", "Bare rock. The whole forest below us."),
}
WILD = {"brush": "Dry brush rustles underfoot.", "branches": "Low branches drip resin.", "hay": "Last year’s hay fills half the barn."}
CAUGHT = {"brush": "The dry brush went up.", "branches": "The resin in those low branches went up.", "hay": "The hay went up."}
FURTHER_IN = {"pines": (1, "branches"), "barn": (2, "hay")}  # what else grows there, from which stretch of the forest on
ORDER = list(TERRAIN)
# Renewable gifts. The recipient alone changes, using the ordinary draft and undo path.
SEASON = 6 * 3600
# offer, desired gift, local purpose, lasting physical benefit
ECOLOGY = {
    "pines": ("timber", "flowers", "mark an open path through the brush", "flowers"),
    "river": ("water", "kindling", "stock dry wood by the river", "log pile"),
    "meadow": ("flowers", "supplies", "pitch a shelter in the open", "tent"),
    "ridge": ("stone", "timber", "store fuel for the cold", "log pile"),
    "barn": ("supplies", "water", "dampen the ground around the barn", "stones"),
    "birch": ("kindling", "stone", "build a sturdy seat", "bench"),
}


def ecology(c, now=None):
    offer, need, purpose, _ = ECOLOGY[c["terrain"]]
    season = int((time.time() if now is None else now) // SEASON)
    gift = c.get("delivery", {})
    source = gift.get("source") if gift.get("season") == season else None
    if source:
        request = f"{source} supplied {need} this season."
    elif need == "flowers":
        request = "Bring flowers from a meadow this season to mark the path."
    else:
        request = f"Bring {need} to {purpose}."
    line = f"We have {offer}. {request}"
    return dict(offer=offer, need=need, purpose=purpose, supplied_by=source, renews=(season+1)*SEASON, line=line)
FURTHER = ["far", "little", "high", "low", "quiet"]  # each new stretch of forest names its clearings with the next of these
COLUMNS = 2
BUILT = {"fire pit", "tent", "rug", "hammock", "bunting", "log pile", "stones", "bench", "lantern", "kettle", "flowers", "sign"}


def unsettled(n):
    """The forest's nth clearing, before anyone settles it. Six terrains make a stretch; the forest never ends."""
    terrain, stretch, words = ORDER[n % len(ORDER)], n // len(ORDER), []
    further, more = FURTHER_IN.get(terrain, (0, None)); things = ([more] if more and stretch >= further else []) + ["brush"]
    while stretch: stretch, word = divmod(stretch - 1, len(FURTHER)); words.append(FURTHER[word])
    return {"name": " ".join([*words, TERRAIN[terrain][0]]), "terrain": terrain, "at": [n // COLUMNS, n % COLUMNS],
            "things": things}


PILE = 3
BLAZING_SECONDS = 120
COLD_SECONDS = 1020  # an untended fire goes cold this long after it was last fed
FIRE_TEXT = {"blazing": "Flames leap above the logs.", "burning": "The fire burns steadily.",
             "embers": "Only glowing embers remain.", "cold": "The ashes are cold."}


def fire(clearing, now=None):
    """The clock runs while everyone is away. No background updates or per-player timers."""
    if "fire pit" not in clearing["things"]: return None
    age = (time.time() if now is None else now) - clearing.get("fed", clearing.get("since", 0))
    if age < BLAZING_SECONDS: return "blazing"
    if age < 420: return "burning"
    if age < COLD_SECONDS: return "embers"
    return "cold"


def lit(clearing, now=None): return fire(clearing, now) in ("blazing", "burning", "embers")


def logs(clearing):
    return clearing.get("logs", PILE) if "log pile" in clearing["things"] else 0


SKY = {"mist": "Mist curls between the trees.", "aurora": "An aurora ripples overhead."}
BUILDABLE = BUILT | SKY.keys()
LICHEN = ("green", "silver", "copper")
# Keep the existing issue snapshot keys for undo across saved games.
MUTABLE = ("fed", "logs", "tended", "lichen", "sign", "delivery", *SKY)

def snapshot(clearing): return {k: clearing[k] for k in MUTABLE if k in clearing}


class Change:
    """Net effects of a turn. Object order, metadata and implicit defaults carry no credit."""

    def __init__(self, before, after):
        old, new = before["things"], after["things"]
        self.removed = [item for item in old if item not in new]
        self.added = [item for item in new if item not in old]
        self.sign_changed = before.get("sign") != after.get("sign")
        self.sign = after.get("sign") if self.sign_changed else None
        self.delivery = after.get("delivery") if before.get("delivery") != after.get("delivery") else None
        self.sky = {key: bool(after.get(key)) for key in SKY
                    if bool(before.get(key)) != bool(after.get(key))}
        old_color, color = before.get("lichen", "green"), after.get("lichen", "green")
        self.lichen = color if color != old_color else None
        self.logs = logs(after) - logs(before)
        self.fed = after.get("tended", 0) > before.get("tended", 0)
        # Fire times only move forward when a fire is lit and backward when it is put out.
        kept = "fire pit" in old and "fire pit" in new and not self.fed and "fed" in after
        prior = before.get("fed", before.get("since"))
        self.rekindled = kept and after["fed"] != before.get("fed") and (prior is None or after["fed"] > prior)
        self.doused = kept and prior is not None and after["fed"] < prior

    @classmethod
    def recorded(cls, issue):
        return cls(dict(issue.get("hearth_before", {}), things=issue.get("before", [])),
                   dict(issue.get("hearth_after", {}), things=issue.get("after", [])))

    def __bool__(self):
        return any((self.removed, self.added, self.delivery, self.sign_changed, self.sky, self.lichen, self.logs, self.fed, self.rekindled, self.doused))


class CannotTend(Exception):
    """A missing log or flame leaves the whole draft untouched."""


def tend(clearing, step, now):
    """Apply a spirit, sky or hearth action. Return False for ordinary building steps."""
    things = clearing["things"]
    tool, item = step["tool"], step["thing"]
    if tool == "supply":
        local = ecology(clearing, now)
        if item != local["need"] or now >= step["until"]:
            raise CannotTend("The season has changed. Check what we need again.")
        if local["supplied_by"]:
            raise CannotTend("Someone already brought that this season.")
        clearing["delivery"] = dict(source=step["source"], resource=item, season=int(now // SEASON))
        if clearing["terrain"] in ("pines", "barn"):
            things[:] = [t for t in things if t not in WILD]
        benefit = ECOLOGY[clearing["terrain"]][3]
        if benefit == "log pile":
            tend(clearing, {"tool":"build", "thing":benefit}, now)
        elif benefit not in things:
            things.append(benefit)
        return True
    if item == "sign":
        if step.get("if_blank") and "sign" in things:
            raise CannotTend("There’s already a sign here.")
        if tool == "clear":
            clearing.pop("sign", None)
        elif tool == "build" and "sign" in step:
            clearing["sign"] = step["sign"]
        # The ordinary build/clear step handles the board itself.
        return False
    if tool == "tint":
        if item not in LICHEN: raise ValueError("Unknown lichen color")
        if item == "green": clearing.pop("lichen", None)
        else: clearing["lichen"] = item
        return True
    if tool == "douse":
        if item != "fire": raise CannotTend("I can only put out a fire.")
        # A cold or missing fire is already out. The pit, wood and belongings stay.
        if lit(clearing, now): clearing["fed"] = now - COLD_SECONDS
        return True
    if tool == "forage":
        if item not in WILD: raise CannotTend("I can only gather wild growth.")
        # Wild growth becomes one log for the pile, never more than a full pile.
        if item in things:
            things.remove(item)
            if "log pile" not in things:
                things.append("log pile")
                clearing["logs"] = 1
            else:
                clearing["logs"] = min(PILE, logs(clearing) + 1)
        return True
    if item in SKY and tool in ("build", "clear"):
        if tool == "build": clearing[item] = True
        else: clearing.pop(item, None)
        return True
    if tool == "feed":
        if fire(clearing, now) in (None, "cold"):
            raise CannotTend("There's no fire to feed. Light one first.")
        left = logs(clearing)
        if not left: raise CannotTend("We're out of logs. I'll need some wood first.")
        if left == 1:
            things.remove("log pile")
            clearing.pop("logs", None)
        else: clearing["logs"] = left - 1
        clearing["fed"] = now
        clearing["tended"] = clearing.get("tended", 0) + 1
    elif item in ("log pile", "fire pit"):
        if tool == "clear":
            if item in things: things.remove(item)
            clearing.pop("logs" if item == "log pile" else "fed", None)
        else:
            if item == "log pile": clearing["logs"] = PILE
            elif fire(clearing, now) in (None, "cold"): clearing["fed"] = now
            if item not in things: things.append(item)
    else: return False
    return True

def catches(things): return [t for t in things if t in WILD]

def fire_hazards(clearing, now):
    """Wild growth a lit fire would catch after all steps have resolved."""
    return catches(clearing["things"]) if lit(clearing, now) else []

def sign_line(sign):
    return f'The sign points to {sign["to"]}.' if "to" in sign else "Someone left a sign."


def look(clearing):
    """What you see there: the place, then what is wild in it."""
    lines = [TERRAIN[clearing["terrain"]][1], *(WILD[t] for t in catches(clearing["things"])), *(line for key, line in SKY.items() if clearing.get(key))]
    if "lichen" in clearing: lines.append(f'The spirit wears {clearing["lichen"]}.')
    if "sign" in clearing: lines.append(sign_line(clearing["sign"]))
    return " ".join(lines)


def filename(name): return f"{name.replace(' ', '-')}.json"


def location(record):
    """Describe a place using the title it had when the event happened."""
    return f'at {record["title"]}' if record.get("title") else f'in the {record["clearing"]}'


def place_name(text):
    return unicodedata.normalize("NFC", " ".join(text.split()))


BOARD_LIMIT = 28


def valid_title(text):
    title = place_name(text)
    if not 1 <= len(title) <= BOARD_LIMIT or not any(c.isalnum() for c in title):
        raise ValueError(f"Choose a name with a letter or number, up to {BOARD_LIMIT} characters.")
    if any(unicodedata.category(c)[0] == "C" or c in "<>" for c in title):
        raise ValueError("Try a name without hidden characters or angle brackets.")
    return title


def valid_sign(sign, *, unchanged=False):
    if not isinstance(sign, dict) or set(sign) not in ({"to"}, {"text"}): return False
    text = next(iter(sign.values()))
    if not isinstance(text, str) or not text or place_name(text) != text: return False
    if "to" in sign:
        try: return valid_title(text) == text
        except ValueError: return False
    # Preserve earlier inscriptions when an unrelated action changes the clearing.
    limit = 120 if unchanged else BOARD_LIMIT
    return len(text) <= limit and not any(unicodedata.category(c)[0] == "C" or c in "<>" for c in text)


def map_mark(c):
    """Remember this name at this settlement. A namesake in a new forest is another place."""
    identity = [c["name"], c.get("since"), c["ref"].casefold()]
    if "generation" in c: identity.append(c["generation"])
    return hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:24]


def names(c):
    return (c["title"], *c.get("aliases", ()))


def check(old, new):
    """Validate the draft and preserve the identity of the clearing."""
    if not isinstance(new, dict): return ["invalid clearing"]
    problems = [f"{k} changed" for k in sorted(set(new) | set(old)) if k not in ("things", *MUTABLE) and (k not in new or k not in old or new[k] != old[k])]
    for key in SKY:
        if key in new and new[key] is not True: problems.append(f"invalid {key}")
    if "lichen" in new and new["lichen"] not in LICHEN: problems.append("invalid lichen color")
    things = new.get("things")
    if not isinstance(things, list): return problems + ["things is not a list"]
    if any(t in WILD and t not in old["things"] for t in things if isinstance(t, str)):
        problems.append("cannot add wild growth")
    if "sign" in new and ("sign" not in things or not valid_sign(new["sign"], unchanged=new["sign"] == old.get("sign"))):
        problems.append("invalid sign")
    if "delivery" in new:
        gift = new["delivery"]
        if not (isinstance(gift, dict) and set(gift) == {"source","resource","season"}
                and type(gift["season"]) is int and gift["season"] >= 0
                and gift["resource"] == ECOLOGY[old["terrain"]][1]
                and valid_sign({"to": gift["source"]})):
            problems.append("invalid delivery")
    if "logs" in new and ("log pile" not in things or type(new["logs"]) is not int or not 1 <= new["logs"] <= PILE):
        problems.append("invalid log pile")
    if "tended" in new and (type(new["tended"]) is not int or new["tended"] < 0):
        problems.append("invalid tending count")
    if "fed" in new and ("fire pit" not in things or type(new["fed"]) not in (float, int) or not math.isfinite(new["fed"])):
        problems.append("invalid fire time")
    return problems + [f"unknown thing {t!r}" for t in things if not isinstance(t, str) or t not in {*BUILT, *WILD}]


def claim_save(root):
    """One writer, whether serving visitors or performing offline maintenance."""
    import fcntl
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise RuntimeError("Cannot lock the save. Stop the server and other writers first.") from None
    return fd


class World:
    def __init__(self, root: Path):
        self.root, self.lock = root, threading.RLock()
        (root / "clearings").mkdir(parents=True, exist_ok=True)
        self.journal = root / "pending.json"
        self._writes = None
        self.failed = False
        if self.journal.exists():
            self._finish(json.loads(self.journal.read_text()))
        self._map = None
        history = root / "lessons.json"
        self.lessons = json.loads(history.read_text()) if history.exists() else []
        self.held = {c["name"]: c for c in (json.loads(p.read_text()) for p in (root / "clearings").glob("*.json"))}  # the files, in memory
        self.issues = json.loads((root / "issues.json").read_text()) if (root / "issues.json").exists() else []

        # No worker survives a restart. Never replay actions (including legacy
        # saves whose clearing may already have changed before a crash).
        interrupted = [i for i in self.issues if i.get("status") in ("open", "building")]
        for issue in interrupted:
            issue.update(status="refused", interrupted=True,
                         line="I lost my place. Check the clearing before asking again.")
        if interrupted: self.save()

    @staticmethod
    def _replace(path, value):
        new = path.with_suffix(".new")
        with new.open("w") as stream:
            stream.write(json.dumps(value, separators=(",", ":")))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(new, path)

    def _finish(self, writes):
        """Idempotent installation of complete files. A null entry removes a regrown clearing."""
        for name, value in writes.items():
            path = self.root / name
            if path.parent != self.root and path.parent != self.root / "clearings":
                raise ValueError("Unknown save location")
            if value is None:
                path.unlink(missing_ok=True)
            else:
                self._replace(path, value)
        self.journal.unlink()

    @contextmanager
    def batch(self):
        """Serialize local changes. Persist the full decision before installing any of it."""
        with self.lock:
            if self.failed: raise RuntimeError("Save interrupted. Restart before continuing.")
            if self._writes is not None:
                yield
                return
            self._writes = {}
            try:
                yield
                if self._writes:
                    self._replace(self.journal, self._writes)
                    self._finish(self._writes)
            except BaseException:
                # In-memory state may be ahead of disk. Keep the journal intact.
                self.failed = True
                raise
            finally:
                self._writes = None

    def put(self, path, value):
        with self.lock:
            if self.failed: raise RuntimeError("Save interrupted. Restart before continuing.")
            if self._writes is None:
                self._replace(path, value)
            else:
                self._writes[str(path.relative_to(self.root))] = value

    def keep(self, *clearings):
        with self.lock:
            self._map = None
            for c in clearings: self.put(self.root / "clearings" / filename(c["name"]), c); self.held[c["name"]] = copy.deepcopy(c)

    def map_places(self):
        """Shared read-only geography. Polls copy just the places they display."""
        with self.lock:
            if self._map is None:
                self._map = self.clearings()
                for c in self._map:
                    c["mark"] = map_mark(c)
            return self._map

    def clearings(self):
        with self.lock:
            places = sorted(copy.deepcopy(list(self.held.values())), key=lambda c: c["at"])
        # Read old forests without rewriting saves or publishing former account names.
        taken = {n.casefold() for c in places if c.get("title") for n in names(c)}
        for c in places:
            c.pop("owner", None)
            c.pop("agent", None)
            if not c.get("title"):
                title = c["name"].title()[:BOARD_LIMIT]
                number = 1
                while title.casefold() in taken:
                    number += 1
                    suffix = f" {number}"
                    title = c["name"].title()[:BOARD_LIMIT-len(suffix)] + suffix
                c["title"] = title
                taken.add(title.casefold())
            c.setdefault("ref", c["title"])
        return places

    def of(self, ref):
        return next((c for c in self.clearings() if c["ref"] == ref), None)

    def find(self, title):
        wanted = place_name(title).casefold()
        return next((c for c in self.clearings() if any(n.casefold() == wanted for n in names(c))), None)

    def named(self, name): return next(c for c in self.clearings() if c["name"] == name)

    def free(self):
        """The unsettled clearings of the newest stretch, or of the next one when that is full."""
        with self.lock: n = len(self.held)
        end = (n // len(ORDER) + 1) * len(ORDER)
        return [unsettled(i) for i in range(n, end)]

    def join(self, title):
        """Open a shared place by name. Concurrent creation converges on one clearing."""
        title = valid_title(title)
        with self.batch():
            existing = self.find(title)
            if existing: return existing
            clearing = {**self.free()[0], "ref": title, "title": title, "since": time.time(),
                        "generation": sum(bool(i.get("regrown")) for i in self.issues)}
            self.keep(clearing)
            return clearing

    def name_clearing(self, ref, text):
        """A new name keeps earlier paths open and leaves past events intact."""
        title = valid_title(text)
        with self.lock:
            here = self.of(ref)
            if not here or self.over(): raise ValueError("Find a clearing first.")
            if here["title"] == title: return title
            other = self.find(title)
            if other and other["ref"] != ref:
                raise ValueError("That name leads to another clearing. Try another name.")
            with self.batch():
                here["aliases"] = [n for n in names(here) if n.casefold() != title.casefold()]
                here["title"] = title
                # A legacy file may still have old metadata. Only add the public place fields.
                self.keep({**self.held[here["name"]], **here})
            return title

    def current(self):
        """This forest's issues: those since the last one was lost and another begun."""
        with self.lock:
            for index in range(len(self.issues) - 1, -1, -1):
                if self.issues[index].get("regrown"):
                    return self.issues[index + 1:]
            return self.issues.copy()

    def over(self):
        """The issue whose fire took the whole forest, until another is begun."""
        return next((i for i in self.current() if i.get("stood") is not None), None)

    def regrow(self):
        """Another forest in place of the lost one: nobody has settled it."""
        with self.batch():
            self._map = None
            names = list(self.held); self.update(self.issues[-1], regrown=True); self.held.clear()
            for n in names: self.put(self.root / "clearings" / filename(n), None)

    def add_issue(self, issue):
        with self.lock:
            issue["id"] = len(self.issues) + 1
            # Never expose a pending action that could not be queued durably.
            self.put(self.root / "issues.json", [*self.issues, issue])
            self.issues.append(issue)
            return issue

    def update(self, issue, **fields):
        with self.batch():
            issue.update(fields)
            self.save()

    def save(self): self.put(self.root / "issues.json", self.issues)

    def build(self, issue, apply, finish=None):
        """Resolve one isolated draft. Install it only if its starting state still holds."""
        name = issue["clearing"]
        with self.lock:
            before = copy.deepcopy(self.held[name])
            # Both open and building become interrupted on restart.
            issue["status"] = "building"
        built = apply(issue, copy.deepcopy(before))
        problems = check(before, built)
        if problems: return problems
        with self.batch():
            if self.held.get(name) != before:
                return ["the clearing changed during the build"]
            if built != before:
                self.keep(built)
            issue.update(status="merged", before=before["things"], after=built["things"],
                         hearth_before=snapshot(before), hearth_after=snapshot(built))
            now = time.time()
            if fuel := fire_hazards(built, now):
                every = self.clearings()
                issue.update(caught=CAUGHT[fuel[0]], stood=now - every[0]["since"],
                             places=len(every), fires=sum(lit(c, now) for c in every))

            if finish: finish(issue, before, built)
            self.save()
        return []

    def undo(self, issue):
        """Put the issue's clearing back as it was before the build, unless something has changed it since."""
        with self.batch():
            here = self.named(issue["clearing"])
            old, new = issue.get("hearth_before", {}), issue.get("hearth_after", {})
            if here["things"] != issue["after"] or snapshot(here) != new:
                return False
            if Change.recorded(issue):
                for k in MUTABLE: here.pop(k, None)
                here.update(old, things=issue["before"])
                self.keep(here)
            self.update(issue, status="undone", line="That change was taken back.")
            return True
