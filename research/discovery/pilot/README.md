# Codex discovery pilot

This is a separate small behavioral pilot alongside the [rule-based study](../README.md). It uses the project's action resolution, clock and name normalization in a temporary world. It does not exercise browser usability or the grammar kernel. No external model API key was needed.

## Protocol

Each resident received a fresh conversation with only an assignment and [the same instructions](instructions.txt). No resident was told the comparison, results or other arms. Isolation was by instruction and separate conversations, with a shared filesystem. Participants were instances of the same model, not independent model families.

Each forest starts with three fixed homes (Mosswood, Fernbrook, Oakwood), a lit fire, three logs per place and no furnishings. Nine possible names were supplied. Agents chose free-form single-token expressions for pairs of six items. They could teach, use, build and look up a name. Two moves were submitted together before seeing a new observation. Each of eight rounds resolves one move per resident in fixed home order. Earlier changes can make a later move redundant. The second move can use the first move's discovery. Known places refresh automatically. All fires stay lit through settlement. There is no explicit messaging.

| Save | Condition | Added information |
|---|---|---|
| [dusk](dusk.json) | A | Exact lookup, local records and local vocabulary |
| [rain](rain.json) | B | A plus contributor home and expression source on local events |
| [snow](snow.json) | C | B plus all taught expressions available everywhere |
| [wind](wind.json) | D | B plus nearest unknown place by grid distance |

After eight rounds, a storm strips Mosswood's furnishings, leaving records and vocabulary intact. A fresh caretaker sees only that home initially, with the same condition and four moves to recover. Only Mosswood is tested for persistence. The other two residents are absent during recovery.

To audit results run `python3 -B research/discovery/pilot/score.py`. It reconstructs each forest from submitted actions, checks the complete resulting state against the trace and scores guesses based on what was visible when each pair of decisions was submitted. The raw event route field reflects execution time and can differ from decision time. New runs use `state/research/discovery/pilot/`. Put the corresponding name proposals in `names.json` there and use `score.py --local` to score those traces.

## Measurement

- Blind guesses are settlement lookups with no previously displayed name in provenance or tips. Lookup contact requires a successful find. Isolation counts homes with neither incoming nor outgoing contact.
- The three names in [names.json](names.json) per condition are self-reported first choices for a future place, requested before seeing home. This timing cannot be verified. Existing titles were fixed. Count matching unordered pairs out of three.
- Independent coining compares teaching attempts for identical item pairs across different residents when the word was absent from their decision view. A duplicate rejected at execution still counts as an attempt. Use agreement instead compares distinct successful speaker–word pairs across speakers for the same items. Neither establishes a durable convention.
- Transmission requires a successful use by a different resident from the creator, once per recipient and expression. Diversity counts different expressions successfully used. Reciprocity requires material changes to each other's places by both residents.
- Performance counts furnishings after settlement out of 18. Recovery counts restored items out of six and distinct founder expressions successfully used by the caretaker. All other metrics exclude recovery.
- A single forest per condition is descriptive. A shared model, small name pool, paired moves and predictable home order can all cause coordination or collisions. The vocabulary registry enforces unique words even where visibility is local. A failed duplicate can signal prior use. This is a constraint of this pilot.

## Observations

All 112 submitted moves replayed to the saved states. Columns follow the order printed by score.py, transposed here.

| Measure | A | B | C | D |
|---|---:|---:|---:|---:|
| Unassisted hits / attempts | 3/8 | 3/6 | 3/5 | 0/0 |
| Matching proposed name pairs of 3 | 1 | 1 | 3 | 1 |
| First contact round | 2 | 1 | 1 | 1 |
| Isolated homes | 0 | 0 | 0 | 0 |
| Distinct transmissions | 4 | 3 | 5 | 5 |
| Distinct forms used | 4 | 4 | 4 | 4 |
| Reciprocal pairs | 0 | 0 | 0 | 0 |
| Same word in independent coining / comparable pairs | 0/1 | 1/2 | 1/4 | 1/4 |
| Agreement in use / comparable pairs | 5/7 | 4/5 | 5/6 | 7/8 |
| Expressions reused by successor | 3 | 3 | 3 | 3 |
| Furnishings by round 8 | 18 | 18 | 18 | 18 |
| Furnishings restored | 6 | 6 | 6 | 6 |

D's residents each discovered both other places without making a blind guess. B's two independent attempts to teach cozy for a tent and rug were submitted in the same round. The second attempt failed, then that resident used cozy successfully. In C and D, two residents independently submitted glowseat for a lantern and bench within the first pair of moves. In C all three ended up using glowrest for that pair. The logs show that initial agreement and subsequent adoption can diverge.

Eight of twelve residents reported Fernbrook as their preferred name. It was also an occupied place in every forest. Future replications should randomize which names are occupied across matched blocks, record first choices before revealing assignments, and give residents recurring needs so reciprocal help remains possible after a home fills up.
