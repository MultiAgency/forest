# Spark Forest · Strategic plan

> Find a clearing.
>
> Speak to the forest spirit.
>
> Learn how to survive.

**Make a clearing worth returning to and a language worth passing on.**

Imagine coming back to a clearing you left silver with mist. Someone has hung a lantern there. In the Chronicle you find the words they used. Your spell is inside theirs.

**Meaningful play comes first.** Give a stranger the pleasure of discovering that the forest can learn, then let them find a reason to pass something on. A quiet evening alone should be satisfying even if nobody comes back.

Our research question grows out of that experience. **Can a community accumulate knowledge about when its knowledge applies?** A player who recognizes when to leave an inherited spell unspoken may have learned as much as one who casts it.

Use one test for new work. **Does this make discovering, inventing or sharing magic more meaningful?** Keep measurement behind the scenes. Defer accounts, personal maps, spell directories, rankings, additional economies and new survival mechanics.

## Why do sparks fly?

Fire gives us a recurring need. A place gives us preferences. A language lets us do something with the difference.

The lichen spirit learns a meaning when someone teaches it. That makes the words available throughout the forest. The interesting part comes later, when another person recognizes a use for them, changes something and gives the first speaker a reason to listen.

Our bet is that **one person's invention can expand another person's choices**. Someone who understands a borrowed ritual and decides to keep their own has learned something too.

## How words travel

| Moment | Choice worth protecting | How to tell it matters |
| --- | --- | --- |
| Make a home | Tend a fire, name the clearing or change its character in ordinary words. | The first player can create a place worth revisiting in an empty forest. |
| Invent | Give a repeated action, a look or a personal ritual a name. | The name earns a second use when the occasion returns. |
| Discover | Follow a place name or a trace in the Living Chronicle. | Someone can say what happened there and what they might try at home. |
| Adapt | Borrow a phrase, weave in another step or give a different meaning its own name. | Both versions still work. A visitor can preserve a detail someone else left. |
| Return | Recognize what came back, try it or keep the original. | The first teacher can predict the difference and choose without waiting for a notice. |

These moments can happen in any order. An evening alone should feel complete. A thriving forest should leave a newcomer as much room to invent as the first player had.

## When a clearing feels like home

A private clearing gives one person a reliable canvas. A shared one lets someone
leave a lantern where another person will find it. **Choose shared clearings and
give players a reason to recognize a place as home.** A name, a familiar silhouette,
a worn path, remembered words and the changes someone chose to keep can all do that.

A name is also an invitation. Visitors can hear a full name or guess it.
The game keeps no personal directory. Looking up a place reveals
a trace of what happened there when one exists. Entering lets anyone act. This keeps
solitude possible, though a name may travel through the Chronicle. A visitor
can help without signing up. They can also rearrange something another person loved.

**Undo is local to a visit.** Only the tab that made the latest change can
restore the clearing. The words still worked. Changing your mind about the
lantern leaves the lesson and the spirit’s confidence in it intact. To adapt a
ritual, give the variation a name and let both versions travel.

Language gives a player a second way to preserve an idea. If someone loves a
silver spirit in the mist, they can give that combination a name and call it
back when the scene changes. They can carry it to a quieter clearing or
[weave in a variation](research.md#two-ways-to-keep-a-look). A phrase restores
only the details it names. The rest of the place keeps its history.

## Investment order

Begin measurement before changing the experience. Teaching is the first design priority. Each phase ends with a decision about what to keep, change or leave alone.

### 1. Establish the baseline

Record a first visit, a lesson and a return in disposable forests on the current build. Give first-time players only the three opening lines. Observe what they try before helping. Ask what they expected the spirit to remember and what they would come back for. Record confusion, delight and deliberate choices to stop. Keep human observations separate from scripted checks and autonomous decisions.

Run the same sequence against small and growing histories with one visitor and concurrent visitors. Measure median and 95th percentile time for speaking, reviewing, confirming, casting and opening the Chronicle. Record queue time, failures, saved bytes and writes per turn. Log the game revision, kernel version, hardware, grammar size and event count with each run.

Compare agent decisions, model requests and tokens per completed goal with and without executable inheritance. Report completion and failures alongside cost. Separate model inference from kernel processing. A shorter utterance alone establishes no savings.

**Deliverable.** A repeatable baseline report and a frozen set of replay cases. Optimize the slowest measured operation first if delays interrupt play. Keep the direct Python runtime until evidence warrants a change.

### 2. Make teaching feel like conversation

A visitor speaks unfamiliar words. The spirit asks what they mean. The visitor answers in their own words or picks familiar actions. Keep the option to name something that just worked. Let players stumble upon weaving by using a spell inside another lesson.

Test one change against the current review. For a harmless visual lesson, the spirit asks *Like this?* and briefly shows the effect. Then it asks *Shall I remember?* Render the demonstration privately on a copy. Dismissing it must leave the world, Chronicle, shared grammar and standing untouched. Keep a verbal review for effects that cannot be safely demonstrated. Preserve explicit confirmation, a clear distinction between saving and casting, and a fresh review if a meaning changes.

**Decision.** Keep the demonstration only if beginners can explain what will persist, teach without coaching and recognize the effect when they speak again. If players mistake the preview for a real change, retain the simpler verbal review.

### 3. Give visitors a reason to return

Let the landscape show what changed, the Chronicle preserve the words, and a later encounter reveal where those words traveled. This is the opportunity for **stigmergy**. A lantern left by one visitor might inspire the next to name a ritual, carry it home or leave the place exactly as they found it.

Run the [lantern comparison](roadmap.md#the-next-decision). Compare a change at home with the same change elsewhere. Ask what the visitor noticed, valued and chose to keep. A trace should name the clearing and the event. With no player identity, the forest cannot know that the returning visitor invented the spell.

**Decision.** If people miss a trace they would have cared about, improve the existing passage or visual effect. If they recognize the change but feel displaced, investigate what they wanted to preserve. Keep unsolicited spell suggestions out of both paths.

### 4. Preserve the circumstances

Use the settled game record to reconstruct the place, time, visible starting scene, exact construction revision and dependencies, intended steps, actual effects and subsequent events. Preserve what stayed unchanged when only part of a routine helped. Keep refusals, no effect, undo, loss and recovery distinct. A later correction must leave the original reading intact.

Use Memory Kernel to resolve the language and retrieve evidence. Let the game determine physical outcomes. Keep private drafts and intentions outside public memory. Let the Chronicle tell a short factual story. Leave the cause for visitors to discover.

**Decision.** Replay the same words on ordinary and changed terrain, after a correction and after regrowth. Proceed when each account agrees with the recorded turn and no branch exposes another branch’s lessons.

### 5. Test inherited wisdom

Study independent adoption across [separately founded forks of multiagency/forest](research.md#independent-forests). Give each forest a controlled population and record its opportunities to discover a spell, including occasions when nobody uses it. A record of the same words in two clearings tells us where they traveled within one forest.

Use the [GitHub exchange](research.md#forest-exchange-on-github) to bring discoveries back. One forest can offer a spell, a second can change it to suit another place, and the first can decide whether the change is worth keeping. Keep the first attempts private until the agreed reveal.

The [Experiment 12 pilot](../research/twelve/README.md#pilot-result) left the question open. Only one of 16 first successor visits finished. All four visits in a smaller [follow-up](../research/twelve/README.md#decision-reliability-follow-up) finished, but neither founder taught a spell. Before repeating the comparison, measure how often a founder leaves a useful expression and a successor has reason to try it. Include forests where no expression emerged.

| Earlier starting scenes | Written lessons only | Written and executable lessons |
| --- | --- | --- |
| Omitted | A | C |
| Shown | B | D |

The additional written-only condition with scenes lets us ask whether context helps even when successors reconstruct a solution themselves. This presentation belongs to the isolated study. Ordinary play keeps exact-name discovery and local Chronicles.

**Primary decision.** Compare D with C on changed terrain. Count first visits that end with a live hearth and no forest loss. Report matched wins, losses and ties alongside the same comparison on ordinary terrain. Compare D with B to estimate what executable inheritance adds when both groups have scene evidence.

Track later retention, recovery after loss, repeated mistakes, useful adaptations, benefit to a returning founder and cost per goal. Keep histories with no inventions. Report whether successors had an opportunity to use relevant evidence. Preserve unrestricted speech and the unspoken rule. Complete offline checks and agree on a request cap before any paid run.

- If context helps on changed terrain, test how little of the starting scene a Chronicle page needs to convey.
- If written history performs as well as executable inheritance, examine the decisions and cost of recreating the solution before investing in richer grammar.
- If few relevant spells arise or one free-form solution works everywhere, report that finding. Revisit the situation before drawing conclusions about learning.

### 6. Let play shape the grammar

Collect recurring examples where visitors expect a known expression to work in a new form. Start with the existing variable-object construction. Test a proposed extension on unseen examples, near misses and old spells. Replay corrections through dependent expressions.

**Decision.** Expand only when a recurring player intention becomes easier to express, unrelated words keep their meanings and visitors can understand and correct the result. Otherwise leave the grammar alone.

## Decisions we intend to keep

- **Open, quiet woods.** Anyone with the link can create or enter a clearing. Discover places by name. Leave room for solitude without visitor characters or public rankings. Make public teaching and the places words came from legible. Plan for [reporting and recovery](roadmap.md#open-play).
- **Care without obligation.** A cold clearing stops contributing to the lit count. Its belongings remain. Let the fire show time passing without a countdown. Keep tending voluntary, without streaks or automatic upkeep. Let deeper consequences unfold through play.
- **A shared language with a history.** Keep drafts private. Confirm a lesson deliberately. A correction can reach every phrase woven from it. A past use keeps its own meaning in the Chronicle. Shared language survives regrowth.
- **Personal by design.** Share the actions a phrase names. Keep each clearing’s terrain, spirit shape and unrelated belongings its own. Check [what travels](../.agents/skills/spark-forest/references/playtest.md#one-phrase-two-clearings) before adding customization controls.
- **A place to linger.** Let the watercolor landscape, amber firelight, floating lichen spirit and worn ground carry meaning. Reserve golden threads for memory. Support touch and keyboard, silence and reduced motion, on phone and desktop. Keep the clearing playable through both PixiJS and the [SVG fallback](../web/src/art.ts).

## How we will judge progress

Ask what the player intended and which alternatives they saw. Record the effect and its cost. Compare the same starting state with a different intention. A changed clearing can still miss the goal.

Keep [evidence of learning](research.md) separate from evidence that a route works. For our question about collective intelligence, look for a discovery that travels between speakers, improves through use and comes back to help its first teacher.
