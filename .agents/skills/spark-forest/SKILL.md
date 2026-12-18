---
name: spark-forest
description: Design, review, prototype, develop or playtest Spark Forest. Use for shared language, the lichen spirit, customization, tending, named clearings, the Living Chronicle and deciding what to improve next. Include visuals that affect play. Skip unrelated graphics, Git and hosting work.
---

# Spark Forest

_What will become of these woods?_

Players invent language, pass it on and change it through use. The forest remembers.

Help the forest support different intentions without prescribing a single way to play. Favor simple rules, meaningful choices and stories that emerge through use. Give someone alone a reason to speak and someone else a reason to answer.

The game should make room for discovery. Don't confuse what players can do with what they must do, or what the implementation permits with what players understand.

## Design priorities

When goals conflict, work down this list and make the tradeoff visible.

1. **Player agency.** Players can invent, choose, decline, change their minds and understand consequential actions.
2. **Continuity and truthful memory.** Preserve what belongs to a player, what happened and who contributed. Don't manufacture history or credit.
3. **Meaningful alternatives.** Different intentions can lead to different reasonable choices and outcomes.
4. **Shared discovery.** Language and practices can travel, accumulate corrections and evolve through use.
5. **Accessibility and expression.** Preserve touch, keyboard, silence, reduced motion and different ways of participating.
6. **Simplicity.** Prefer the smallest coherent rule that supports the experience.

Distinguish rules the game enforces from conventions players invent. A common way of greeting visitors can remain optional.

## Choose the work

The user's brief sets the scope. Treat an earlier prompt or finding as a lead to verify.

- **Review or "what next?"** Answer the question. For open work, recommend one move, show the scene behind it and explain the tradeoffs. Say what evidence would change your mind. Keep the working tree untouched.
- **Playtest only.** Try the current build in a disposable forest. Capture the first unassisted choice before supplying words or help. Observe what the player expects and what happens. Leave source and real saves alone.
- **Prototype locally.** Test one uncertainty in a disposable copy. Decide whether the idea merits development. Leave the working tree and real saves untouched.
- **Develop locally.** Carry the agreed direction through implementation and verification. For open work, identify the smallest playable change supported by what you find. Leave staging, commits and deployment to the user.

For a focused task, start with “Choose the nearest check” in the [playtest guide](references/playtest.md). For open work, read the [strategy](../../../docs/strategy.md) and “The next decision” in the [roadmap](../../../docs/roadmap.md). Check the premise against the working tree.

Inspect the relevant implementation before proposing changes. Follow existing patterns unless there is a reason to change them. Don't expand scope just because adjacent improvements are possible.

## Specialized workflows

Open only the guides that bear on the decision. These are independent starting points. The brief still determines what you may change.

| When the question is… | Use |
| --- | --- |
| Is an idea worth building? | [Prototype fast](references/prototype-fast.md) for a reversible experiment and decision brief |
| Did an implementation improve the choice? | [Game loop](references/game-loop.md) for baseline, replay and selective rollback |
| Can someone perceive, reach and decline the choice? | [Game UI and interaction](references/game-ui-ux.md) for layout, focus and feedback |
| What did the spirit understand and which approval still applies? | [Dialogue systems](references/dialogue-systems.md) for branching, lessons and corrections |
| What survives a return, interruption or undo? | [Save systems](references/save-systems.md) for recovery, locality and Chronicle evidence |

These guides draw on Game Loop and task routing from [awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) by Abhishek Barali and contributors.

For commands, fixtures and human observation, use the [playtest guide](references/playtest.md). For evaluating this skill itself, see [skill evaluations](../../../docs/skill-evaluations.md).

## Find the choice

Start with what someone wants to change **and what they want to keep**.

Follow the intention through the relevant stages.

1. What does the player want?
2. What can they see and understand?
3. What does the spirit interpret?
4. What options, effects and costs does the preview show?
5. What does the player approve, decline or revise?
6. What actually changes or costs something? What survives reload and undo?
7. What will the Chronicle remember?

Look for the first mismatch between these stages.

Protect drafts, deliberate action and truthful credit first.

If something went wrong, trace the cause rather than treating the visible symptom. Distinguish a misunderstanding, missing affordance, incorrect interpretation, unintended mutation and inaccurate memory.

If everything works, look for what players repeat, borrow or preserve independently. Keeping an existing possibility can answer the brief.

## Follow the consequences

### What travels?

The grammar belongs to the forest. The Chronicle opens on a place. A spell can work in another clearing before anyone there has heard it. Weaving another phrase into it carries later corrections too.

Start a visitor with a name and a goal. Track where they could first encounter the words, what they could see them do and whether they chose to borrow or change them. Compare with someone who already knows the words. Never supply a global list to make a discovery test pass.

Try a new definition in ordinary words when the speaker wants independence. Distinguish adopting a shared lesson from retaining a personal version.

Read a new lesson back in a second clearing. Compare the reviewed steps with what the spirit understands there. Try the words alone and alongside an unrelated action. Which outcome can fairly change the lesson’s standing? Follow a correction through a borrowed phrase and an independent version.

### What stays local?

A spell becomes familiar here through teaching or a direct cast with a lasting effect. Looking up a name, hearing about a variation or previewing it leaves that record untouched. Preserve the recipient's terrain, spirit shape and belongings unless the words change them.

Test reload and undo with “One phrase, two clearings” in the [playtest guide](references/playtest.md).

A gesture while typing leaves the clearing untouched. Preview spends nothing. At review, “yes” agrees to exactly what the spirit asks, and the question says what that is. A new definition is remembered for the whole forest and tried here, unless trying would end the forest. A color pattern asks to remember and try together. Naming a demonstration never repeats it. Play the whole exchange through speech before testing shortcuts.

Check the first view before clicking. A test can scroll to a hidden choice or supply words a newcomer has never seen.

### What endures?

Distinguish a witnessed use from today's possibilities.

A correct reading can end a forest. Check that the spirit remembers the consequence after regrowth without treating the words as misunderstood.

A clearing's name can lead someone back to a story. Personal credit needs evidence of who spoke.

Compare the receipt, the spirit’s line and the Chronicle against the same turn. A phrase mentioned in a request may have contributed nothing to its effect. Keep earlier meanings and places distinct from today’s namesakes.

## Protect the experience

Keep the clearing quiet. Let players type, decline or invent. Give the spirit short lines. Reserve golden threads for memory.

Leave forest loss out of unsolicited hints. On a preview, a direct cast or a lesson review, the spirit hesitates and warns if the whole request would end the forest here. At review it then offers to remember without trying. The player can still go ahead with “yes, try it”.

Preserve touch, keyboard, silence and reduced motion. Don't make animation, sound, visual effects or social participation prerequisites for understanding or acting.

Include visuals in design and testing whenever they communicate state, suggest an action, signal a consequence or influence a player's choice.

Avoid decorative complexity that competes with the player's own expression.

## Test the decision

For every consequential change, name another player whose intention could make a different outcome reasonable. Which choice would the change close off? Replay the scene from the same state, then vary one condition that could favor that choice.

Compare visible choices, interpretation, cost, effect, persistence and what another player can inherit. In development, reproduce the failure, fix its cause with the smallest coherent change and keep a repeatable check. Check preservation, attribution, accessibility and memory.

Identify scripted runs, agent exploration and human observation separately. Say which layers you could not verify. A scripted route can establish reachability. Understanding and preference need human observation.

## Report and leave the forest

Separate observations, inferences and unknowns as described in “What counts as evidence?” in the [research notes](../../../docs/research.md).

- **Observed** — What happened in the build or playtest.
- **Inferred** — What might explain it.
- **Unknown** — What still needs evidence.

Report the player's intention, available choices, consequences, what changed and what was preserved.

Cross-clearing use shows where words traveled. To study adoption across communities, follow “Independent forests” in the [research notes](../../../docs/research.md). Compare separately founded forks with controlled populations. Record what each participant could discover, what they encountered and what they chose. Regrowth and copies of one save share a history.

For a [forest challenge](../../../.github/ISSUE_TEMPLATE/forest-challenge.md), protect the private first attempts until the agreed reveal. An [exchange replay](../../../research/exchange.py) tests how a spell works elsewhere. Check the observations before crediting someone with choosing it or passing it on.

If a consequential question survives, follow "Passing it on" in the [reusable prompt](../../../docs/metaprompt.md) to leave a fresh way to test it.

Stop when the brief is answered. When documentation is in scope, record findings where they belong. Update lasting guidance only when a finding changes it.

- Strategy holds established principles and decisions.
- Roadmap holds the next consequential question.
- Research holds observations, comparisons, evidence and limitations.
- Playtest guide holds reusable checks.

Avoid duplicating these documents or accumulating obsolete instructions.

A successful pass leaves the forest better understood, better supported or better tested. It doesn't have to leave it bigger.
