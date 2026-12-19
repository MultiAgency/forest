# What survives a return?

Use generated fixtures and a temporary world root. Never interrupt a real save to test recovery. Choose the boundary that could lose the player’s work.

| Boundary | Compare before and after |
| --- | --- |
| Reload this tab, then open another browser | Compare [tab state](../../../../web/src/session.ts) and [conversation](../../../../web/src/conversation.ts). Restored wording needs a valid review. A second visitor may share the place without inheriting the draft or approval. |
| Reopen the world | Compare clearing fields, supplies at a fixed time, issue IDs and statuses, confirmed words and revisions. Reopen again to catch duplicate effects. |
| Correct a lesson elsewhere | Run “One phrase, two clearings” in the [playtest guide](playtest.md). Check a dependent phrase on its next use, an independent definition and each clearing’s unrelated belongings. Preserve the earlier witnessed use. |
| Undo or return after regrowth | Compare the targeted turn, later changes, place reference and chapter. Inspect the issue status and the [Chronicle](../../../../chronicle.py) separately. A reused title cannot establish personal credit. |

## Exercise recovery

Follow `World.batch`, `_replace`, `_finish` and startup in [world.py](../../../../world.py). A batch records complete writes in `pending.json` before installing them. Recovery finishes that installation. Open or building issues left without a worker are marked interrupted and refused. Retrying a player action on startup could spend resources twice.

Fail the first queue write before a worker starts. Make a different move, then restart. The rejected turn must be absent throughout. Separately interrupt a committed batch between file replacements. Its decision should survive exactly once. If another visitor ends or regrows the forest while a receipt is pending, verify polling stops without replaying the request.

Run from the repository root.

~~~sh
python3 -B test.py Recovery
python3 -B test.py Forest.test_clearing_title_survives_build_undo_and_restart Forest.test_undo
~~~

For coupled lesson and world changes, also run `python -B test.py --kernel Spirit.test_recover_grammar_and_change_together` in the kernel environment. Compare [grammar](../../../../spark.py), the issue and the clearing after restart. A successful browser refresh alone cannot demonstrate crash recovery.

## If the format changes

Identify existing readers, writers and legacy defaults first. Persist stable data and references. Test an older fixture through load, save and a second load. For incompatible formats, define how versions are recognized, migrated or refused before overwriting anything. Preserve the original fixture. Interrupt installation in a disposable test and check for missing fields, duplicate turns and invented history.

**Gotcha — undo after another visit.** Compare `World.undo` with the target the player actually saw. Test a later change in the same clearing. A refusal can protect that later work. Report what remains in the issue history separately from what is visible today.
