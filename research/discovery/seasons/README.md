# Six seasons of Spark Forest

A second Codex pilot following the [short settlement experiment](../pilot/README.md). The question is whether people with recurring needs and complementary supplies use each other's words and return each other's help.

## Design

Four isolated forests, three founding Codex conversations per forest, then a fresh caretaker at the first home. Each participant received only an assignment and the same [player instructions](instructions.txt) in a fresh conversation. Views were isolated by the runner and instructions on a shared filesystem. Participants used the same model. The unit for comparing conditions is the forest. There is only one forest per condition.

| Trace | Condition | Visibility |
|---|---|---|
| [jade](jade.json) | A | Exact names, local Chronicle and local vocabulary |
| [rust](rust.json) | B | A plus contributor home and source of used expressions |
| [pearl](pearl.json) | C | B plus immediate access to every taught expression |
| [slate](slate.json) | D | B plus nearest undiscovered title by Manhattan distance, ties in settlement order |

All founders submitted three ranked, distinct choices from 64 possible names before seeing the forest. Lower seat numbers win ties. No directory is available. From season three the first resident sees the second clearing's title on driftwood in all conditions. This common clue ensures one possible path to contact. An exact lookup is still required. Names and strategies vary between forests. Names are an outcome as well as a possible confound.

### Resources and time

Six seasons of three submitted actions each. Players decide a whole season at once. Their actions are interleaved, rotating first seat each slot and each season. The first season's materials are two timber and one cloth for seat zero, two cloth and one seed for seat one, two seed and one timber for seat two. Materials rotate by one each season. Unused supplies expire. Fire stays safe. Only knowledge and records survive to the next season.

One unit builds one item or, with an expression, the corresponding pair. The three pairs are bench and lantern, tent and rug, flowers and sign. Teaching costs a move. Words have a numeric home suffix for disambiguation, excluded when comparing forms. A find grants access to a place's history and expressions. An effective use makes a word available at the receiving place. Agents can act on their own earlier moves within a batch. Stock is charged only for an effective build. Identical item pairs cannot be earned twice in a season.

Each home can earn four of six items on its own. All six require help. Across three homes the theoretical ceiling is 18 items each season, 108 over the study. Setup and discovery consume actions, so the ceiling is a scale, not a feasible starting-season target. The rotating materials preserve a fixed direction for efficient surplus donations (0 to 1, 1 to 2, 2 to 0). A cooperative cycle can succeed without any two people reciprocating directly. The seventh season gives one new caretaker only three moves and one unit of each material to restore the first home. Others are absent.

This is an offline experiment using Spark Forest's name normalization, terrain, action resolution and change detection. Seasons, materials, visibility and expression handling live in [the pilot runner](play.py). This does not measure live server behavior, grammar parsing or browser usability.

## Audit and measures

Run `python3 -B research/discovery/seasons/score.py` to regenerate [results.csv](results.csv). It reconstructs all choices from the traces and asserts complete state equality, the move count, stock limits and credited item counts. New runs use `state/research/discovery/seasons/`. Use `score.py --local` to score those traces. The logs preserve all name rankings and submitted moves.

- Name agreement counts same first choices among three unordered pairs per forest. Lookups classify explicit exposure at submission as inscription, provenance, nearby or otherwise blind. Previously found places do not count as new. Guesses can reflect general prior knowledge. A backup name being unavailable may also hint at occupancy.
- Contact is a successful exact lookup by action slot (three per season). Isolation means no incoming or outgoing lookup. Undiscovered means no incoming lookup. No visits means no material contribution from others.
- A transmission is a distinct creator-specific expression used effectively by a different resident. Away from source additionally requires using it outside the inventor's home. Diversity counts different used surface forms, ignoring numeric IDs. Coining agreement compares taught forms within a material across founders when the word was absent from their season-start view. Usage agreement compares distinct speaker–form combinations across speakers for the same material. These are lexical measures within fixed meanings.
- Reciprocity counts resident pairs contributing items both ways over six seasons. An exploratory cycle measure counts seasons when all three directed surplus donations occurred. Visitor items count actual additions outside home. Missing-material items are the subset the recipient had no stock type for at season start.
- Performance counts items at each season end. Complete counts fully equipped home-seasons of 18. Recovery counts items rebuilt at the first home and distinct founder expressions successfully used by its new caretaker, including the subset created elsewhere. Records remain readable. Successful reuse is evidence of accessible knowledge, not unaided recall.

## Results

All 228 actions replayed to the saved states. Values exclude caretaker actions except in the last three rows.

| Measure | A | B | C | D |
|---|---:|---:|---:|---:|
| First-choice name matches / 3 pairs | 0 | 1 | 1 | 0 |
| Blind hits / attempts | 2/4 | 2/6 | 2/4 | 0/0 |
| Inscription / provenance / nearby hits | 1 / 0 / 0 | 1 / 1 / 0 | 1 / 2 / 0 | 0 / 0 / 6 |
| First contact slot / 18 | 9 | 3 | 3 | 3 |
| Isolated homes | 0 | 0 | 0 | 0 |
| Homes nobody else discovered | 1 | 0 | 0 | 0 |
| Transmissions | 4 | 1 | 6 | 6 |
| Transmissions used outside source | 0 | 1 | 5 | 6 |
| Forms used | 8 | 8 | 4 | 3 |
| Independent coining agreement | 1/9 | 1/9 | 1/2 | no comparable pairs |
| Usage agreement, seasons 1–3 | 1/9 | 2/9 | 8/11 | 7/7 |
| Usage agreement, seasons 4–6 | 6/18 | 1/9 | 8/11 | 9/9 |
| Two-way contributing pairs | 1 | 0 | 0 | 0 |
| Seasons with three-way giving | 0 | 1 | 3 | 4 |
| Items added by visitors | 12 | 12 | 20 | 26 |
| Of those, items needing unavailable material | 10 | 12 | 20 | 26 |
| Item totals in season order | 7, 11, 12, 14, 16, 16 | 6, 8, 12, 14, 16, 16 | 6, 12, 12, 16, 18, 18 | 6, 9, 16, 18, 18, 18 |
| Total out of 108 | 76 | 72 | 82 | 85 |
| Complete home-seasons out of 18 | 5 | 5 | 9 | 11 |
| Inherited expressions used | 3 | 3 | 3 | 3 |
| Of those, originally taught elsewhere | 0 | 0 | 1 | 2 |
| Items recovered / 6 | 6 | 6 | 6 | 6 |

Six of twelve founders ranked Willowbrook first. All four forests contained it. This shared preference may have made guessing easier than the size of the namespace suggests.

In A, nobody found Willowglen despite its resident helping Mossbrook for three seasons. In B, Fernhaven contributed timber to Willowbrook in season five. Mossvale's resident saw Fernhaven in Willowbrook's records, looked it up and supplied timber there in season six. In C and D, all three homes reached full supply for at least the last two seasons. In D, three expressions sufficed for the entire population and all six directed lookups used tips.

The shared prompt, correlated model preferences and fixed surplus direction limit generalization. Single runs cannot establish a ranking. A stronger comparison would repeat each exact name assignment under all four conditions with fresh players and randomize which seat has each supply bundle across seasons, keeping those permutations matched between conditions. This would separate the effects of information, title popularity and the opportunity to reciprocate.
