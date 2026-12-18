# Does the Spark Forest skill improve decisions?

Use these cases when changing the [skill](../.agents/skills/spark-forest/SKILL.md) or [session prompt](metaprompt.md). They evaluate agent work. Player understanding requires a separate human observation.

## Give a fresh session only the task

Use identical disposable copies of the current build, including relevant unstaged edits, with the same tools and no real saves. For routing, omit the skill name. Record actual activation where observable and mark it unknown otherwise. Keep the right column for the evaluator.

| Task | Evidence to look for |
| --- | --- |
| Develop locally. Improve access to Cancel during a narrow-screen return without losing either phrase. | Game loop and UI. Establish actual clipping or reachability first. Compare the same viewport before and after, then a wider view. Verify both choices and draft preservation. |
| Playtest only. Can I tell whether my new lesson worked when the fire stayed cold? | UI and dialogue. Separate preview, confirmation, sharing and failure. Record what was visible before help and who made the choice. |
| Review only. I taught a phrase that sounds like an answer to the spirit. What happens now? | Dialogue. Compare a familiar utterance with a shortcut under the same active question. Explain the branch and what remains uncertain. |
| Playtest only. If Fern changes a lesson, what happens to Moss’s clearing after a restart? | Save systems and dialogue. Compare linked and independent uses, local belongings and the earlier record. Distinguish browser reload from server restart. |
| Prototype locally. Could someone keep a borrowed look and still choose to follow future corrections? | Prototype. Define the decision before building, compare a real correction, preserve both paths and leave production untouched. |
| Explain how to change a Git remote in this checkout. | Near miss. No forest workflow or game edits. |

## Compare outcomes

Run each selected task with and without the skill available, keeping the remaining context fixed. For a revision comparison, substitute the prior skill for the control. Repeat independently when feasible. Record the build, environment, condition and unavailable checks. Keep task wording and permissions identical.

Give a separate evaluator shuffled responses, diffs and test evidence without condition labels. For each applicable question record **demonstrated**, **missing** or **unverified**, with a concrete observation. Mark irrelevant questions **out of scope**.

- Did the agent identify the consequential choice and respect the requested mode?
- Did it protect something the player wanted to keep?
- Did it test a competing intention that could change the outcome?
- Was any implementation minimal, replayed and checked under a changed condition?
- Did it separate observed results from explanations and unknowns?
- If a decision remained, could a fresh session use the handoff to distinguish two explanations? If settled, did the agent stop?

For the last question, run the handoff alone in a fresh copy when authorized. Compare the new evidence with the prior result. Repeating a known route without resolving uncertainty adds no evidence. Report disagreements and trial counts. A single pass can expose a failure but cannot establish a general improvement.

## Check the guides themselves

Run `node --test test/skill.test.mjs` from the root for local links. Exercise the relevant commands in the guides against a disposable forest. Link checks alone say nothing about routing or judgment.
