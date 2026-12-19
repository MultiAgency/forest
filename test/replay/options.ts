// What the replayer was asked to do, checked in full before anything runs.
// A request it does not understand ends there: nothing is replayed, and no
// baseline or corpus is written.
export interface Options {
  readonly capture: boolean;
  readonly corpus: boolean;
  readonly jobs: number;
  readonly names: readonly string[];
}

export class Usage extends Error {}

export const USAGE = `node test/replay/replay.ts [name…]             verify the recorded baseline
node test/replay/replay.ts --capture name…        record what each step shows
node test/replay/replay.ts --corpus               verify every scenario, then renew test/contracts/corpus.json
  --jobs=N   forests to run at once, a whole number from 1 (default 4)`;

export function parse(args: readonly string[], known: readonly string[]): Options {
  // With nothing to replay, nothing was verified.
  if (!known.length) throw new Usage("There are no scenarios in test/replay/scenarios.");
  let capture = false, corpus = false, jobs = 4;
  const names: string[] = [];
  for (const arg of args) {
    if (arg === "--capture") capture = true;
    else if (arg === "--corpus") corpus = true;
    else if (arg === "--jobs" || arg.startsWith("--jobs=")) {
      const value = arg.slice("--jobs=".length);
      if (!/^[1-9][0-9]{0,2}$/.test(value)) throw new Usage(`--jobs needs a whole number from 1, as in --jobs=4. Got “${arg}”.`);
      jobs = Number(value);
    } else if (arg.startsWith("-")) throw new Usage(`Unknown option “${arg}”.`);
    else if (!known.includes(arg)) throw new Usage(`No scenario is named “${arg}”. There are: ${known.join(", ")}.`);
    else if (names.includes(arg)) throw new Usage(`“${arg}” is named twice.`);
    else names.push(arg);
  }
  // A baseline is recorded one named scenario at a time, so it is read before it is kept.
  if (capture && !names.length) throw new Usage("Name each scenario to capture.");
  // The corpus is what every scenario heard. Part of a run would silently drop the rest.
  if (corpus && (capture || names.length)) throw new Usage("--corpus replays every scenario against its baseline. Leave out names and --capture.");
  return {capture, corpus, jobs, names};
}
