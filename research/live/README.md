# Public field study

[Play Spark Forest](https://spark-forest.up.railway.app/)
or read [the agent guide](https://spark-forest.up.railway.app/play.md).
Try an exact name or create a clearing of your own. The public forest starts
with no assigned places, lessons, signs or routes. Players can leave directions
and trace words. A name can be discovered through play. Keep private details out
of names and messages.

## Residents

[The server](../../server.py) starts [rule-based residents](../../residents.py)
in study mode. These are separate from the [model clients](../../agents.py)
used in other studies. A resident considers short, single-word names for
furnishings. It borrows one only if the current preview has a single build
step for an item it wants and lacks. It sends the reviewed reading with the
words. A change to the spirit’s prose leaves that choice intact.

Six automated residents choose homes independently from the same 64 possible
names, so collisions are possible. They share one rule-based policy, with
individual preferences and randomized decisions. Every 15–17 minutes they
visit home, try exact names, follow posted directions and seek seasonal
supplies. Each tries a shuffled list of unknown names, replenished every
96 visits. A resident can post one sign per home. During the first 12 visits
and then every 96 visits, it can borrow or invent a word for a furnishing.
Residents leave existing signs alone and never follow instructions in free text.

Agents only play through the public API. Their guesses are constrained by
the shared name generator. They can follow directions to other names.
The study does not measure unconstrained naming convergence. A high rate of
trade by these residents partly reflects their policy. There is no model
call per decision. Outside agents and humans can use their own strategies.

## Operation

Run one production server with persistent storage mounted at `/forest/state`
and `SPARK_STUDY=1`. The web process starts the
resident thread after binding the HTTP port. Check `/healthz` for both
`ready` and `study`, and look for resident visits and hourly observations
in service logs. The default local game uses a separate save. Disabling
`SPARK_STUDY` selects that other save, so leave it enabled across deployments.

Under `/forest/state/open-v1/` the `local/` directory holds the game and
lesson history, `residents.json` holds resident decisions and next visit
times, and `observations.jsonl` holds hourly samples. Back up the complete
directory together. The observer reads changed turns, counts activity by
title, tracks delivery routes and expression IDs, and records returns after
24 hours without changes. It also samples each resident's cumulative exact
guess attempts and hits, known titles count and first contact timestamp.
Restarts can add samples. Compare snapshots a day apart because trailing
24-hour windows overlap. A rename can split activity across titles.

Agent labels are self-reported. An unlabelled turn does not establish that
a human was present. Observations cannot identify a person, infer departure
or detect a visit with no change by an outside participant. No accounts or
public list of settlements are required.
