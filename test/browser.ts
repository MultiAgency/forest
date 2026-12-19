// Shared browser actions. Interrupted-turn tests need to submit without waiting for a reply.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import type { Page } from "playwright";
import type { Mode } from "../web/src/conversation.ts";

// What a script may ask of its forest. Every part is optional.
export interface ForestOptions {
  // Python run after the game is imported and its clock replaced.
  readonly setup?: string;
  // Environment for the server, beside PORT.
  readonly env?: Readonly<Record<string, string>>;
  // The Python statement that starts serving.
  readonly serve?: string;
  // Keep the save on disk, so restart() finds it again.
  readonly disk?: boolean;
}

// The running forest, as a script holds it.
export interface ForestHandle {
  readonly url: string;
  readonly dir: string;
  readonly advance: (seconds: number) => void;
  readonly restart: () => Promise<void>;
  readonly running: () => boolean;
  readonly inspect: (code: string) => string;
}

export type Play = (forest: ForestHandle) => Promise<void>;
export type Shoot = (page: Page, name: string) => Promise<Buffer | void>;

export function ready(page: Page, mode?: Mode): Promise<void> {
  const selector = '#form[aria-busy="false"]' + (mode ? `[data-mode="${mode}"]` : "");
  return page.locator(selector).waitFor();
}

export async function submit(page: Page, text: string): Promise<void> {
  await page.fill("#text", text);
  await page.press("#text", "Enter");
}

export async function speak(page: Page, text: string, mode: Mode="say"): Promise<string> {
  await submit(page, text);
  try {
    await ready(page, mode);
  } catch (cause) {
    throw new Error(`Expected ${mode}. Spirit replied “${await page.innerText("#line")}”`, {cause});
  }
  return page.innerText("#line");
}

const docker = (...args: string[]) => execFileSync("docker", args, {encoding:"utf8"}).trim();
const root = path.resolve(import.meta.dirname, "..");
const image = process.env.SPARK_TEST_IMAGE || "spark-forest:2.4.0";

// Copy only the game. The host controls its clock, and the save lives in RAM.
// With disk, the save lives in the temporary directory instead and survives
// restart(), which stops the server and starts another on the same port.
export async function withForest({setup="", env={}, serve="server.serve()", disk=false}: ForestOptions, play: Play): Promise<void> {
  const dir = fs.mkdtempSync(path.join(tmpdir(), "spark-play-"));
  let id: string | undefined, url!: string, now = 1700000000;
  function advance(seconds: number) {
    now += seconds;
    fs.writeFileSync(path.join(dir,"next"), String(now));
    fs.renameSync(path.join(dir,"next"), path.join(dir,"clock"));
  }
  const running = () => !!(id && docker("ps","-q","--filter","id="+id));
  async function start(port="") {
    const fixture = `
import server, game, actions, world, time, types, pathlib
game.time = actions.time = world.time = types.SimpleNamespace(
    time=lambda: float(pathlib.Path("clock").read_text()), sleep=time.sleep)
${setup}
${serve}
`;
    id = docker("run","--pull=never","--rm","-d","--platform","linux/amd64",
      "-p",`127.0.0.1:${port}:8787`,"-v",dir+":/forest:ro",
      ...(disk ? ["-v",path.join(dir,"state")+":/forest/state"] : ["--tmpfs","/forest/state"]),"-w","/forest",
      "-e","PORT=8787", ...Object.entries(env).flatMap(([k,v]) => ["-e",k+"="+v]),
      ...(process.env.SPARK_TEST_DATA ? ["-e","MK_DATA_DIR="+process.env.SPARK_TEST_DATA] : []),
      image, "python","-Bu","-c",fixture);
    const address = docker("port", id, "8787/tcp");
    assert.match(address, /^127\.0\.0\.1:\d+$/);
    url = "http://" + address;
    for (let tries=0; ; tries++) {
      const response = await fetch(url+"/healthz", {signal:AbortSignal.timeout(2000)}).catch(()=>null);
      await response?.body?.cancel();
      if (response?.ok) break;
      if (tries>=90 || !running()) throw Error("Test forest failed to start");
      await delay(1000);
    }
  }
  async function restart() {
    assert(disk, "Only a forest saved to disk can restart");
    if (running()) docker("stop",id!);
    await start(new URL(url).port);
  }
  try {
    for (const file of fs.readdirSync(root).filter(f => f.endsWith(".py")))
      fs.copyFileSync(path.join(root,file), path.join(dir,file));
    fs.cpSync(path.join(root,"web"), path.join(dir,"web"), {recursive:true});
    fs.mkdirSync(path.join(dir,"state"));
    advance(0);
    await start();
    execFileSync("python3", ["-B","scripts/check_startup.py",url,"--mode","regular"], {cwd:root});
    await play({url, dir, advance, restart, running, inspect: code => docker("exec",id!,"python","-B","-c",code)});
  } finally {
    try {
      if (running()) docker("stop",id!);
      // On Linux a save on disk belongs to the server's user, so the image removes it.
      if (disk) docker("run","--pull=never","--rm","--platform","linux/amd64","-v",dir+":/forest",image,"rm","-rf","/forest/state");
    } finally {
      fs.rmSync(dir, {recursive:true,force:true,maxRetries:5,retryDelay:200});
    }
  }
}

// Screenshots go only to a new directory at an absolute path. A URL or a mistyped
// path then fails before anything is written beside the code.
export function shots(out: string | undefined): Shoot {
  if (!out) return async () => {};
  assert(path.isAbsolute(out), "Pass the screenshot directory as an absolute path");
  fs.mkdirSync(out);
  return (page, name) => page.screenshot({path:path.join(out, name+".png")});
}
