"""Preview and apply the same rules to a single clearing."""
import time
from world import BUILDABLE, SKY, CannotTend, Change, fire, fire_hazards, lit, logs, tend


def _perform(clearing, steps, now, effects):
    for step in steps:
        if step["tool"] == "build" and step["thing"] not in BUILDABLE:
            raise CannotTend("I can’t build that here.")
        if effects is not None:
            prior = {**clearing, "things": clearing["things"].copy()}
        if not tend(clearing, step, now):
            here = step["thing"] in clearing["things"]
            if step["tool"] == "build" and not here: clearing["things"].append(step["thing"])
            if step["tool"] == "clear" and here: clearing["things"].remove(step["thing"])
        if effects is not None:
            effects.append(bool(Change(prior, clearing)))


def _draft(before, steps, now, segments, effects=None):
    """Apply the plan once. Keep a named clause intact when any of it changed the draft."""
    clearing = {**before, "things": before["things"].copy()}
    performed = []
    start = 0
    for count, words in segments:
        previous = {**clearing, "things": clearing["things"].copy()}
        _perform(clearing, steps[start:start + count], now, effects)
        if Change(previous, clearing):
            performed.append(words)
        start += count
    _perform(clearing, steps[start:], now, effects)
    # Replacing a lit pit in one request cannot refresh it for free.
    # Putting a fire out is never undone here: only a fresher fire time is refused.
    if ("fire pit" in clearing["things"] and lit(before, now)
            and clearing.get("tended") == before.get("tended")
            and clearing.get("fed", 0) > before.get("fed", before.get("since", 0))):
        if "fed" in before:
            clearing["fed"] = before["fed"]
        else:
            clearing.pop("fed", None)
    if not Change(before, clearing):
        return {**before, "things": before["things"].copy()}, []
    return clearing, performed


def resolve(before, steps, now):
    """Preview the same draft without recording a demonstration."""
    return _draft(before, steps, now, ())[0]


def hearth(clearing, now):
    """The fire and supplies the player saw when the spirit offered help."""
    return [clearing.get("since"), fire(clearing, now), clearing.get("fed"), logs(clearing),
            clearing.get("tended", 0)]


def apply(issue, before):
    now = time.time()
    if "hearth" in issue and issue["hearth"] != hearth(before, now):
        raise CannotTend("The fire has changed. Ask me again.")
    # Only a direct cast can be credited. Never save the draft or sign contents.
    effects = None
    if issue.get("spoken"):
        effects = []
        issue["scene"] = dict(terrain=before["terrain"], fire=fire(before, now),
                              logs=logs(before), things=before["things"].copy(),
                              lichen=before.get("lichen", "green"), sky=[k for k in SKY if before.get(k)])
    try:
        after, performed = _draft(before, issue["steps"], now, issue.pop("segments", ()), effects)
    except CannotTend:
        if effects is not None:
            issue["blocked_step"] = len(effects) + 1
        raise
    # Another turn can land between review and execution. Check the whole
    # draft before recording effects, even for a newly taught first trial.
    reviewed = issue.pop("reviewed_fuel", None)
    if reviewed is not None and fire_hazards(after, now) != reviewed:
        raise CannotTend("The clearing changed. Ask me again before we light the fire.")
    if effects is not None:
        issue["step_changes"] = effects
    if performed: issue["performed"] = performed
    return after
