import { $, motionPreference } from "./dom.mjs";
import { clearingModel, memoryModel, carryPose, freshFire, hasFlames } from "./clearing-model.mjs";
import { scene } from "./art.mjs";
import { sound } from "./sound.mjs";

// Paint the first snapshot immediately. Upgrade only the drawing, so loading or
// losing WebGL never resets the conversation, the map or a trip to the pile.
const view = $("scene");
const vector = document.createElementNS("http://www.w3.org/2000/svg", "svg");
vector.setAttribute("viewBox", "0 0 390 480");
vector.setAttribute("preserveAspectRatio", "xMidYMax slice");
vector.setAttribute("aria-hidden", "true");
const cues = {near:true, reduced:motionPreference.matches, familiar:false, learning:false, mood:""};
let grove, loading, painted = true, drawing, displayed, signature, tripFrame;

function fallback(error) {
  const failed = grove;
  grove = null;
  painted = false;
  draw(drawing);
  failed?.destroy();
  console.warn("Using the vector clearing.", error);
}

function load() {
  loading = import("./grove.mjs").then(module => module.createGrove(fallback)).then(renderer => {
    grove = renderer;
    draw(drawing);
    return !!grove;
  }).catch(error => { fallback(error); return false; });
}

// Only the isolated study switches between renderers by hand.
export async function useWatercolor(enabled) {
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

export function spiritCue(change) {
  if (Object.keys(change).every(key => cues[key] === change[key])) return;
  Object.assign(cues, change);
  for (const key of ["familiar","learning"]) view.classList.toggle(key, !!cues[key]);
  view.dataset.mood = cues.mood;
  refresh();
}

export function showClearing(near) {
  cues.near = near;
  view.classList.toggle("on", near);
  refresh();
}

document.addEventListener("visibilitychange", refresh);
motionPreference.addEventListener("change", () => {
  cues.reduced = motionPreference.matches;
  refresh();
});

// Both renderers crop the sides on tall screens. Keep the whole board in view.
let boardShift = 0;
function placeBoard() {
  const w=view.clientWidth, h=view.clientHeight, scale=Math.max(w/390,h/480);
  if (!scale) return 0;
  const center=w/2+(84-195)*scale;
  const left=Math.max(66*scale,center);
  const board=$("board");
  board.style.left=left+"px";
  board.style.bottom=141*scale+"px";
  board.style.width=120*scale+"px";
  board.style.height=Math.max(44,36*scale)+"px";
  return (left-center)/scale;
}
new ResizeObserver(() => {
  if (drawing?.things.includes("sign") && placeBoard() !== boardShift) draw(drawing);
}).observe($("view"));

function draw(c, was) {
  drawing = c;
  const active = painted && grove;
  $("view").classList.toggle("pixi", !!active);
  document.body.classList.toggle("painted", !!active);
  if (!c) { view.replaceChildren(); refresh(); return; }
  boardShift=c.things.includes("sign") ? placeBoard() : 0;
  if (boardShift) c={...c,boardShift};
  const sheet = active ? grove.canvas : vector;
  if (active) {
    try { grove.paint(c, was); }
    catch (error) { fallback(error); return; }
    vector.replaceChildren();
  } else {
    vector.innerHTML = scene(c, was);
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

function moveLog(pose) {
  cues.carry = pose;
  if (painted && grove) return; // The ticker samples the same pose.
  const at = ([x,y]) => `translate(${x}px,${y}px) scale(1.16)`;
  $("spirit").style.transform = at(pose.spirit);
  $("carried").style.transform = at(pose.log) + ` rotate(${pose.tilt}rad)`;
}

export function renderClearing(data, near, prompt) {
  if (!loading) load();
  const c = clearingModel(data, prompt);
  const memory = memoryModel(data);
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
  $("weather").classList.toggle("misty", !!c?.mist);
  $("weather").classList.toggle("northern", !!c?.aurora);
  view.dataset.fire = c?.fire || "";
  view.dataset.lichen = c?.lichen === "green" ? "" : c?.lichen || "";
  view.classList.toggle("with-kettle", !!c?.things.includes("kettle"));
  const tea = c && hasFlames(c) && c.things.includes("kettle");
  view.setAttribute("aria-label", c?.mark
    ? `${c.title || c.name}. ${c.look} Here: ${c.things.join(", ") || "nothing yet"}.${tea ? " The kettle steams." : ""}${c.fire === "cold" ? " The spirit is asleep beside the ashes." : ""}`
    : "A forest clearing with a floating lichen spirit.");
  if (!c) return draw(null);
  const active = was && c.mark && was.mark === c.mark && !document.hidden && !data.over;
  const fresh = active && freshFire(c, was);
  const feed = fresh && was.lit && c.fire === "blazing";
  if (active && c.fed >= was.fed && c.logs > was.logs && data.last?.status === "merged") sound?.gather();

  function finish() {
    cues.carry = null;
    view.classList.remove("carrying");
    const waking = fresh && was.fire === "cold" && hasFlames(c);
    cues.wake = waking && !cues.reduced ? performance.now() : null;
    draw(c, active ? was : undefined);
    if (feed && !document.hidden) sound?.land();
    if (waking) {
      $("spirit")?.classList.add("waking");
      sound?.chime();
    }
  }
  if (!feed || !near || cues.reduced) return finish();

  // Only a new place snapshot can supersede a trip. A new lesson cannot.
  view.classList.add("carrying");
  cues.carry = carryPose(was,c,0);
  draw({...was, logs:c.logs});
  const start = performance.now();
  function travel(now) {
    const progress = Math.max(0, (now-start)/1050);
    if (progress >= 1 || cues.reduced || !cues.near) return finish();
    moveLog(carryPose(was,c,progress));
    tripFrame = requestAnimationFrame(travel);
  }
  tripFrame = requestAnimationFrame(travel);
}
