# Is the idea worth developing?

Use an experiment when a design decision depends on an unresolved question. A known defect with a clear fix can go straight to the [game loop](game-loop.md). In review, propose the experiment only. In playtesting, use the existing build.

## Experiment brief

Fill the first seven lines before building. Keep this in the response or disposable workspace unless the brief calls for a durable record.

~~~text
Question — Which decision could this comparison change?
Intentions — What does one player want? Who might reasonably choose differently?
Preserve — What must both still be able to do?
Experiment — Starting scene, baseline, one variation and any simulated parts.
Observe — What result separates the explanations?
Keep if — What observable improvement would justify development?
Rethink if — Which cost or lost choice would disqualify this version?
Result — What happened in each run? What was left untested?
Decision — Keep, revise, abandon or hold. Why?
Unknown — What evidence would resolve the remaining uncertainty?
~~~

## Isolate the experiment

Use a disposable copy of the current build and fresh saves. Decide which code is disposable and which comparison might become a regression test. Stub unrelated systems only. If the question concerns corrections, actually correct the parent lesson and try the dependent phrase again.

Capture the baseline, reset the scene and vary one condition. Check the alternative in both versions. For human observation, give a neutral goal and record the first choice before help. Label scripted choices and keep predictions about people separate.

## Example — keeping a look

Should a lesson review mention a dependency? Recreate “Two ways to keep a look” in the [research notes](../../../../docs/research.md). Compare the current review with one short line naming the borrowed phrase. Keep the definitions, starting sky and controls fixed across builds.

Check that only the linked review names the dependency, both definitions remain editable, and only the linked version follows a correction. Rethink the line if it implies the independent version can never change or pushes decline out of reach. If the question is whether people can predict the next use, ask for predictions before showing the correction’s effects. Use separate first encounters to avoid teaching the answer.

**Gotcha — a successful demonstration can answer the wrong question.** Two correct outcomes verify propagation. They leave understanding open.

Keep means the idea merits deliberate development. Revise identifies one specific change to test. Abandon retires this version. Hold names the missing evidence, including any need for human observation. Leave experimental code out of production and report the decision.
