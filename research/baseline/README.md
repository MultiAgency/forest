# Before changing how the spirit teaches

The first question for a visitor is whether they discover that the spirit can learn. A timing run cannot answer that question. It tells us how long someone who reaches each step waits and gives us a comparison for future changes.

## First visit and return

Use the current game in a fresh disposable forest. Give the visitor these words only.

> Find a clearing.
>
> Speak to the forest spirit.
>
> Learn how to survive.

Let them choose when to stop. On return, reopen the same forest and ask what they would like to do. Keep the first return free of a staged intervention. Run the [lantern comparison](../../docs/roadmap.md#the-next-decision) separately.

Use one row per visit in private study notes. Record the build, device, temporary session label, first voluntary action, first attempt to teach or absence of one, outcome, help given and what the visitor chose to revisit. Separate a cue that appeared from a cue the visitor reports noticing. After play, ask “What did you expect to stay?” and “What would bring you back?” Keep drafts and private intentions out of the public record.

Compare the current verbal review with a private demonstration only after capturing the unprompted baseline. Have fresh visitors describe what they think has changed before confirmation. Check whether dismissing a demonstration feels safe and whether saving a lesson and casting it seem distinct. Keep the verbal review if the preview confuses those choices.

### What made you want to stay?

Give each visitor the option to stop at any point. After their first visible change, stay quiet. Record whether they voluntarily try another action, repeat the effect, name it, show someone, or leave. On return, ask what surprised them before showing any history. Then ask “Was there a moment you wanted to try something just to see what would happen?” Record their answer separately from observed play. A quick success can be boring and a failed attempt can be delightful.

Copy this line into private notes once per visitor. Leave the return column unknown until a return is observed.

| Session | Build and device | First change or none | Next voluntary action | Help given | Visitor’s own account | Chose to return and why |
| --- | --- | --- | --- | --- | --- | --- |
| | | | | | | |

## Private visual review

For the comparison, give fresh visitors separate disposable forests with the same starting scene and the same opening. Use the default URL for the verbal review and append `?review=visual` for the demonstration. Keep the assignment fixed on return. Both groups see the same definition, question and choices. The visual group sees a private preview label and the spirit's daydream of the proposed change: things it would build drawn pale and wavering, a changed sky half there, and a new color on the spirit's threads while its body keeps the living one.

A complete lesson in spirit color, mist, aurora or building qualifies when the clearing can picture every built thing: bunting, tent, hammock, rug, bench, lantern, stones or flowers. Any other step keeps the verbal review. Report how many lessons fell back to it. Include visitors who never reach review in the first-visit record. Report separately how many reached a qualifying lesson, saw a visible difference and went on to remember and try, remember only, edit or cancel. A visitor can teach a look that the clearing already has.

After the first unprompted session, use a separate task if necessary to check comprehension. Ask the visitor to choose a name and teach the spirit a different color. At review ask “Has anything changed here yet?” and “What would someone arriving here see right now?” After their choice ask “What would the spirit remember tomorrow?” Record predictions before revealing the other visitor’s view. Keep prompted attempts separate from spontaneous invention.

The [two-browser check](../../test/lesson-preview.mjs) verifies what each tab sees, including when another visitor changes the real clearing during review. The visual effect stays in the reviewing tab. Editing and cancelling reveal the latest shared state. Reloading restores the draft for review. “Yes” shares the meaning without casting it. For a new definition, “yes, try it” also submits the reviewed request.

## Repeat the machine checks

Run from the repository root with the pinned local game image. The game uses disposable saves and has no network access. Keep Python assertions enabled.

```sh
offline_forest() {
  docker run --rm --pull=never --network none --platform linux/amd64 \
    -v "$PWD:/forest:ro" -w /forest \
    spark-forest:2.4.0 python -Bu -m "$@"
}
offline_forest research.baseline.run 10 > /tmp/forest-timings.csv
python3 -B -m research.baseline.report < /tmp/forest-timings.csv
offline_forest research.baseline.replay > /tmp/forest-replay.jsonl
diff -u research/baseline/replay.jsonl /tmp/forest-replay.jsonl
```

Each timed sequence opens a copy of a saved forest with four places. Two or twelve confirmed expressions have each changed two places. A visitor speaks unfamiliar words, reviews a definition, saves without casting, casts at another clearing and opens its Chronicle. The two-visitor case synchronizes the start of each step at separate places with distinct spell names. The two visitors share the kernel and writer. A warm-up round for each case precedes the measured rounds. The order reverses between rounds.

Times start at the dialogue request and include waiting for the individual cast to settle. Queue time measures submission to worker entry. Other steps have no worker queue. Storage counts completed file replacements and their encoded bytes, including the recovery journal. Only the first row of a simultaneous batch carries its totals. The report divides these totals across requests. These figures describe application work inside Docker. They exclude browser rendering, HTTP transport, process startup, model time and physical disk amplification. Each unexpected response or outcome stops the run.

## Reference run

The [raw timings](timings.csv) contain 300 completed requests in 60 scripted sequences. All expected responses and settled outcomes passed. Each cell below shows median / nearest-rank p95 in milliseconds. The one-visitor rows contain ten observations per action and the paired rows contain twenty. The two observations within a pair share a world. With ten samples the reported p95 is the maximum.

| Starting lessons / events | Visitors | Speak | Review | Save | Cast | Chronicle |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 / 4 | 1 | 15 / 15 | 288 / 303 | 599 / 621 | 21 / 25 | 0.7 / 0.8 |
| 2 / 4 | 2 | 22 / 29 | 477 / 630 | 1,101 / 1,249 | 39 / 69 | 1.4 / 1.6 |
| 12 / 24 | 1 | 15 / 16 | 352 / 400 | 746 / 794 | 22 / 26 | 1.4 / 1.7 |
| 12 / 24 | 2 | 23 / 31 | 564 / 748 | 1,312 / 1,513 | 42 / 44 | 2.6 / 2.8 |

**Decision.** Profile lesson confirmation first if people hesitate or repeat a submission. In the larger paired case the median save took 1.31 seconds. Inspect the [confirmation review](../../game.py) and [kernel draft validation and publication](../../spark.py) separately. Preserve the checks against changed dependencies and the final read-back. The timings cannot attribute latency to a particular internal step.

A solo save replaced three files and a cast replaced five. Mean bytes written per solo cast rose from 16,146 to 77,637. Median cast queue time remained below 0.14 ms across cases. Increase history length independently of vocabulary in a follow-up to separate their effects. This small test gives no production capacity estimate. No model was called and no inference savings were measured.

The host used an Apple M3 Pro running the Linux amd64 image with Python 3.12.16 and Memory Kernel 2.4.0. The benchmark prints a SHA-256 fingerprint of the top-level Python files and the runner since local edits may differ from the Git revision.

- Source fingerprint `89b2a356a48c82dc94d47004bb4ce6692519c2386791589344657668d65684d3`
- Docker image ID `sha256:5104c168bf05b55ed8344302f1d56dd7c2e8693d74a17611ef17ffd3d4177ca0`

## Larger histories

Run `offline_forest research.baseline.run 3 --scale` with the same image. The [larger run](scale.csv) contains 135 timed requests after warm-up. Reproduce the table with `python3 -B -m research.baseline.report < research/baseline/scale.csv`. Times below are medians in milliseconds. Bytes include journal writes.

| Lessons / prior casts | Solo save | Paired save | Solo cast | Solo Chronicle | Mean bytes per solo cast |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 / 4 | 816 | 1,285 | 30 | 0.9 | 17,337 |
| 12 / 24 | 862 | 1,591 | 25 | 1.6 | 84,038 |
| 36 / 72 | 1,231 | 2,050 | 27 | 3.3 | 244,435 |

The writer replaced five files per solo cast at every size. The bytes written grew fourteenfold. Profile persistence and lesson confirmation before optimizing cast interpretation. The run varied history and vocabulary together, used three rounds, and overlapped other local tests. It cannot establish capacity or a reliable tail latency. It measured the development build before later scene and dialogue edits, on x86_64 Python 3.12.16 with Kernel 2.4.0, fingerprint `b24c5ea53b5f6f2631ff1dd4edd4bf0cc300a3609b72e772bd23ee1137c92aef`.

A separate 48-lesson setup stopped at lesson 47. “frost bloom” failed the confirmation read-back even as the first lesson in an empty forest. “frost veil”, “frost song” and “lake bloom” passed. Testing the same words across 24 terrain names exposed a dependence on the implicit location. After the [local reading change](../../game.py), all 48 lessons passed the original read-back check and all 96 setup casts changed their clearing. The timing table remains the earlier 36-lesson run.

## A lesson that outlives a mistake

[Eight recorded casts](replay.jsonl) cover two scripted fixtures. In each, “first glow” works on ordinary ground and ends the forest among branches or hay. The kernel records a world loss. The original lesson remains valid.

After regrowth the script teaches “winter glow” to clear the local hazard and invoke “first glow”. It saves without acting, reopens the forest and verifies the link to the original lesson. The variation works at the site of the loss. The original still works on ordinary ground. The earlier Chronicle chapter stays unchanged.

The script supplies the adaptation. Whether visitors discover it themselves remains an open question.
