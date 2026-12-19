import { $, motionPreference } from "./dom.ts";
import { added, clearingModel, memoryModel, carryPose, freshFire, hasFlames } from "./clearing-model.ts";
import { scene } from "./art.ts";
import { sound } from "./sound.ts";
import type { Memory, Model, Opening } from "./clearing-model.ts";
import type { Forest, Sprig } from "./contract.ts";
import type { Drawing, Prompt } from "./conversation.ts";
import type { createGrove } from "./grove.ts";

type Pose = ReturnType<typeof carryPose>;
// How the spirit holds itself. Both renderers read the same cues.
export type Cues = {
  near: boolean; reduced: boolean; familiar: boolean; learning: boolean; mood: string;
  hesitating: boolean; tuck: number; filamentScale: number;
  carry?: Pose | null; wake?: number | null; echo?: number | null;
} & Partial<Memory>;
type Grove = Awaited<ReturnType<typeof createGrove>>;

// Paint the first snapshot immediately. Upgrade only the drawing, so loading or
// losing WebGL never resets the conversation, the map or a trip to the pile.
const view = $("scene");
const vector = document.createElementNS("http://www.w3.org/2000/svg", "svg");
vector.setAttribute("viewBox", "0 0 390 480");
vector.setAttribute("preserveAspectRatio", "xMidYMax slice");
vector.setAttribute("aria-hidden", "true");
const cues: Cues = {near:true, reduced:motionPreference.matches, familiar:false, learning:false, mood:"",
              hesitating:false, tuck:0, filamentScale:1};
let grove: Grove | null | undefined, loading: Promise<boolean> | undefined, painted = true;
let drawing: Model | null | undefined, displayed: Model | null | undefined, signature: string | undefined, tripFrame = 0;
let previewingSky = false;

function fallback(error: unknown) {
  const failed = grove;
  grove = null;
  painted = false;
  draw(drawing);
  failed?.destroy();
  console.warn("Using the vector clearing.", error);
}

function load() {
  loading = import("./grove.ts").then(module => module.createGrove(fallback)).then(renderer => {
    grove = renderer;
    draw(drawing);
    return !!grove;
  }).catch(error => { fallback(error); return false; });
}

// Only the isolated study switches between renderers by hand.
export async function useWatercolor(enabled: boolean) {
  painted = enabled;
  if (enabled && !loading) load();
  await loading;
  draw(drawing);
  return !!grove;
}

function refresh() {
  if (!grove) return;
  try {
    grove.update(cues, painted && !!drawing && cues.near && !document.hidden);
  } catch (error) { fallback(error); }
}

// One easing curve gathers the tips, folds the rosette and quiets its halo.
// Reversals and renderer changes keep the current pose.
let filamentFrame = 0;
function moveFilaments() {
  cancelAnimationFrame(filamentFrame);
  const from = cues.tuck, tucked = cues.hesitating;
  const to = tucked ? 1 : 0, duration = tucked ? 240 : 360;
  const start = performance.now();
  function step(now: number) {
    const u = cues.reduced || from === to ? 1 : Math.min(1, Math.max(0, (now-start)/duration));
    const ease = tucked ? u*u*(3-2*u) : 1-(1-u)**3;
    cues.tuck = u === 1 ? to : from+(to-from)*ease;
    cues.filamentScale = 1 - .25*cues.tuck;
    view.style.setProperty("--tuck", String(cues.tuck));
    view.style.setProperty("--filament-scale", String(cues.filamentScale));
    if (u < 1) filamentFrame = requestAnimationFrame(step);
  }
  step(start);
}

export function spiritCue(change: Partial<Cues>) {
  if ((Object.keys(change) as (keyof Cues)[]).every(key => cues[key] === change[key])) return;
  const wasHesitating = cues.hesitating;
  Object.assign(cues, change);
  // A fast follow-up can arrive while the last lesson or echo is still glowing.
  if (cues.hesitating) {
    cues.learning = false;
    cues.wake = cues.echo = null;
    view.querySelector(".waking")?.classList.remove("waking");
    view.querySelector(".echo")?.remove();
  }
  if (wasHesitating !== cues.hesitating) moveFilaments();
  for (const key of ["familiar","learning","hesitating"] as const) view.classList.toggle(key, !!cues[key]);
  view.dataset.mood = cues.mood;
  refresh();
}

export function showClearing(near: boolean) {
  cues.near = near;
  view.classList.toggle("on", near);
  refresh();
}

document.addEventListener("visibilitychange", refresh);
motionPreference.addEventListener("change", () => {
  cues.reduced = motionPreference.matches;
  if (cues.reduced) moveFilaments();
  refresh();
});

// Fit the full width of the camp. On tall screens only the distant
// landscape zooms to fill the extra sky above the bottom-aligned stage.
function frameClearing() {
  const scale=view.clientWidth/390;
  if (!scale) return;
  const height=Math.max(480,view.clientHeight/scale);
  const box=`0 ${480-height} 390 ${height}`;
  vector.setAttribute("viewBox",box);
  vector.style.setProperty("--landscape-scale",String(height/480));
  const board=$("board");
  board.style.left=84*scale+"px";
  board.style.bottom=141*scale+"px";
  board.style.width=120*scale+"px";
  board.style.height=Math.max(44,36*scale)+"px";
}
new ResizeObserver(frameClearing).observe(view);

function draw(c: Model | null | undefined, was?: Model | null, opening?: Opening) {
  drawing = c;
  const active = painted ? grove : null;
  $("view").classList.toggle("pixi", !!active);
  document.body.classList.toggle("painted", !!active);
  if (!c) { view.replaceChildren(); refresh(); return; }
  const sheet = active ? active.canvas : vector;
  if (active) {
    try { active.paint(c, was, opening); }
    catch (error) { fallback(error); return; }
    vector.replaceChildren();
  } else {
    vector.innerHTML = scene(c, was, opening);
    if (cues.carry) {
      vector.insertAdjacentHTML("beforeend", `<g id="carried">
        <rect x="-21" y="16" width="42" height="16" rx="6" fill="#945933" stroke="#412918" stroke-width="2"/>
        <path stroke="#643719" stroke-width="2" d="M-13 21h15m-10 6h18"/>
        <ellipse cx="16" cy="24" rx="6" ry="8" fill="#ffc480" stroke="#623a1c" stroke-width="2"/>
        <circle cx="16" cy="24" r="3" fill="#b76d3e"/></g>`);
    }
  }
  Object.assign(sheet.dataset, {place:c.name, heat:c.fire, logs:c.logs});
  if (view.firstChild !== sheet) view.replaceChildren(sheet);
  if (!active && cues.carry) moveLog(cues.carry);
  refresh();
}

// A returning visitor sees the remembered spell open over what it made.
export function rememberSpell(spell: Sprig | null | undefined, thing: string) {
  if (spell && displayed && !cues.carry) draw(displayed, undefined, {spell, things:[thing]});
}

function moveLog(pose: Pose) {
  cues.carry = pose;
  if (painted && grove) return; // The ticker samples the same pose.
  const at = ([x,y]: Pose["spirit"]) => `translate(${x}px,${y}px) scale(1.16)`;
  $("spirit")!.style.transform = at(pose.spirit);
  $("carried")!.style.transform = at(pose.log) + ` rotate(${pose.tilt}rad)`;
}

// A spell names the sprig of the cast that produced this snapshot, if any.
export function renderClearing(data: Forest, near: boolean, prompt?: Prompt | Drawing, spell?: Sprig | null) {
  if (!loading) load();
  const c = clearingModel(data, prompt);
  const memory = memoryModel(data);
  // Even an identical drawing can enter or leave a private review. Fade
  // shared weather changes only, never the return to the live sky.
  const weather = $("weather");
  const privateSky = !!c?.dreamSky.length;
  weather.classList.toggle("fade", !previewingSky && !privateSky);
  previewingSky = privateSky;
  const key = JSON.stringify(c);
  if (signature === key) {
    spiritCue(memory);
    return;
  }
  Object.assign(cues, memory);
  const was = displayed;
  displayed = c;
  signature = key;
  cancelAnimationFrame(tripFrame);
  cues.carry = null;
  view.classList.remove("carrying");
  weather.classList.toggle("misty", !!c?.mist);
  weather.classList.toggle("northern", !!c?.aurora);
  weather.classList.toggle("dream-mist", !!c?.dreamSky.includes("mist"));
  weather.classList.toggle("dream-aurora", !!c?.dreamSky.includes("aurora"));
  view.dataset.fire = c?.fire || "";
  view.dataset.lichen = c?.lichen === "green" ? "" : c?.lichen || "";
  view.dataset.threads = c?.threads === "green" ? "" : c?.threads || "";
  view.classList.toggle("with-kettle", !!c?.things.includes("kettle"));
  const tea = c && hasFlames(c) && c.things.includes("kettle");
  view.setAttribute("aria-label", c?.mark
    ? `${c.title || c.name}. ${c.look} Here: ${c.things.join(", ") || "nothing yet"}.${tea ? " The kettle steams." : ""}${c.fire === "cold" ? " The spirit is asleep beside the ashes." : ""}`
    : "A forest clearing with a floating lichen spirit.");
  if (!c) return draw(null);
  const prior = was && c.mark && was.mark === c.mark && !document.hidden && !data.over ? was : undefined;
  const fresh = prior && freshFire(c, prior);
  const feed = fresh && prior?.lit && c.fire === "blazing";
  if (prior && c.fed >= prior.fed && c.logs > prior.logs && data.last?.status === "merged") sound?.gather();

  const finish = () => {
    cues.carry = null;
    view.classList.remove("carrying");
    const waking = fresh && prior?.fire === "cold" && hasFlames(c) && !cues.hesitating;
    cues.wake = waking && !cues.reduced ? performance.now() : null;
    draw(c, prior, prior && spell ? {spell, things:added(c, prior)} : undefined);
    if (feed && !document.hidden) sound?.land();
    if (waking) {
      $("spirit")?.classList.add("waking");
      sound?.chime();
    }
  };
  if (!feed || !prior || !near || cues.reduced) return finish();

  // Only a new place snapshot can supersede a trip. A new lesson cannot.
  view.classList.add("carrying");
  cues.carry = carryPose(prior,c,0);
  draw({...prior, logs:c.logs});
  const start = performance.now();
  const travel = (now: number) => {
    const progress = Math.max(0, (now-start)/1050);
    if (progress >= 1 || cues.reduced || !cues.near) return finish();
    moveLog(carryPose(prior,c,progress));
    tripFrame = requestAnimationFrame(travel);
  };
  tripFrame = requestAnimationFrame(travel);
}
