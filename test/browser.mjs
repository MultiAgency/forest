// Shared browser actions. Interrupted-turn tests need to submit without waiting for a reply.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { setTimeout as delay } from "node:timers/promises";

export function ready(page, mode) {
  const selector = '#form[aria-busy="false"]' + (mode ? `[data-mode="${mode}"]` : "");
  return page.locator(selector).waitFor();
}

export async function submit(page, text) {
  await page.fill("#text", text);
  await page.press("#text", "Enter");
}

export async function speak(page, text, mode="say") {
  await submit(page, text);
  try {
    await ready(page, mode);
  } catch (cause) {
    throw new Error(`Expected ${mode}. Spirit replied “${await page.innerText("#line")}”`, {cause});
  }
  return page.innerText("#line");
}

const docker = (...args) => execFileSync("docker", args, {encoding:"utf8"}).trim();
const root = path.resolve(import.meta.dirname, "..");

// Copy only the game. The host controls its clock, and the save lives in RAM.
export async function withForest({setup="", env={}}, play) {
  const dir = fs.mkdtempSync(path.join(tmpdir(), "spark-play-"));
  let id, now = 1700000000;
  function advance(seconds) {
    now += seconds;
    fs.writeFileSync(path.join(dir,"next"), String(now));
    fs.renameSync(path.join(dir,"next"), path.join(dir,"clock"));
  }
  try {
    for (const file of fs.readdirSync(root).filter(f => f.endsWith(".py")))
      fs.copyFileSync(path.join(root,file), path.join(dir,file));
    fs.cpSync(path.join(root,"web"), path.join(dir,"web"), {recursive:true});
    fs.mkdirSync(path.join(dir,"state"));
    advance(0);
    const fixture = `
import server, game, actions, world, time, types, pathlib
game.time = actions.time = world.time = types.SimpleNamespace(
    time=lambda: float(pathlib.Path("clock").read_text()), sleep=time.sleep)
${setup}
server.serve()
`;
    id = docker("run","--pull=never","--rm","-d","--platform","linux/amd64",
      "-p","127.0.0.1::8787","-v",dir+":/forest:ro","--tmpfs","/forest/state","-w","/forest",
      "-e","PORT=8787", ...Object.entries(env).flatMap(([k,v]) => ["-e",k+"="+v]),
      ...(process.env.SPARK_TEST_DATA ? ["-e","MK_DATA_DIR="+process.env.SPARK_TEST_DATA] : []),
      process.env.SPARK_TEST_IMAGE || "spark-forest:2.4.0", "python","-Bu","-c",fixture);
    const address = docker("port", id, "8787/tcp");
    assert.match(address, /^127\.0\.0\.1:\d+$/);
    const url = "http://" + address;
    for (let tries=0; ; tries++) {
      const response = await fetch(url+"/healthz", {signal:AbortSignal.timeout(2000)}).catch(()=>null);
      await response?.body?.cancel();
      if (response?.ok) break;
      if (tries>=90 || !docker("ps","-q","--filter","id="+id)) throw Error("Test forest failed to start");
      await delay(1000);
    }
    execFileSync("python3", ["-B","scripts/check_startup.py",url,"--mode","regular"], {cwd:root});
    await play({url, advance, inspect: code => docker("exec",id,"python","-B","-c",code)});
  } finally {
    try {
      if (id && docker("ps","-q","--filter","id="+id)) docker("stop",id);
    } finally {
      fs.rmSync(dir, {recursive:true,force:true});
    }
  }
}

// Screenshots go only to a new directory at an absolute path. A URL or a mistyped
// path then fails before anything is written beside the code.
export function shots(out) {
  if (!out) return async () => {};
  assert(path.isAbsolute(out), "Pass the screenshot directory as an absolute path");
  fs.mkdirSync(out);
  return (page, name) => page.screenshot({path:path.join(out, name+".png")});
}
