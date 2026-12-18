# Art direction in play

Start with a moment that makes the player's question visible. Can a returning
visitor see what someone built at dusk? Can they tell whether the fire needs a
log? What changes in the spirit just before a risky choice?

## A handmade watercolor forest

Let darker trunks and the ground show through translucent washes. Use soft
pigment edges, fine paper tooth and slight offsets between layers. Keep enough
hard edges to describe the curve of a hammock, the ends of logs and the
spirit's face. Avoid pure black contours, neon gradients and grain that crawls
as the view changes size. Carry the palette into the reply area while keeping
letterforms clean.

Compare PixiJS and the SVG fallback at play size. SVG can suggest the same wash
with a few overlapping shapes and gradients. Preserve the landmarks, their
relative brightness and the balance of warm and cool light even when WebGL
disappears mid-turn.

## A magical clearing with a clear center

Give each light a job. If several compete, quiet the background first.

1. **Hearth fire** anchors the clearing. Follow blazing, burning, embers and
   cold in order. Pull the warm pool in as the flame shrinks. Let the last
   embers darken and contract while keeping them distinct from cold ash.
2. **Lanterns and local spells** show what someone made here. Keep the lantern's
   pool close to its housing. A bench, hammock, woodpile or change to silver or
   copper lichen should have a recognizable shape or surface without needing
   another halo. When a shared spell builds something, its Chronicle blossom
   opens where it lands, in its own petal and family leaf colors, and opens
   once more for a visitor who arrives to find it. A hearth's blossom opens on
   the ground in front of the flames. Plain requests, demonstrations and
   previews keep the green glints, so a visitor can tell borrowed words at work
   from a direct request. A lesson review appears as the spirit's daydream:
   things it would build are their real drawings washed pale in the color of
   its threads, wavering and never lit; a changed sky is half there and
   breathes; a new color shows on its threads while its body keeps the living
   one. Picture a review whole or not at all. Only things both renderers paint
   from one drawing can be imagined; a sign's words never are.
3. **Spirit and spores** draw the eye with delicate, cool movement. Let the
   spirit become more prominent when listening, learning or casting. Reserve
   golden threads for memory.
4. **Mist and aurora** give the air depth. Let the widest washes have the
   softest edges and least contrast around landmarks.

View the same frame in grayscale. Find the hearth, the spirit and each surviving
spell trace by value and silhouette. Compare with the sky clear. If a lantern
vanishes, check the value of the trunk behind it before brightening the bulb.

## Calm presence and forest-loss hesitation

At rest, leave space around the spirit. Give drifting spores varied lifetimes,
soft fades and a strict particle cap. Keep ambient fireflies and hearth sparks
visually distinct from the spirit's short burst of recall spores.

On a deliberate preview or a lesson review where trying the spell would cost
the forest, draw the threads inward and suppress the spirit's spores completely.
Keep the written consequence visible. Check a harmless reading beside the
risky one. Cancel the preview or reply `Edit` to the lesson and watch the
threads relax. Preserve the distinction between sharing a lesson and trying it.

Repeat with `prefers-reduced-motion: reduce`. Compare still frames before,
during and after hesitation. The tucked outline, space under the rosette and
contrast at the thread tips must carry the change even when both frames lack
spores. Check whether the posture reads before reading the warning.

## Three bands of depth

- **Foreground** framing trunks and low foliage overlap the edge of the view.
  Keep their silhouettes clear of the player's work.
- **Midground** ground the hearth, bench, hammock, woodpile and lantern at
  compatible scales. Keep their contact shadows and pools of light on the ground.
- **Distance** soften the trees and ridges with atmospheric wash. Tuck mist
  behind near trunks. Leave room for the aurora above the canopy.

Compare clear sky, mist, aurora and both together. Look for a pale veil over
the spirit, fire or built objects. Check the tallest object and longest arrival
greeting against the UI bar before scrolling. Measure reply text against the
brightest background directly behind it through the weather cycle. Aim for at
least 4.5:1 contrast throughout.

## Crisp and smooth on a phone

Inspect `320×568`, `375×812` and `1440×900` in CSS pixels. Record the device
pixel ratio (DPR), CSS bounds and canvas backing size. Vary DPR from 1 to 2 to
3 and back to 1, including a change with the same CSS size. PixiJS caps
resolution at 2×. Check the SVG crop, fine threads, lantern edges and text at
each size. Look for clipped objects and shimmer during resizing.

Compare frame pacing in the same clearing with the heaviest effect on and off.
Budget about 16.7 ms per frame for 60 fps on desktop and aim for a steady 30+
fps on constrained phones. If a wash is costly, cache paper grain or gradients,
bound the spore count or narrow the redraw area. Recheck the silhouette and
lighting after each tradeoff.

Desktop emulation can verify framing and DPR. Physical phone GPU load and
thermal slowdown require a sustained run on the device. Keep those results and
human impressions separate from scripted observations.
