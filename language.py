"""English phrasing for Spark Forest.

Normalize a request for the grammar, then describe its resolved steps in player
language. These rules know the vocabulary but never look up or teach a phrase.
"""

import re
from typing import NamedTuple

from world import BUILDABLE, BUILT, ECOLOGY, FIRE_TEXT, FURTHER, LICHEN, SKY, TERRAIN, WILD, ecology, fire, place_name


class Command(NamedTuple):
    kind: str
    subject: str = ""
    detail: str = ""

    @property
    def label(self):
        """The alternative to a learned meaning in an older save."""
        if self.kind == "supply":
            return f"Bring {self.detail}"
        if self.kind in ("message", "point"):
            return "Write sign"
        if self.kind == "rename":
            return "Rename clearing"
        if self.kind == "all":
            return "Trace expression"
        return "Ask the spirit"


RESOURCES = {offer for offer, *_ in ECOLOGY.values()}
QUESTIONS = (
    ("parts", r"what (?:other )?(?:expressions|words|phrases|spells) does (.+?) use"),
    ("woven", r"what (?:other )?(?:expressions|phrases|spells) use (.+)"),
    ("remember", r"do you remember (.+)"),
    ("last", r"what happened (?:the )?last time (?:someone|we|i|you) (?:said|used|cast) (.+)"),
    ("last", r"what happened (?:the )?last time (.+?) was (?:said|used|cast)"),
    ("origin", r"where was (.+?) (?:invented|first taught)"),
    ("places", r"where (?:has|was) (.+?) (?:been )?(?:used successfully|used|worked)"),
    ("history", r"how has the meaning of (.+?) changed"),
    ("history", r"how has (.+?)(?:['’]s meaning)? changed"),
    ("all", r"trace (.+)"),
    ("meaning", r"what (?:does|do) (.+?) (?:mean|do)"),
    ("teacher", r"who taught you (.+?)"),
)


def command(text):
    """Recognize a whole command before applying aliases or splitting clauses.

    Naming and speaking use the same rules. Preserve literal sign text and
    clearing names, including punctuation that can be part of either.
    """
    text = place_name(text)
    sign = re.fullmatch(
        r"(?:leave|put up|make|build|write) (?:a |the )?sign (pointing to|saying)(?: (.*))?", text, re.I
    )
    if sign:
        return Command("point" if sign[1].lower() == "pointing to" else "message", sign[2] or "")
    supply = re.fullmatch(r"bring (\w+) from (.+)", text, re.I)
    if supply and supply[1].lower() in RESOURCES:
        return Command("supply", supply[2], supply[1].lower())
    text = text.strip(" .!?")
    naming = re.fullmatch(r"(?:call|name|rename) (?:this|my|our) (?:place|clearing)(?: (.+))?", text, re.I)
    if naming:
        return Command("rename", (naming[1] or "").strip(' “”.!?"'))
    spell = re.fullmatch(
        r"(?:(?:(?:let['’]s|i['’]ll|we['’]ll) )?(?:call|name) (?:that|it|this)|remember (?:that|it|this) as) (.+)",
        text, re.I,
    )
    if spell:
        return Command("spell", spell[1].strip(' “”.!?"'))
    if text.lower() in ("what do we need", "what does this clearing need"):
        return Command("needs")
    if re.fullmatch(
        r"(?:what (?:(?:has )?changed|is new)|what['’]s (?:changed|new)|anything new|has anything changed)"
        r"(?: here| in (?:this|the|our) clearing)?"
        r"(?: while (?:i was|we were) (?:away|gone)| since (?:my|our) last visit|"
        r" since (?:i|we) (?:left|last visited)| since i was last here| since last time)?",
        text, re.I,
    ):
        return Command("changes")
    # Visitors name what they're looking at: "...to build the bench", "What words built it?"
    # The answer names the remembered change, so the object only has to be heard.
    if re.fullmatch(r"(?:(?:what|which) (?:words|spell)(?: did they (?:use|say|cast))?|"
                    r"what did they (?:say|cast)|what were the words)"
                    r"(?: (?:to|for|on|in|about|with|when|here|there)\b.*)?|"
                    r"(?:what|which) (?:words|spell) (?:made|built|planted|brought|lit|hung|put|pitched|laid|"
                    r"added|grew|changed|cast) .+", text, re.I):
        return Command("arrival")
    if text.lower() in ("what happened last time", "what happened the last time"):
        return Command("last", "that")
    if text.lower() == "why did you do that":
        return Command("why", "that")
    for topic, pattern in QUESTIONS:
        question = re.fullmatch(pattern, text, re.I)
        if question:
            return Command(topic, question[1].strip(" “ ”\"‘’'"))
    lesson = re.fullmatch(r"(.+?) means (.+)", text, re.I)
    if lesson:
        return Command("define", lesson[1].strip(' “”"'), lesson[2])
    return None


DETERMINER = re.compile(r"^(a|an|the|some) ")
HOW = {
    "fire pit": "build a fire pit",
    "stones": "put stones round the fire",
    "bench": "build a bench",
    "lantern": "hang a lantern",
    "tent": "pitch a tent",
    "rug": "lay a rug",
    "hammock": "hang a hammock",
    "bunting": "hang bunting",
    "log pile": "gather wood",
    "kettle": "hang a kettle",
    "flowers": "plant flowers",
    "sign": "put up a sign",
    "mist": "bring in the mist",
    "aurora": "call the aurora",
}
KNOWN = BUILDABLE | WILD.keys()
OBJECT_PREFIX = r"(?:(?:me|us) )?((?:an?|the) )?"
THING = "(" + "|".join(sorted(KNOWN)) + r")\b"
FLOWER_QUESTION = re.compile(
    r"(?:what about|tell me about|why) (?:the |these |our )?flowers|what are (?:the |these )?flowers for|"
    r"(?:why )?(?:do we|does this clearing|does the map(?: say we)?) (?:still )?(?:need|ask for) (?:more )?flowers"
    r"(?: (?:if|when) we (?:already )?have (?:them|some|flowers)(?: here)?)?|"
    r"why (?:is the map (?:still )?asking for flowers|are flowers (?:still )?needed)|"
    r"why (?:don't|won't) (?:these|our|the) flowers(?: here)? count|"
    r"don't we (?:already )?have flowers"
)
# Apply aliases in order, before adding the location or splitting a request.
HEARD = [
    (re.compile(said, re.I), meant)
    for said, meant in (
        (r"^(please|can you|could you), *", r"\1 "),
        (r"\b(?:bring in (?:the )?mist|make it misty)\b", "build the mist"),
        (r"\bcall (?:the )?(?:aurora|northern lights)\b", "build the aurora"),
        (
            r"\b(?:gather|collect|fetch|chop|stack) (?:up )?(?:some |more |the )?(?:logs|wood|firewood)\b(?! pile)",
            "build a log pile",
        ),
        (
            r"\b(?:add|put|throw) (?:a|one|another|the) log\b(?! pile)(?: (?:on|onto|to) (?:the |my )?fire\b)?",
            "add a log",
        ),
        (r"\b(?:relight|rekindle) (?:the |my )?fire\b", "build a fire pit"),
        (
            r"\b(?:put out|douse|extinguish|smother|snuff out) (?:the |my |our )?(?:camp ?)?fire\b(?! pit)"
            r"|\bput (?:the |my |our )?(?:camp ?)?fire out\b",
            "douse the fire",
        ),
        (
            r"\b(?:gather|collect|rake) (?:up )?(?:(?:the|some|all the|that|this|my) )?(?:dry )?(brush|branches|hay)\b",
            r"gather the \1",
        ),
        (r"\bcosy\b", "cozy"),
        (
            r"\b(?:a )?(?:(?:ring|circle|row|pile) of (?:stones|rocks)|stone (?:ring|circle)|rocks)\b",
            "stones",
        ),
        (r"\b(?:pile|stack) of (?:logs|wood)\b|\bwood ?pile\b", "log pile"),
        (r"\bsomewhere to sit\b", "a bench"),
        (r"\b(?:seat|place to sit)\b", "bench"),
        (r"\bfirepit\b", "fire pit"),
        (
            r"\b(?:(?:low|dry|tall|old|dead|resin|resinous|overhanging),? )+(branches|brush|grass|hay|leaves|wood)\b",
            r"\1",
        ),
        (r"\bresin\b", "branches"),
        (r"\ball (?:of )?(?=(?:the|my|that|this)\b)", ""),
        (
            r" (?:from|in|on|round|around) (?:(?:the|my) )?(?:(?:middle|cent(?:er|re)) of )?(?:my clearing|the clearing|the middle|the ground)\b| in a (?:ring|circle)\b",
            "",
        ),
        (r"\b(?:(?:small |little |big )?camp|(?:small|little|big) )fire\b(?! pit)", "fire"),
        (r"\b(build|make) a fire\b(?! pit)", r"\1 a fire pit"),
        (rf"\b(?:small|little|big) {THING}", r"\1"),
        # A cleanup target can be brush. A name like "turning leaves" stays intact.
        (
            r"\b((?:clear|remove|cut|take|pull|get rid of) (?:away |out |down |back )?"
            r"(?:(?:the|my|some|these|those) )?)(?:grass|undergrowth|brushwood|leaves|weeds|bushes)\b",
            r"\1brush",
        ),
        (r"\bclear (?:the |my )?(?:ground|area|clearing)\b", "clear the brush"),
        (rf"\b(?:some|those|these|more) {THING}", r"\1"),
        (
            rf"\b(?:make|add|place|set up|put up|put down|hang up|hang|lay|pitch|stack|plant|throw) {OBJECT_PREFIX}{THING}",
            r"build \1\2",
        ),
        (rf"\b(?:take|clear|cut|pull) {OBJECT_PREFIX}{THING} (?:away|out|down|back|up)\b", r"clear \1\2"),
        (
            rf"\b(?:clear away|clear out|cut down|cut back|cut|get rid of|take away|take down) {OBJECT_PREFIX}{THING}",
            r"clear \1\2",
        ),
        (rf"\bwith {OBJECT_PREFIX}{THING}", r"and \1\2"),
        (rf"\b{THING} (?:a?round|to build) (an? {THING})", r"\1 and \2"),
        (
            rf"\b{THING} (?:a?round|by|beside|next to|near|over|above|on|onto) (?:it\b|a place for a fire\b|(?:the|my) fire\b(?! pit)|(?:the|my) {THING})",
            r"\1",
        ),
        (rf"\b{THING} first\b", r"\1"),
    )
]


def told(text):
    """A clause as a person would say it."""
    return re.sub(rf"^(?:build|put) (?:(?:an?|the|some) )?{THING}$", lambda m: HOW.get(m[1], m[0]), text)


def heard(text):
    """Translate familiar variants such as “a ring of stones” to the shared vocabulary."""
    text = place_name(text)
    for said, meant in HEARD:
        text = said.sub(meant, text)
    return re.sub(r"  +", " ", text)


def _ordinary_clause(clause):
    line = clause.lower().strip(" .!?")
    return re.sub(r"^(?:(?:can|could) you[, ]+)?(?:please[, ]+)?", "", line)


def ordinary_action(clause, *, teaching=False):
    """Retry only complete, local requests the kernel didn't already understand."""
    line = _ordinary_clause(clause)
    # A visitor can still name a spell “light a fire”. An existing lesson
    # takes precedence when another visitor weaves it into a definition.
    if teaching and re.fullmatch(r"(?:light|start|kindle) (?:a|the|our|my) fire(?: here)?", line):
        return HOW["fire pit"]
    if re.fullmatch(r"build (?:the )?flowers (?:along|by|beside) (?:the )?(?:open )?path", line):
        return "build flowers"
    if re.fullmatch(
        r"(?:build a log pile in reserve|(?:gather|collect|stack|set aside) "
        r"(?:(?:some|spare|dry|extra) )*(?:firewood|wood|logs)(?: in reserve)?)"
        r"(?: for (?:the )?next visitors)?", line
    ):
        return "build a log pile"


def clarification(text, lost, preceding=0):
    """An unfinished list or an unfamiliar detail of a known task can be rephrased."""
    parts = split(text.lower().strip(" .!?"))
    detail = re.match(
        rf"^(?:build|clear|remove|put|add) (?:a |an |the )?(?:{THING}|log)\s+"
        r"|^(?:gather|collect|stack|set aside|plant|place|leave)\b.*\b(?:flowers|wood|firewood|logs)\b",
        _ordinary_clause(lost),
    )
    # Explicit lists split at once. "and" chains are read one clause at a time.
    long_list = len(parts) > 2 or preceding >= 2
    possible_name = preceding and bare_name(lost)
    if (long_list and not possible_name) or (detail and len(parts) > 1):
        return "I lost the thread. What shall we do first?"
    if detail:
        return "I’m not sure how to do that. Can you say it another way?"


def conversation(text, *, mine=None, observation=None, about=None):
    """Only for unresolved whole utterances. Explicit invention stays available."""
    line = place_name(text).casefold().strip(" .!?").replace("’", "'")
    if re.fullmatch(r"(?:hi|hello|hey|good (?:morning|evening))(?:,? (?:there|(?:little |forest |lichen )?spirit))?", line):
        return "Hello. I felt your footsteps through the moss."
    if line in ("thank you", "thanks", "thank you spirit", "thanks for your help"):
        return "I’m glad we had this little while together."
    if line in ("goodbye", "bye", "good night", "goodnight"):
        return "Goodnight. I’ll be here among the roots."
    if line in ("are you lonely", "do you get lonely"):
        return "Sometimes. The trees take a long time to answer."
    if line in ("who are you", "what are you", "what's your name"):
        return "I’m a lichen spirit. Wherever I grow, I remember the same words."
    if line in ("how are you", "how are you doing"):
        return "A little taller since the rain. How good to see you."
    if re.fullmatch(r"how (?:do|can) (?:i|we) (?:teach(?: you)?(?: a (?:new )?spell)?|"
                    r"(?:make|create|invent) a (?:new )?spell)", line):
        return "Whisper a name and what it means, like “dewbell means plant flowers”. Ideas can help you choose the steps."
    if re.fullmatch(r"how (?:do|can) (?:i|we) (?:build on|add to|adapt|weave) "
                    r"(?:(?:their|this|that|another|a) (?:spell|phrase)|(?:their|those) words)", line):
        # Give a whole lesson as the example. Quoting just the steps could invite a cast.
        if about and phrase_name(about) not in (None, "silverwing"):
            return (f"Give your spell a new name. You could say “silverwing means {about}, then wear silver”. "
                    f"If “{about}” changes, yours will follow.")
        return ("Give your spell a new name. Use their words as one step, then add your own. "
                "If their spell changes, yours will follow.")
    if re.fullmatch(r"(?:any |show me (?:some )?|give me (?:some )?)?ideas|"
                    r"what (?:can|shall|could|should) (?:we|i) do(?: here| next)?", line):
        return "Shall we call the aurora or plant flowers? Open Ideas to see what else we could do."
    if line in ("help", "what can you do", "what do you know", "how do i play"):
        return "Tell me what you’d like to change here, or open Ideas. If we like what happens, we can give it a name."
    if line in ("yes", "no", "okay", "ok", "great", "oh", "nice", "beautiful") or line.startswith("that's "):
        return "I’m listening."
    if mine:
        # An unanswered question can point to a familiar step without taking it.
        if re.fullmatch(r"(?:(?:can|could) you,? (?:please )?|how (?:do|can) (?:i|we) )"
                        r"(?:light|start|kindle) (?:a|the|our|my) fire(?: here| for (?:us|me))?", heard(line)):
            heat = fire(mine)
            if heat == "cold":
                return "The ashes are cold. You can ask me to relight the fire."
            if heat:
                return FIRE_TEXT[heat] + " Come closer."
            return "I can build a fire pit for us. You’ll find those words in Ideas."
        question = re.fullmatch(
            rf"(?:do we have|is there|are there|can you see) (?:a |an |any |the |some )?{THING}(?: here)?", line
        )
        sees_flowers = question and question[1] == "flowers" and "flowers" in mine["things"]
        if mine.get("terrain") == "pines" and (sees_flowers or FLOWER_QUESTION.fullmatch(line)):
            local = ecology(mine)
            if source := local["supplied_by"]:
                return f"{source} brought us flowers for the path this season."
            if "flowers" in mine["things"]:
                return "These flowers grow here. Each season, the path asks for flowers brought from a meadow."
            return local["line"]
        if question:
            item = question[1]
            present = item in mine["things"] or (item in SKY and mine.get(item))
            return f"Yes. I can see the {item} from here." if present else "I can’t see that here."
        if line in {"where am i", "where are we"}:
            return TERRAIN[mine["terrain"]][1]
    if observation and line in {"look", "look around", "what do you see", "what can you see",
                                 "what do you hear", "what's here", "what is here"}:
        return observation
    # An unresolved account of a visit is not a list of spell names.
    if re.match(r"^(?:last time|i remember|we remember|earlier today|yesterday)\b", line):
        return "I’m listening. What would you like to do here now?"
    if re.match(r"^(?:i|we)(?:'m|'re|'ve|'d|'ll| (?:am|are|was|were|have|had|feel|felt|think|thought|"
                r"wish|hope|wonder|love|like|miss|saw|heard|want|need))\b", line):
        return "I’m listening." + (" " + observation if observation else "")
    if re.match(r"^(?:i|we)\s", line) and re.search(r"[,.;]|\bthen\b", line):
        return "I couldn’t follow all of that. What shall we do first?"
    if re.match(r"^(?:who|what|where|why|when|how|is there|are you|do you|does this|can you|could you|can i|can we)\b", line) or text.rstrip().endswith("?"):
        return "I don’t know. I can tell you what I see here."
    return None


def bare_name(text):
    """Only guess a meaning for a single unfamiliar word, never part of a request."""
    word = place_name(text).lower().strip(" .!")
    if re.fullmatch(r"[^\W\d_]+(?:[-’'][^\W\d_]+)*", word) and len(word) <= 60:
        return word


def ordinary_word(name):
    return name in KNOWN or name in {"fire", "wood", "water", "log", "hearth", "forest", "spirit"}


def correction(text, steps):
    """Resolve 'just the mist' only when it points to one demonstrated action."""
    match = re.fullmatch(r"(?:just|only) (?:the )?(.+)", place_name(text).lower().strip(" .!"))
    if match:
        selected = [step for step in steps if step["thing"] == match[1]]
        if len(selected) == 1:
            return describe(selected)
    return text


def phrase_name(text):
    """An invention needs a short name distinct from a command or a question."""
    name = place_name(text).lower().strip(" .!?")
    if not name or len(name) > 60 or re.search(r"[{},;.?!]|\bthen\b", name):
        return None
    if command(name):
        return None
    return name


def definition(text, words):
    """Strip the optional introduction to a meaning, keeping the original text for editing."""
    intro = rf"^(?:{re.escape(words)} means|i mean|means?):? (?:to )?"
    return heard(re.sub(intro, "", text.lower())).strip(" .!?")


# A location is a grammatical ending. Settling the meadow must never change
# how we read "meadow song" (or settling the ridge, "bridge").
PLACE = re.compile(
    r"\b(?:at|in|from) (?:the )?(?:(?:"
    + "|".join(FURTHER)
    + r") )*(?:"
    + "|".join(kind for kind, _ in TERRAIN.values())
    + r")$"
)


def whole(text, mine):
    """Resolve local references and supply the open clearing when no place is named."""
    text = re.sub(r"[{}]", "", text.lower()).strip(" .!?")
    text = re.sub(r"^(please|can you|could you) |,? please$| (right )?here$", "", text)
    text = re.sub(
        rf"\b(clear|remove|gather) {THING}", r"\1 the \2", text
    )  # the kernel reads "clear the hay", not "clear hay"
    kind = TERRAIN[mine["terrain"]][0]  # in the far meadow, "the meadow" is yours
    text = re.sub(rf"\b(at|in|from) (?:my clearing|(?:my|the) {kind})$", rf"\1 the {mine['name']}", text)
    return text if PLACE.search(text) else f"{text} at the {mine['name']}"


def portable(text, mine):
    place = f"the {mine['name']}"
    return text.removesuffix(place) + "{P}" if text.endswith(" " + place) else text


def split(text):
    """Split one level of a compound request. Carry the preceding verb over to bare objects."""

    def alone(part):
        return DETERMINER.sub("", part.split(" and ")[0]) in KNOWN

    parts = [p for p in re.split(r"\s*(?:;|,|\.|\bthen\b)\s*(?:and |then )*", text) if p]
    if len(parts) == 1 and " and " in text:
        parts = text.split(" and ", 1)
    for n in range(1, len(parts)):
        if alone(parts[n]):
            said = re.findall(r"\b(?:build|put|clear|remove)\b", parts[n - 1]) or parts[n - 1].split(" ")[:1]
            parts[n] = f"{said[-1]} {parts[n]}"
    return parts


def pattern_prefix(form, first_step):
    """Generalize “make a cozy bench” only if the first step builds that very bench."""
    example = re.fullmatch(rf"((?:make|build) (?:a|an) [a-z]+(?:[- ][a-z]+)?) {THING} at {{P}}", form)
    if not example:
        return None
    prefix, item = example.groups()
    if item in BUILT and first_step in (f"build a {item} at {{P}}", f"build {item} at {{P}}"):
        return prefix
    return None


def color_family(words):
    """A known color followed by one player-chosen word."""
    color, _, tail = words.partition(" ")
    if color in LICHEN and tail.isalpha() and phrase_name(words) == words:
        return color, tail


def concrete(form, request):
    """Show which object fills the slot in this request."""
    if form.startswith("{C} "):
        words = heard(request).lower().strip(" .!?")
        for color in LICHEN:
            candidate = form.replace("{C}", color)
            if re.search(r"\b" + re.escape(candidate.removesuffix(" at {P}")) + r"\b", words):
                return candidate
        return form
    if "{X}" not in form:
        return form
    prefix = re.escape(form.split("{X}")[0])
    match = re.search(prefix + THING, heard(request).lower())
    return form.replace("{X}", match[1]) if match else form


def plain(form, mine):
    """Hide the implicit clearing and give unbound object slots a readable name."""
    return (
        form.removesuffix(f" at the {mine['name']}")
        .removesuffix(" at {P}")
        .replace("{X}", "something")
        .replace("{C}", "a color")
        .replace("{P}", "my clearing")
    )


def describe(steps, *, relight=False):
    def step_text(step):
        tool, item = step["tool"], step["thing"]
        if tool == "feed":
            return "add a log"
        if tool == "tint":
            return f"wear {item}"
        if tool == "douse":
            return "put out the fire"
        if tool == "forage":  # the kernel reserves "gather" for one of its own operations
            return f"gather the {item}"
        if tool == "build" and item == "fire pit" and relight:
            return "relight the fire"
        if tool == "build" and item in HOW:
            return HOW[item]
        return f"{tool} the {item}"

    return ", then ".join(map(step_text, steps))
