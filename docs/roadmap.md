# Spark Forest · Playtest and development plan

[Product strategy](strategy.md) · [Playtest guide](../.agents/skills/spark-forest/references/playtest.md) · [Research notes](research.md)

## First work cycle

Follow the [strategic plan](strategy.md#investment-order). Keep the current build as the comparison for each design change.

- [ ] Capture an [uncoached first visit and a return](../research/baseline/README.md#first-visit-and-return). Record the first attempted spell, what the visitor expected to persist and any help offered. Include visits without teaching.
- [x] Save a [repeatable kernel benchmark and deterministic lesson replay](../research/baseline/README.md). Include the starting scene, later use, correction and actual outcome.
- [x] Check the [opt-in private demonstration](../test/lesson-preview.ts) across two browsers, including cancellation, concurrent changes, reduced motion and the difference between saving and casting.
- [ ] Compare [verbal and visual review](../research/baseline/README.md#private-visual-review) with fresh visitors. Keep the default verbal until visitors can tell what the forest will remember and what others can see.
- [ ] Run the lantern comparison below with fresh participants. Record their own descriptions before asking about the spell.
- [ ] Review the evidence together. Pick one change to keep or revert, document the reason and identify the next unanswered question.

For a comparison across communities, [record the founding history of each repository fork](research.md#independent-forests), its population and what each successor could discover. Test that teaching in one forest leaves the others unchanged unless the study explicitly introduces those words.

In [Experiment 13](../research/thirteen/README.md) one resident named a routine spontaneously. [Experiment 14](../research/fourteen/README.md) reduced accidental teaching, and [Experiment 15](../research/fifteen/README.md) gave a caretaker repeated opportunities to name a routine. Neither follow-up established why someone would want to invent a spell. Start with the uncoached visit above before demonstrating any magic.

## The next decision

**When does another visitor’s change feel like a gift?**

Compare two versions of a return. In both, someone has learned a phrase that
restores the fire and adds a lantern. In one forest the visitor has used it
in the familiar clearing. In the other they used it elsewhere and left the
familiar clearing as it was. Let both fires cool. Keep the available words,
supplies, clock and starting landscape the same.

[Experiment 10](../research/ten/README.md) asks a related question about
newcomers. It varies what a model resident sees before choosing an action.
Here the player already knows the place. Watch whether they keep, extend or
reverse the visitor’s change, then ask what they wanted to preserve.

### Try it without giving away the words

In a disposable forest, let someone choose a name and make a place they like.
Ask them what they want to keep. Record the place and their words, then prepare
the comparison outside their view. Use a different first encounter for each
condition. Describe any scripted visitor as part of the setup in the debrief.

- To a returning player, say “You have another evening here. What would you like to do?”
- To a visitor with only the place name, say “Someone told you about this place. See what you can learn about it. Leave it as you like.”

Observe the first choice before offering a cue. Does the player inspect the
Chronicle, try a variation, restore something, make another clearing or simply stay?
Ask what they noticed, what they would keep and what they would miss if nobody else
could visit. Choosing to leave a place alone is a valid outcome.

For a shorter check, use the [Cinder Vale scene](../.agents/skills/spark-forest/references/playtest.md#hand-the-choice-to-a-player).
Ask what happened at the last fire, then what could help now. Compare restoring
warmth alone with adding a lasting light. Someone with only the name can now enter
and act. Take separate notes on looking, entering and actually changing the place.

On a physical phone, check keyboard dismissal, rotation and backgrounding. On
desktop, check focus after search and keyboard access to the details.

### What the current build establishes

| Scripted scene | Observed result | Still unknown |
| --- | --- | --- |
| [Return by name](../.agents/skills/spark-forest/scripts/check_return.ts), combined journey | A guest saw “wake the coals” and its recorded effect at Cinder Vale across three screen sizes. Looking made no move. | Will someone seek out the words behind a change? |
| Returning to cold ash | The local Chronicle held the original. Looking up Moss revealed the variation. Both restored warmth with three logs left. Only the variation added a lantern. | Would someone look for the variation and keep the lantern? |
| [Two browsers at one fire](../test/discovery.ts) | Only the tab that made the change could undo it. A newer change expired that choice. Two requests for one remaining log resulted in one feed and one refusal. | Can players explain which change they can undo? |

These checks use Chromium and disposable forests. They establish available choices.
They cannot establish what people would enjoy.

### Decide from what happened

- If players misread what changed, check the [Chronicle](../chronicle.py) and the map against a recorded turn before adding more text.
- If they want to restore one detail, try a named phrase that touches only that detail. Check whether the rest survives.
- If unwanted changes undo a reason to return, compare a reversible change with a suggestion a visitor can leave for later. Decide separately for tending, redecorating and renaming.
- If shared care works, follow the idea into [another clearing](../.agents/skills/spark-forest/references/playtest.md#one-phrase-two-clearings) and see whether the variation travels back.

## Other scenes worth protecting

Choose a scene when the change touches it. The [playtest guide](../.agents/skills/spark-forest/references/playtest.md) maps each to code and repeatable checks.

### Arrival and first return

- In empty woods, ask someone to make a clearing they would like to revisit. Observe the first choice after lighting. Repeat with a rich vocabulary and watch for room to invent.
- At embers with a last log, preview a taught way to tend. Spend exactly one log on use. With no wood, a blocked request leaves the clearing and the phrase's standing intact. At cold ash, relighting preserves wood and belongings.
- Interrupt a lesson. Reload the same tab and review the restored draft. In another tab, correct a spell woven into a pending lesson. The woven review should ask again. A review with the same steps written out should still accept approval. A delayed reply must leave newer typing alone.

### A name worth remembering

- Propose “Mosslight”. Looking up a missing name leaves the forest alone. **Create** makes it. A second visit by name reaches the same clearing. A conflicting rename stays editable. Check the sign and greeting after a rename. Old passages keep the name in use at the time.
- Start in a fresh browser. A partial name reveals no new place. An exact name reveals its fire. Anyone can read a witnessed use. A player in another clearing can preview it there. Preserve unfinished input. Enter explicitly before acting at the place you found.
- Revisit after undo, a correction, renaming and regrowth. Retire misleading examples and stale markers. One new discovery merits one response.

### Trust in a shared language

**Can someone predict the next cast before sharing?** The [scripted comparison](research.md#two-ways-to-keep-a-look) verified both outcomes. The woven cue is live. Keep the extra sentence for plain steps in a disposable prototype until we observe people using it.

Give each person one goal without suggesting a command.

- “You like how Fern changes the look. You’d like a lantern with it.”
- “You’d like tonight’s silver and mist with a lantern for another evening.”

Record the first unassisted choice, including a decision to leave things alone. Use separate first encounters for the current plain review, the proposed wording and the unchanged woven review. Balance the two goals across groups. If you supply a review, keep the spell name and starting scene fixed and record it separately from a player’s own invention.

Before approval, ask what they expect. Then ask “Tomorrow ‘moonlichen’ means just ‘wear copper’. From green lichen, clear sky and no lantern, what would your spell do next time? What told you?” Record color, mist, lantern and reasoning before showing the result. Ask who could use the spell and what could still change it. Leave room to revise or decline.

Look for more correct predictions for plain steps with the woven prediction intact. Rethink the sentence if people infer that a shared spell is private or permanent, or find it harder to edit or decline. Record preference separately.

- Compare two uses while a teacher is away. Return with the conversation busy or the news hidden. Check that notices wait and that the next unread one survives reload. Exclude refused, unchanged, reversed and forest-ending actions from positive credit.
- Replay the [correction comparison](research.md#when-a-correction-travels). Check a longer phrase before and after a nested correction. A lantern alone can look like success while the fire fades.
- Separate regrowth from a process restart. Check that confirmed language survives both. Try the old name and bookmark again. A new place must not inherit the old chapter’s activity.

### Feeling at home

- Compare fresh and well-tended clearings at the same fire stage, then vary only the fire. Can a player distinguish the worn path and charcoal from the current warmth?
- Try “moonlichen” in two differently named places. Check what traveled, what stayed local and whether someone can change one part without losing the other. Test restoring the original color after a reload.
- Use the [visual study](../.agents/skills/spark-forest/references/playtest.md#visual-study) to compare PixiJS and SVG from the same [place data](../web/src/clearing-model.ts). Verify the fire, wood, sign and spirit on a physical phone and desktop. Measure time to first interaction, memory and responsiveness with motion on and off. Try losing graphics support with a draft open.

## Open play

Access is open by design. Keep these operational questions separate from proof that a particular story works.

- Check arrival from the public link on a phone and desktop. Keep scripted visits, public lessons, loss and recovery exercises in disposable forests.
- Verify that people understand that names, lessons and outcomes are shared before confirming. Establish a reporting route and rehearse responding to a harmful expression without damaging unrelated lessons.
- Rehearse recovery against an isolated copy of persistent state. Check confirmed lessons, interrupted actions, aliases and bookmarks after restarting the service.
- Measure simultaneous arrivals and time from a spoken request to a visible result. The [server](../server.py) handles HTTP requests serially. The [browser](../web/src/app.ts) can supersede a slow poll. Test under load before drawing conclusions about capacity.

## Playtest record

Keep observations anonymous. Use a fresh record for each comparison.

| Record | Include |
| --- | --- |
| Source | Scripted / agent / human. Who chose the words and actions? |
| Scene | Build, browser, device, clock, starting clearing, vocabulary and notice history |
| Intention | Goal given, alternatives available and what would count as success |
| First choice | What fit on screen, first hesitation, action and any assistance |
| Consequence | Expected and actual effect, cost, next choice and what was remembered |
| Decision | Keep, change or investigate, with evidence that could reverse the decision |
