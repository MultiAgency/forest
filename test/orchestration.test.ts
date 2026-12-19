// The runners themselves: a failed or misdirected run must never read as a pass,
// and a request the replayer does not understand must write nothing.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { run } from "./run.ts";
import { parse, Usage } from "./replay/options.ts";
import os from "node:os";
import { keep } from "./replay/baselines.ts";
import { Hearing } from "./replay/hearing.ts";
import { filed, type Heard } from "./contracts/shapes.ts";

const root = path.resolve(import.meta.dirname, "..");
const quiet = {stdio:"ignore"} as const;
const node = (code: string) => run(process.execPath, ["-e", code], quiet);

test("a child passes only by exiting with code 0", async () => {
  await node("");
  await assert.rejects(node("process.exit(3)"), /exit code 3 and signal null/);
  await assert.rejects(node("process.exitCode = 1"), /exit code 1/);
  await assert.rejects(node("process.kill(process.pid, 'SIGKILL')"), /exit code null and signal SIGKILL/);
  await assert.rejects(node("process.kill(process.pid, 'SIGTERM')"), /exit code null and signal SIGTERM/);
  await assert.rejects(run("no-such-command-for-spark-forest", [], quiet));
});

const known = ["first-arrival", "undo", "trials"];
test("the replayer's options are understood in full", () => {
  assert.deepEqual(parse([], known), {capture:false, corpus:false, jobs:4, names:[]});
  assert.deepEqual(parse(["undo", "--jobs=2", "trials"], known), {capture:false, corpus:false, jobs:2, names:["undo", "trials"]});
  assert.deepEqual(parse(["--capture", "undo"], known), {capture:true, corpus:false, jobs:4, names:["undo"]});
  assert.deepEqual(parse(["--corpus", "--jobs=1"], known), {capture:false, corpus:true, jobs:1, names:[]});
});

test("a worker count that is not a whole number from 1 is refused", () => {
  for (const jobs of ["--jobs=0", "--jobs=-1", "--jobs=1.5", "--jobs=", "--jobs", "--jobs=two", "--jobs=1e2", "--jobs= 2", "--jobs=02", "--jobs=Infinity", "--jobs=4444"]) {
    assert.throws(() => parse([jobs], known), Usage, jobs);
    assert.throws(() => parse(["undo", jobs], known), Usage, jobs);
  }
});

test("a name the replayer does not know is refused, alone or among known names", () => {
  assert.throws(() => parse(["nonesuch"], known), /No scenario is named “nonesuch”/);
  assert.throws(() => parse(["undo", "nonesuch", "trials"], known), /No scenario is named “nonesuch”/);
  assert.throws(() => parse(["undo.json"], known), Usage);
  assert.throws(() => parse(["undo", "undo"], known), /named twice/);
  assert.throws(() => parse(["--capture=undo"], known), /Unknown option/);
  assert.throws(() => parse(["-j4"], known), /Unknown option/);
});

test("baselines and the corpus are written only by a request that names what it replaces", () => {
  assert.throws(() => parse(["--capture"], known), /Name each scenario to capture/);
  assert.throws(() => parse(["--corpus", "undo"], known), Usage);
  assert.throws(() => parse(["--corpus", "--capture", "undo"], known), Usage);
});

// Everything the replayer could overwrite, as it is on disk now.
function kept() {
  const scenarios = path.join(root, "test/replay/scenarios");
  const files = [path.join(root, "test/contracts/corpus.json"), ...fs.readdirSync(scenarios).map(file => path.join(scenarios, file))];
  return files.map(file => [file, fs.statSync(file).mtimeMs, fs.statSync(file).size]);
}

test("the replayer ends a bad request before it replays or writes anything", () => {
  const before = kept();
  for (const args of [["--jobs=0", "--corpus"], ["--jobs", "--capture", "undo"], ["--capture", "undo", "nonesuch"],
    ["--corpus", "nonesuch"], ["--capture"], ["--corpus", "undo"], ["--jobs=1.5"], ["--help"]]) {
    const ended = spawnSync(process.execPath, ["test/replay/replay.ts", ...args], {cwd:root, encoding:"utf8", timeout:60000});
    assert.equal(ended.status, 2, args.join(" ") + ended.stderr);
    assert.equal(ended.signal, null);
    assert.match(ended.stderr, /node test\/replay\/replay\.ts/, "the usage is shown");
    assert.equal(ended.stdout, "", "nothing was replayed");
  }
  assert.deepEqual(kept(), before);
});

test("the journey runner refuses a journey it does not know", () => {
  const ended = spawnSync(process.execPath, ["test/journeys.ts", "sound", "nonesuch"], {cwd:root, encoding:"utf8", timeout:60000});
  assert.notEqual(ended.status, 0);
  assert.match(ended.stderr, /Unknown journey “nonesuch”/);
  assert.doesNotMatch(ended.stdout, /^ok/m);
});

test("a journey request that is refused leaves no directory behind", t => {
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "spark-runner-test-"));
  t.after(() => fs.rmSync(scratch, {recursive:true, force:true}));
  const ended = spawnSync(process.execPath, ["test/journeys.ts", "nonesuch"], {cwd:root, encoding:"utf8", timeout:60000, env:{...process.env, TMPDIR:scratch}});
  assert.notEqual(ended.status, 0);
  assert.deepEqual(fs.readdirSync(scratch), []);
});

test("a failed capture leaves every baseline byte for byte as it was", t => {
  const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "spark-runner-test-"));
  t.after(() => fs.rmSync(scratch, {recursive:true, force:true}));
  const first = path.join(scratch, "first.json"), second = path.join(scratch, "second.json");
  fs.writeFileSync(first, "the first baseline\n");
  fs.writeFileSync(second, "the second baseline\n");
  const before = [first, second].map(file => fs.readFileSync(file));
  // The first scenario captured well. The second failed, so it has no capture.
  assert.equal(keep(new Map([[first, "a new first baseline\n"]]), 1), 0);
  assert.deepEqual([first, second].map(file => fs.readFileSync(file)), before);
  assert.equal(keep(new Map([[first, "a new first baseline\n"], [second, "a new second baseline\n"]]), 0), 2);
  assert.equal(fs.readFileSync(first, "utf8"), "a new first baseline\n");
  assert.equal(fs.readFileSync(second, "utf8"), "a new second baseline\n");
});

test("an empty set of scenarios verifies nothing, and says so", () => {
  assert.throws(() => parse([], []), /There are no scenarios/);
  assert.throws(() => parse(["--corpus"], []), Usage);
});

// Two forest replies of one structural shape: every field holds the same kind of
// thing, and only one of them names ground the game has.
const corpus: Heard[] = JSON.parse(fs.readFileSync(path.join(root, "test/contracts/corpus.json"), "utf8"));
const sound = corpus.find(reply => reply.endpoint === "forest" && reply.status === 200 && (reply.body as { clearings: unknown[] }).clearings.length)!;
const body = sound.body as { clearings: Record<string, unknown>[] };
const swamp = {...body, clearings:[{...body.clearings[0]!, terrain:"swamp"}, ...body.clearings.slice(1)]};
const good = JSON.stringify(sound.body), bad = JSON.stringify(swamp);

test("a reply is read against the contract even when one of its shape was already heard", () => {
  assert.equal(filed({...sound, body:JSON.parse(bad)}), filed(sound), "the two replies have one shape");
  for (const order of [[good, bad], [bad, good], [good, bad, good], [bad, bad, good]]) {
    const hearing = new Hearing();
    const faults = order.map(text => hearing.hear("forest", 200, text));
    assert.deepEqual(faults.map(fault => fault !== null), order.map(text => text === bad), "each bad reply is refused, in any order");
    assert.equal(hearing.unread.size, 1, "the same fault is reported once");
    assert.deepEqual([...hearing.kept.values()].map(reply => JSON.stringify(reply.body)), [good], "only the readable example is kept");
  }
});

test("a reply that is not JSON, or is a refusal of the wrong shape, is a contract failure", () => {
  const hearing = new Hearing();
  assert.equal(hearing.hear("say", 200, "<html>Bad Gateway</html>"), "say 200: not JSON");
  assert.equal(hearing.hear("forest", 200, ""), "forest 200: not JSON");
  assert.match(hearing.hear("say", 503, '{"reply":7}')!, /^say 503: reply/);
  assert.equal(hearing.hear("say", 503, '{"reply":"The forest needs to restart."}'), null);
  assert.equal(hearing.kept.size, 1);
  assert.equal(hearing.unread.size, 3);
});

test("what is reported about an unreadable reply names fields, never what they held", () => {
  const hearing = new Hearing();
  const secret = "a synthetic private wish";
  const told = {...body, clearings:[{...body.clearings[0]!, terrain:secret, sign:{text:secret, to:7}}], last:{id:secret}};
  const fault = hearing.hear("forest", 200, JSON.stringify(told))!;
  assert.match(fault, /^forest 200: /);
  assert.match(fault, /terrain|sign|last/);
  assert.doesNotMatch(fault, /synthetic|private|wish/);
  assert.doesNotMatch(hearing.overheard("fern's page: Unreadable reply from /api/say: question.mark (InvalidType)"), /synthetic/);
});
