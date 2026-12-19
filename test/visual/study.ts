// Local visual fixture. No requests to the keeper or changes to player storage.
import { $ } from "../../web/src/dom.ts";
import { renderClearing, spiritCue, useWatercolor } from "../../web/src/clearing.ts";
import { familiar } from "../../web/src/conversation.ts";
import { fireLine } from "../../web/src/controls.ts";
import { celebrate, echoLight } from "../../web/src/effects.ts";
import { initSound } from "../../web/src/sound.ts";
import type { Clearing, Fire, Forest, Terrain } from "../../web/src/contract.ts";

const tell = (line: string) => { $("line").textContent = line; };

const c: {name: string; mark: string; title: string; terrain: Terrain; look: string; things: string[]; logs: number; fire: Fire; lit: boolean}={name:"pine clearing",mark:"study",title:"Rowan",terrain:"pines",look:"The old pines are still.",
  things:["fire pit","kettle","log pile"],logs:3,fire:"burning",lit:true};
// The study draws one hand-made place: only the fields the drawing reads.
const place = () => ({...c}) as unknown as Clearing;
initSound(() => ({over:undefined, hearth:c}));
$("text").oninput = () => {
  const known = familiar($("text").value, ["tend the fire"]);
  $("text").classList.toggle("familiar", known);
  spiritCue({familiar:known});
};
$("where").hidden=true;
$("news").textContent="Clearing study";
$("scene").classList.add("on");
$("choices").hidden=false;
document.body.classList.add("study");

$("form").onsubmit=e=>{
  e.preventDefault();
  tell($("text").classList.contains("familiar")?"I remember those words.":"Try “tend the fire” in this study.");
};
// This fixture is ready immediately and never waits for a game snapshot.
$("form").setAttribute("aria-busy", "false");
$("text").disabled=false;
$("text").setAttribute("aria-label","Try a familiar spell");
$("text").placeholder="Try “tend the fire”";
$("send").disabled=false;
$("send").textContent="Recall";
function show(level: Fire) {
  c.fire=level;
  c.lit=level!=="cold";
  $("job").textContent=fireLine(place(), {mode:"say", value:""});
  renderClearing({you:c.name, clearings:[place()]} as unknown as Forest, true);
  tell({blazing:"Listen to the logs crackle.",burning:"The kettle is singing. We have time to stay a while.",
    embers:"A few coals still glow. I remember “tend the fire”.",cold:"Your spirit curls up beside the ashes."}[level]);
}
for(const [label,action] of [
  ["Blazing",()=>show("blazing")],["Burning",()=>show("burning")],["Embers",()=>show("embers")],
  ["Cold",()=>show("cold")],["Learn",()=>{celebrate(undefined);tell("I’ll remember “tend the fire”.");}],
  ["Echo",()=>{
    echoLight();
    tell("Someone used words from Rowan in the birch clearing.");
  }]
] as const) {
  const b=document.createElement("button");
  b.textContent=label;
  b.onclick=action;
  $("picks").append(b);
}
show("burning");

const toggle = document.createElement("button");
toggle.id = "compare";
$("view").append(toggle);
async function select(enable: boolean) {
  toggle.disabled = true;
  const available = await useWatercolor(enable);
  toggle.disabled = !available;
  toggle.textContent = available ? (enable ? "PixiJS ⇄" : "SVG ⇄") : "SVG only";
  toggle.setAttribute("aria-label", available ? "Switch to "+(enable?"SVG":"PixiJS") : "SVG only");
}
toggle.onclick = () => select(!$("view").classList.contains("pixi"));
select(true);
