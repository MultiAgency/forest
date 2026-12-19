import { spiritCue } from "./clearing.ts";
import { rand, spiritHome } from "./clearing-model.ts";
import { $, motionPreference } from "./dom.ts";
import { sound } from "./sound.ts";
import type { Model } from "./clearing-model.ts";
import type { Sprig } from "./contract.ts";
import { warned, type Prompt } from "./conversation.ts";

// Keep a fixed touch target around the spirit's resting point as it bobs.
export function spiritPosition(c: Pick<Model, "fire" | "things">) {
  const view=$("view");
  const scale=view.clientWidth/390;
  const [x,y]=spiritHome(c, $("scene").matches(".familiar,.learning"));
  const top=view.clientHeight-(480-y)*scale;
  return {scale,left:view.clientWidth/2+(x-195)*scale,
    top:view.classList.contains("pixi") ? Math.max(30*scale,top) : top};
}

// A short, seeded release of spores when a meaning is recalled. No per-frame work at rest.
export function clearSparks() {
  for (const spark of document.querySelectorAll(".memory-spark")) spark.remove();
}
motionPreference.addEventListener("change",clearSparks);
// The flower still identifies a dangerous spell. Let the spirit hesitate
// without the usual spores or opening notes.
export function recall(sprig: Sprig, home: Pick<Model, "fire" | "things"> | null | undefined, prompt: Prompt) {
  if (warned(prompt)) return;
  if (prompt.mode === "preview") sound?.spell(sprig, "preview");
  if (!home || document.hidden || motionPreference.matches) return;
  const seed = sprig[1];
  const view=$("view");
  const {scale,left,top}=spiritPosition(home);
  for (let i=0;i<13;i++) {
    const k=seed%65521+i, side=rand(k)-.5, size=(1.5+rand(k+47)*1.8)*scale;
    const spark=document.createElement("i");
    spark.className="memory-spark"; spark.setAttribute("aria-hidden","true");
    spark.style.cssText=`left:${left}px;top:${top}px;width:${size}px;height:${size}px`;
    view.append(spark);
    const frames=[0,.25,.5,.75,1].map(t=>{
      const x=side*(34+130*t)+Math.sin(k+t*6)*5, y=-12-(90+45*rand(k+19))*t+65*t*t;
      return {transform:`translate(${x*scale}px,${y*scale}px) scale(${1-t*.6})`,opacity:Math.sin(t*Math.PI)};
    });
    const flight=spark.animate(frames,{duration:850+rand(k+55)*500,delay:rand(k+9)*300,fill:"both"});
    flight.onfinish=flight.oncancel=()=>spark.remove();
  }
}

let lessonTimer: ReturnType<typeof setTimeout> | undefined;
export function celebrate(seed: Sprig | null | undefined, casting = false) {
  if (document.hidden) return;
  // A trial gets its one phrase only if the clearing actually changes.
  if (!casting) sound?.spell(seed, "learn");
  spiritCue({learning:true});
  clearTimeout(lessonTimer);
  lessonTimer = setTimeout(() => { spiritCue({learning:false}); }, 1400);
}

// Each real use sends one pulse through the roots. Pixi has its own version.
export function echoLight() {
  const spirit=$("spirit");
  if (!$("scene").matches(".on:not(.hesitating)") || motionPreference.matches) return;
  spiritCue({echo:performance.now()});
  if (!spirit) return;
  const {e:x,f:y}=new DOMMatrix(getComputedStyle(spirit).transform);
  const group=document.createElementNS("http://www.w3.org/2000/svg","g");
  group.classList.add("echo");
  group.setAttribute("aria-hidden","true");
  group.style.cssText="pointer-events:none;filter:drop-shadow(0 0 3px #ffb64c)";
  spirit.before(group);
  const root=`M-10 399 Q49 390 76 412 T150 434 Q206 413 225 428 T${x} ${y+18}`;
  const paths=[root,"M76 412 Q91 426 89 449 L108 459","M150 434 Q173 445 180 465","M225 428 Q246 447 278 434 L298 441"];
  paths.forEach((d,i)=>{
    const path=document.createElementNS("http://www.w3.org/2000/svg","path");
    for (const [key,value] of Object.entries({d,fill:"none",stroke:"#ffe299","stroke-width":i?1:2,pathLength:1,"stroke-dasharray":"1 1"}))
      path.setAttribute(key,String(value));
    group.append(path);
    const motion=path.animate([{strokeDashoffset:1,opacity:0},{strokeDashoffset:0,opacity:1,offset:.65},
      {strokeDashoffset:-1,opacity:0}],{duration:i?1100:2400,delay:i*290,fill:"both"});
    if (!i) motion.onfinish=()=>group.remove();
  });
}
