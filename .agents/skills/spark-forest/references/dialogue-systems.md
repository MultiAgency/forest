# Follow one conversation

Start with the exact utterance in a disposable scene. Record the active question, pending proposal, current clearing, known phrases and available resources. Trace [conversation state](../../../../web/src/conversation.ts) through [requests](../../../../web/src/dialogue.ts), the [move contract](../../../../web/play.md) and [Dialogue](../../../../game.py). Compare the spirit’s words with the request actually sent.

## Branch from the same question

| Change one condition | Check |
| --- | --- |
| Ask the spirit what it sees, then start typing | An observation describes the clearing and spends nothing. Ordinary words such as “yes” retain their own meaning. |
| Open a lesson review, edit it, then submit the old approval | Trace `teach` and `confirm`. A stale proposal cannot publish the edited meaning. Cancellation and renaming should preserve the right draft. |
| Have another visitor act while a demonstration is being named | The original name and steps survive. The first “yes” brings them back for review. A fresh “yes” remembers them without replay. |
| Change a nested lesson while review is open | Compare with an unrelated correction. Identify which proposal needs fresh approval, even if the nested meaning changed back. |
| Confirm when the action cannot succeed | Inspect the published meaning and attempted turn separately. A failed action alone says nothing about whether the lesson was learned. |

**Gotcha — a late reply replaces typing.** Delay an observation, type and erase a word, then let the reply arrive. Compare the request’s conversation state with the current one. Empty text alone cannot establish that the player is still waiting.

## Check what the words earned

Use a fresh request for each reply, as the browser does. Publish only after the exact words resolve to the reviewed actions. On rejection, check the definition is still editable and the previous grammar still works. Try the phrase by itself, politely, and beside a step that fails. Compare the lasting change, standing and eligibility for correction.

## Follow a borrowed phrase

Use “Two ways to keep a look” in the [research notes](../../../../docs/research.md). Hold the sky and lichen fixed. Compare a woven definition with plain steps before and after correcting the borrowed words. Inspect the review, next use and old record. Matching first effects can conceal different dependencies.

Run `node --test test/conversation.test.ts` and the dialogue journey in the [playtest guide](playtest.md). In the configured kernel environment run each relevant case.

~~~sh
python -B test.py --kernel Spirit.test_unreadable_lesson_preserves_the_definition_and_old_grammar
python -B test.py --kernel Spirit.test_independent_clauses_cannot_discredit_or_promote_a_lesson
python -B test.py --kernel Spirit.test_polite_use_is_the_same_event_everywhere
python -B test.py --kernel Spirit.test_edit_and_cancel_are_bound_to_one_question
python -B test.py --kernel Spirit.test_changed_dependency_needs_a_new_confirmation
python -B test.py --kernel Spirit.test_unrelated_lesson_does_not_invalidate_confirmation
~~~

Report the first branch where interpretation, consent or result diverged. Keep the spirit’s reply short and allow the player to rephrase or leave.
