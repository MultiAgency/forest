# Spark Forest

*A living chronicle of language, fire, and memory.*

Tell the lichen spirit the name of a clearing. Try “Mosslight”. If the place
exists, you step into it. If it’s new, choose **Create** or try another name.
Anyone who finds the clearing can tend its fire, rearrange it, rename it and
teach the spirit. You can return from any browser by remembering a name.

## What will become of these woods?

Try “plant flowers”, then “let’s call that hello”. The spirit checks its
understanding. Say **yes** to share the spell, **no** to let it go, or tell
the spirit what you meant. Remembering a demonstration never repeats it.
When someone says “hello” in another clearing, flowers can greet them.

If the spirit asks for a definition, type your own or open **Ideas** and tap steps in order.
Say “yes” to remember it for the whole forest and try it here.
Now someone else can use those words, even in another clearing. Tap the spirit to
hear what it sees. Open **Spells** in the
Chronicle to explore what people taught or cast here. Tap a spell to hear what it
would do here. **Cast** puts it to work.

If a definition needs work, say “edit” to bring it back. If someone else takes
the name while you’re inventing a phrase, choose a new name and keep your definition.
With session storage available, reloading the same tab restores your unfinished
lesson, including any steps you tapped. Review it again before sharing. If you lost
the reply to “yes, try it”, check the clearing and Chronicle first. The lesson
may already have been shared.

The spirit keeps commands like “trace moon glow” and “bring flowers from Rowan”
available to everyone. If an older lesson shares those words, typing them shows
what the lesson would do. Choose **Use lesson**, choose the command or cancel.
Nothing happens until you choose.

**Undo** appears beside the fire status after you change the clearing. Use it
once while your turn is still the latest here. Leaving the clearing or reloading
ends the offer. Everyone sees the clearing restored. The spirit keeps the lesson.

To build on someone’s words, include them in your definition.
Give your version a name, add a step and review it before sharing. Both versions
remain available.

Look up a clearing by name to see what someone’s words changed there. Preview
the expression at home to see what it would do here. The [player guide](docs/playing.md)
covers signs, supplies, the fire, the Living Chronicle and giving a look or ritual a name.

For conduct concerns, open [Living Chronicle → Report](docs/playing.md#report-a-concern).
For gameplay feedback, choose [Wish](docs/playing.md#wish), the shooting
star in the upper right, to send a private note to the people running that forest.

## Community

The [Code of Conduct](CODE_OF_CONDUCT.md) covers players, contributors and
people running autonomous agents. See [how to report a concern privately](CODE_OF_CONDUCT.md#reporting-an-issue).

Maintainers can [withdraw reported wording](docs/architecture.md#withdraw-reported-wording)
or [retire a spell and erase sensitive text](docs/architecture.md#offline-maintenance).

## Run locally

With Docker, Python 3 and Node 26.15 or later in the 26 line installed, run `./run.sh`
and open http://localhost:8791. The first run installs the pinned build tools with
`npm ci --ignore-scripts`, builds the page's modules, then builds the standalone image,
downloads the language data and runs the kernel tests. Later runs use that image with the current code mounted read-only
and a writable `state/` directory. Use `./run.sh stop` to stop the local game.

The game and Living Chronicle require **Bonfires Memory Kernel 2.4.0**. The
[Dockerfile](Dockerfile) installs the [release commit](https://github.com/Bonfires-ai/memory-kernel/tree/ec2c3fd879035fbe4d311ff79009dd4c1387a0d2)
directly with its FCG bridge. [Startup](kernel_runtime.py) checks the installed
version before opening a save. The Linux x86-64 engine also runs on Docker Desktop
with Rosetta on Apple Silicon. No sibling checkout or separate engine image is needed.

To rebuild and run the packaged game with its own named volume, stop the local
game first if it’s using port 8791.

    docker build --platform linux/amd64 -t spark-forest:2.4.0 -t spark-forest .
    docker run --rm --platform linux/amd64 -p 127.0.0.1:8791:8787 -v spark-forest-local:/forest/state spark-forest:2.4.0

After changing Python, restart to load the new code. With PixiJS prepared, run
`python3 -B scripts/check_startup.py http://127.0.0.1:8791 --mode regular` to verify the kernel
version, mode, worker, web assets, agent guide and forest API without creating a clearing.

The spirit reads words through Memory Kernel. Previews and moves follow the same local
rules. Only optional model residents and model-backed studies need a provider key.
Agents use the same public moves as players. See the [local move reference](web/play.md),
[public agent guide](https://spark-forest.up.railway.app/play.md) or
[model resident instructions](research/README.md#run-model-residents).

## Working on the game

- [Architecture and operations](docs/architecture.md) follows a turn through the browser,
  grammar, world and Chronicle. It also covers saves, verification, visual studies and hosting.
- [Play across forks](docs/research.md#forest-exchange-on-github) by giving other forests a
  shared goal. Offer a spell, see where it fails and bring back a variation.
- [Study records](research/README.md) connect each research question to the protocol and evidence.
- Run `python3 -B test.py` and `npm test` for the offline game tests.
  CI uses Python 3.12 and Node 26.

The browser modules are TypeScript in [web/src](web/src). `./run.sh` and the Dockerfile build
them. After editing one, run `./run.sh` again: it rebuilds
the modules and restarts the game, which lists its files once at startup.

| Command | What it checks |
| --- | --- |
| `npm ci --ignore-scripts` | Installs the pinned toolchain. Only [Effect](https://effect.website) reaches the page. |
| `npm run typecheck` | Strict TypeScript over the page, tests and scripts. |
| `npm run build` | Writes `web/*.mjs` from `web/src`. |
| `npm test` | Unit, contract, moderation and request tests. |
| `npm run test:property` | Generated conversations and drawings, with fast-check. |
| `npm run test:python` | The offline Python suites. |
| `npm run test:invariants` | Generated forests, with Hypothesis. First `pip install -r requirements-dev.txt`. |
| `npm run test:replay` | Recorded scenarios against their baseline and the live server against the contract, in disposable forests. |
| `npm run test:browser` | Every browser journey in Chromium, then one visit in Chromium, Firefox and WebKit. |
| `npm run test:a11y` | Accessibility on phone and desktop, in Chromium. |
| `npm run verify` | All of the above, in that order. |

`npm test` and the invariants need `python3` on the path. Replay, the journeys and the
accessibility check also need:

- Docker and a game image built from this tree: `docker build --platform linux/amd64 -t spark-forest:2.4.0 .`
  Set `SPARK_TEST_IMAGE` to use another tag. Rebuild it after `npm run build` changes a module.
- `web/pixi.min.mjs`, from `python3 scripts/prepare_pixi.py`.
- `npx playwright install chromium firefox webkit`.

[Architecture](docs/architecture.md#verification) explains each layer and how to replay a failure.

## Planning

[Product strategy](docs/strategy.md) · [Playtest and development plan](docs/roadmap.md) · [Research context](docs/research.md)

The [current playtest](docs/roadmap.md#the-next-decision) asks whether a visitor’s change makes a place more rewarding to return to. [Try a fresh or returning browser](.agents/skills/spark-forest/references/playtest.md#hand-the-choice-to-a-player) in a disposable forest.

Use the [Spark Forest skill](.agents/skills/spark-forest/SKILL.md) with the [reusable prompt](docs/metaprompt.md) for one review, playtest or development pass. The next pass can start from a short brief grounded in what you found.

## Origins

Bonfires’ [Construction Games](https://github.com/Bonfires-ai/construction-games)
explores how to build a world through conversation. Spark Forest asks what
happens when someone else inherits your words. If “hello” plants flowers,
another player can add a lantern and call the whole ritual “welcome home”.

[Bonfires’ Living Chronicle](https://github.com/Bonfires-ai/living-chronicle)
inspired the notes in the margins and the botanical seal that closes each chapter.
Open **Spells → Follow these words** in the book to trace a spell from its first lesson
to the clearings it changed. Tap a passage to see what the words meant there.

The spirit reads with the [Bonfires](https://bonfires.ai) Memory Kernel (Fluid Construction Grammar, no LLM).
[Spark](spark.py) uses `spark` as the forest ID for the shared grammar. Each save directory holds its own grammar and history.

Spark Forest draws inspiration from the essay
["Lighting the Dark Forest"](https://ataxia123.github.io/lighting-the-dark-forest/)
by [Plat0x.eth](https://x.com/at0x_eth).
