# Can the player see and act on the choice?

Start with a specific decision, such as whether to share a lesson while keeping an unfinished draft. Trace the [controls](../../../../web/controls.mjs), [conversation](../../../../web/conversation.mjs) and [layout](../../../../web/game.css). Use “Browser journeys” in the [playtest guide](playtest.md) for the running build.

## Inspect the first view

Capture the screen before scrolling, automation or help. Try a narrow phone viewport and desktop with a long permitted name or definition. Repeat with the keyboard open on a real phone when available. Record clipping, overlap, focus, wrapping and what remains reachable after rotation or zoom.

| Moment | What to verify |
| --- | --- |
| Draft and preview | Type, inspect a book entry, then cancel. The proposal reads as a possibility. The draft survives and the clearing spends nothing. |
| Review and approval | Check the proposed steps and what sharing means. Tab to edit, decline and approve. Verify focus after dismissal and a single submission on repeat input. |
| Attempt and result | Compare success with an unavailable resource. Identify the actual change, any lesson shared and the next choice without relying on sound, color or motion. |
| Return | Let a notice expire, reload and look for the choice again. Compare a visible trace with what the Chronicle actually records. |

Repeat essential actions by touch and keyboard. Inspect accessible names, focus order and how the reply is announced. Test reduced motion and silence. Report assistive technology or device behavior only when exercised.

## When a scripted click passes

Playwright can scroll a hidden control into view. In the transfer journey, check that someone can edit the borrowed words, see the new meaning and reply by typing. After a local change, check that “Undo” fits beside the fire status and vanishes on reload. Record visible, reachable and noticed separately. Only observation of a player establishes what they noticed.

Run `node --test test/conversation.test.mjs test/clearing.test.mjs` for state and rendering inputs. The visual study uses fixtures. Verify consequential feedback again in the actual interaction.
