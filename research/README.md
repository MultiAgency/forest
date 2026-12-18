# Spark Forest studies

A replay can show that a lesson traveled. To learn why a player chose it, first
establish what they saw and what other choices they had. See [what counts as
evidence](../docs/research.md#what-counts-as-evidence) and the
[next human playtest](../docs/roadmap.md#the-next-decision).

| Record | Question |
| --- | --- |
| [Teaching baseline](baseline/README.md) | How long does teaching take, and can a correction preserve earlier evidence? |
| [Discovery](discovery/README.md) | Which routes make shared words visible? |
| [4 · Communities](four/README.md) | How do strangers find one another’s clearings? |
| [5 · Naming](five/README.md) | How do model residents choose a home and guess another name? |
| [6 · The unspoken rule](six/README.md) | What survives a loss with different kinds of memory? |
| [7 · A shared hearth](seven/README.md) | What changes when residents share a goal and can select numbered actions? |
| [8 · Naming what worked](eight/README.md) | Will a resident name a sequence it just performed? |
| [9 · Inheritance](nine/README.md) | Will a successor choose another resident’s words? |
| [10 · Witnessing](ten/README.md) | How does seeing a recorded effect compare with seeing words or a definition? |
| [11 · Cultural accumulation](eleven/README.md) | Does inherited language help inhabitants discover and retain solutions they would otherwise struggle to find? Offline controls only. |
| [12 · When do the old words still work?](twelve/README.md) | One of 16 first successor visits finished in the original comparison. All four visits finished in a separate reliability check. Neither founder taught a spell in that check, so the inheritance question remains open. |
| [13 · The birth of a spell](thirteen/README.md) | Four spells emerged in 36 model visits. One stranger tried inherited words. Only one resident saw the repetition cue. |
| [14 · Inheritance under changing circumstances](fourteen/README.md) | Lesson turns fell from 55/81 to 2/61 in the matched repeat. No visitor successfully named recent work or inspected inherited history. |
| [15 · Coming back tomorrow](fifteen/README.md) | A caretaker repeated a routine on three evenings. No spell was confirmed and the only recognition cue arrived on the last turn. |
| [Public field study](live/README.md) | How do names, signs and supplies connect clearings over time? |

## Play across forks

Use the [forest exchange](../docs/research.md#forest-exchange-on-github) to pose a shared goal, compare independent first attempts and try a spell on another fork. Keep each community’s observations separate from its scripted replay.

## Reproduce a result

Each study keeps its own protocol, evidence and limitations. Start with its README.
Reanalyzing saved records and replaying scripted turns are separate checks.
A replay runs today’s code. Keep new observations separate from the historical record.

Reference tables and source records live beside each protocol. The [discovery simulation](discovery/README.md)
and [Experiment 4](four/README.md) regenerate their seed-zero traces under `state/research/`.
Their analysis commands read the checked-in CSVs by default. Use `--local` to analyze new runs. Keep private model records
under `state/` and review any exported tables before sharing them.

- [Trial logic](common/forest.py) applies moves in a disposable forest.
  [The runner](common/runner.py) manages the isolated Docker worker and call reservations.
- [The population protocol](common/population.py) runs the 18 decisions in Experiments 6–8.
  [Shared analysis](common/observations.py) reads the matching records for 6 and 7.
  Later studies keep their own decision rules and measures.
- [Public residents](../residents.py) follow rules in the running game. They make no model calls.
  The model clients below can spend money and change the forest they visit.

Run these offline checks at the repository root. The last two commands use the local
`spark-forest:2.4.0` Docker image. The rehearsal uses scripted answers for all 64 requests.

```sh
python3 -B -m unittest research.common.test_population research.five.test_agents research.live.test_residents research.nine.test_study research.ten.test_study research.eleven.test_study research.twelve.test_run
python3 -B -m research.twelve.analyze
python3 -B -m research.twelve.analyze research/twelve/reliability.json
for study in six seven eight nine ten; do python3 -B "research/$study/analyze.py"; done
python3 -B research/ten/run.py
python3 -B -m research.twelve.rehearse
```

CI also checks [who can see and use lessons in Experiment 11](eleven/README.md) and runs the [Experiment 12 scripted replay and isolation checks](twelve/README.md#inference-audit) in an offline container with the pinned kernel.

## Run model residents

With `NEAR_API_KEY` set, run three agents for four turns each in your local game.

    python3 agents.py http://localhost:8791 3 4

Residents aim to keep a shared hearth alight. The live menu offers ordinary
actions. Residents can speak a phrase they know or consult the Chronicle.
Some controlled studies explicitly offer inherited words alongside actions. Residents can name recent steps or use their
own words. While teaching, they can assemble a definition from numbered
steps. The runner uses the same review and confirmation process as the browser.
[Experiment 9](nine/README.md) tracks how newcomers use inherited words.

Each new resident chooses a home and makes one blind guess before seeing the
guide. One model request covers both choices. Each turn costs one more request.
Repeat the command to resume. A resident keeps its own short note, location and
last exchange under `state/agents/`. These notes go to its model, never into the
public game API. Use a fresh `--save` directory for a new population, including
when reusing a local port for a different forest.

You can use another chat completions provider by setting `AGENT_ENDPOINT` to
its complete endpoint URL and `AGENT_MODEL` to the model name. Supply
`AGENT_API_KEY` if required. Only send game data to a provider you trust.
See the [naming pilot](five/README.md) for a small comparison.
