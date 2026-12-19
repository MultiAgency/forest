import { showClearing } from "./clearing.ts";
import { $, wait, motionPreference } from "./dom.ts";
import { esc, tree, flame, coals, many, sprig } from "./art.ts";
import { rand, hasFlames, logCount, freshFire } from "./clearing-model.ts";
import { data, mine } from "./session.ts";
import { sound } from "./sound.ts";
import type { Point } from "./clearing-model.ts";
import type { Clearing, Forest, Mark } from "./contract.ts";
import type { Conversation } from "./conversation.ts";

export type MapOptions = {
  readonly conversation: Conversation;
  readonly refresh: (find?: string) => Promise<Forest | undefined>;
  readonly invalidate: () => void;
  readonly preview: (words: string) => unknown;
  readonly enter: (title: string) => unknown;
  readonly supply: (words: string) => unknown;
  readonly tell: (line: string) => void;
};
export type ForestMap = ReturnType<typeof createMap>;

// A clearing where the map draws it, and the group that holds its one glade.
type Placed = Clearing & { readonly plot: Point };
type Slot = SVGGElement & { readonly firstElementChild: SVGGElement | null };
type Focusable = HTMLElement | SVGElement;

export function createMap({conversation, refresh, invalidate, preview, enter, supply, tell}: MapOptions) {
  const drawn: Record<string, { key: string; g: Slot; c: Placed }> = {};
  let burning = false;
  let selected: Mark | null=null, missing="", searching=false, mapMessage="", mapRevision=0;
  let mapOpener: Focusable | null=null;
  function clearResult() {
    selected=null;
    missing=mapMessage="";
    clearDiscovery();
  }
  function resetLookup() {
    clearResult();
    $("query").value="";
  }
  const selectedPlace=()=>data?.clearings.find(c=>c.mark && c.mark===selected);
  const fireReport: Record<string, string>={blazing:"The fire is blazing.",burning:"The fire burns steadily.",embers:"Only glowing embers remain.",cold:"The ashes are cold."};
  const reportFor=(c: Clearing)=>c.fire && fireReport[c.fire] || "No fire here yet.";
  /* Show the current clearing and the result of the latest lookup. */
  const X = (c: Placed) => c.plot[0], Y = (c: Placed) => c.plot[1];
  function shown(): Placed[] {
    const places=data!.clearings.filter(c=>c.title && (c.name===data!.you || c.mark===selected));
    const rows=Math.ceil(places.length/2);
    return places.map((c,i)=>{
      const x=i===places.length-1 && i%2===0 ? 195 : 100+i%2*190;
      const y=74+144*Math.floor(i/2)+72*Math.max(0,3-rows);
      return {...c,plot:[x,y]};
    });
  }
  const LAND: Record<string, string> = {
    pines: tree(-63, 1, 1.46, "#103532") + tree(-47, 7, 1.04, "#1e5041") + tree(62, 3, 1.34, "#123d34") + tree(48,-6,.86,"#27614c"),
    birch: [-60, 62, -48].map((x, i) => `<path stroke="#e6ebe2" stroke-width="5" d="M${x} ${6 + i * 9}v-38"/><path stroke="#34413c" stroke-width="5" stroke-dasharray="2 8" d="M${x} ${3 + i * 9}v-34"/><circle cx="${x}" cy="${-38 + i * 9}" r="14" fill="#6d9a62"/>`).join(""),
    meadow: `<path d="M-62 0q-4-14-11-18M-61 0q0-16 5-25M50-5q0-19 8-23M51-4q5-14 13-12" stroke="#8aab79" stroke-width="2" fill="none"/>
      <path d="M-74-18l-3-5 7 2zM-56-25l-2-6 7 3zM58-28l1-6 5 5zM64-16l2-6 4 6z" fill="#edc293"/>`, ridge: `<path fill="#5d6f7d" d="M-74 8l16-38 12 14 10-22 18 46z"/><path fill="#77899a" d="M36 4l14-30 22 32z"/>`,
    river: `<path fill="none" stroke="#4b8fb5" stroke-width="15" stroke-linecap="round" d="M-72-14C-40-34-14-22 12-32S52-40 74-26"/><path fill="none" stroke="#a8d4e6" stroke-width="2" stroke-dasharray="12 16" d="M-66-15C-40-32-14-20 12-30S52-38 70-26"/>`,
    barn: `<path fill="#7c3b2e" d="M-66 4v-32l24-18 24 18v32z"/><path fill="#3a1a15" d="M-52 4v-22h20v22z"/><path stroke="#a65a45" stroke-width="3" fill="none" d="M-70-26l28-21 28 21"/>` };
  const THING: Record<string, string> & { "log pile"?: (count: number) => string } = {
    stones: [[-19, 8], [-12, 15], [0, 18], [12, 15], [19, 8]].map(([x, y]) => `<ellipse cx="${x}" cy="${y}" rx="6" ry="4.5" fill="#a9b4b8"/>`).join(""),
    "fire pit": `<path stroke="#5a3a22" stroke-width="5" stroke-linecap="round" d="M-11 11l22-6M-11 5l22 6"/>`,
    bench: `<path stroke="#a9764a" stroke-width="6" stroke-linecap="round" d="M-52 20h26"/><path stroke="#7a5232" stroke-width="4" d="M-47 22v8M-31 22v8"/>`,
    lantern: `<circle cx="45" cy="-6" r="20" fill="url(#light)"/><path stroke="#3b2a1e" stroke-width="3" fill="none" d="M52 26v-42h-8v5"/><rect x="39" y="-11" width="11" height="14" rx="3" fill="#ffd98a"/>`,
    branches: ([[-30, -14, 1], [30, -16, -1], [-36, 22, 1], [36, 22, -1]] as const).map(([x, y, d]) => `<path stroke="#57402c" stroke-width="3" fill="none" d="M${x - 16 * d} ${y - 5}q${16 * d} 1 ${26 * d} 8"/><path fill="#3f7d55" d="M${x - 12 * d} ${y - 8}l${26 * d} 2 ${-4 * d} 0q${4 * d} 10 ${6 * d} 14q${-14 * d}-2 ${-28 * d}-12z"/>`).join(""),
    brush: Array.from({ length: 26 }, (_, i) => { const x = -64 + (i * 47) % 129, y = 2 + (i * 17) % 34; return `<path stroke="#b98f4a" stroke-width="2.5" stroke-linecap="round" fill="none" d="M${x} ${y}q-2-11-6-15M${x} ${y}v-18M${x} ${y}q2-11 7-14"/>`; }).join(""),
    hay: ([[34, 14], [52, 22], [42, 2]] as const).map(([x, y]) => `<rect x="${x - 11}" y="${y - 8}" width="22" height="14" rx="3" fill="#dcb04a"/><path stroke="#a67c28" d="M${x - 4} ${y - 8}v14M${x + 4} ${y - 8}v14"/>`).join("") };
  Object.assign(THING, {
    tent: `<path fill="#c9793f" d="M30 2l20-30 20 30z"/><path fill="#5c331d" d="M44 2l6-18 6 18z"/>`,
    rug: `<ellipse cx="0" cy="26" rx="26" ry="7" fill="#a4475a"/><ellipse cx="0" cy="26" rx="17" ry="4" fill="none" stroke="#e8c27a" stroke-width="1.5"/>`,
    hammock: `<path stroke="#6b4c30" stroke-width="3" d="M-72 4v-26M-34 2v-26"/><path fill="#d8b26a" d="M-72-18q19 24 38-1-19 16-38 1z"/>`,
    bunting: `<path fill="none" stroke="#c9b48a" d="M-60-34Q0-16 60-34"/>${[-44, -22, 0, 22, 44].map((x, i) => `<path fill="${["#d9604c", "#e8b04a", "#5c9bb0"][i % 3]}" d="M${x - 5} ${-26 + Math.abs(x) * -.1}h10l-5 9z"/>`).join("")}`,
    "log pile": (count: number) => `<g fill="#9a6b3f" stroke="#5c3c22">${[[48, 30], [58, 30], [53, 22]].slice(0, count).map(([x, y]) => `<circle cx="${x}" cy="${y}" r="5"/>`).join("")}</g>`,
    kettle: `<path stroke="#4c4f55" stroke-width="2" fill="none" d="M-14 10L0-26 14 10"/><circle cy="-12" r="5" fill="#5f646c"/>`,
    flowers: [[-58, 24], [-50, 29], [-64, 30]].map(([x, y], i) => `<circle cx="${x}" cy="${y}" r="3" fill="${["#e88fa8", "#f2d16b", "#b9a2e6"][i]}"/>`).join(""),
    sign: `<path stroke="#6b4c30" stroke-width="3" d="M-28 40v-16"/><rect x="-38" y="18" width="20" height="9" rx="2" fill="#b98a55"/>` });
  const DRAWN = ["brush", "hay", "branches", "bunting", "tent", "hammock", "rug", "stones", "bench", "log pile", "flowers", "sign", "lantern", "fire pit", "kettle"];

  function glade(c: Placed, was: Clearing | undefined) {
    const fresh = hasFlames(c) && was && freshFire(c, was), ash = c.burned, dim = c.lit ? 1 : .7;
    const label=c.title || c.name;
    const heat={blazing:1,burning:.72,embers:.28}[String(c.fire)] || 0;
    const seed=c.at[0]*2+c.at[1];
    const grass=many(32,i=>{
      const a=i*2.4, r=Math.sqrt(rand(seed+i));
      return `M${Math.cos(a)*71*r} ${Math.sin(a)*37*r+5}l${rand(seed+i+6)*7-4} -2`;
    });
    const edge="M-83 3Q-84-24-50-33C-23-49 15-42 39-38Q78-29 83-2Q90 20 59 35C33 52-15 51-39 44Q-81 32-83 3Z";
    return `<g class="glade ${c.name === data!.you ? "mine" : ""} ${fresh ? "new" : ""}" tabindex="0" role="button" aria-pressed="false" aria-label="${esc(c.title || c.name)}. ${reportFor(c)}" data-name="${esc(c.name)}" transform="translate(${X(c)} ${Y(c)})">
      <path d="${edge}" transform="scale(1.08 1.15)" fill="#071715" opacity=".68"/>
      <path class="ground" d="${edge}" fill="${ash ? "#1c1b1e" : c.terrain === "ridge" ? "#314652" : "url(#grassWash)"}"/>
      ${!ash ? `<path d="${grass}" stroke="#c8d399" stroke-linecap="round" opacity=".27"/>` : ""}
      ${heat ? `<ellipse class="reach" cy="9" rx="${40+51*heat}" ry="${12+36*heat}" fill="url(#hearthWash)" opacity="${.25+.64*heat}"/>` : ""}
      <g opacity="${ash ? .3 : dim}">${LAND[c.terrain] ?? ""}</g>
      ${heat ? `<circle class="glow" r="${heat*65}" fill="url(#light)"/>` : ""}
      ${c.mist && !ash ? `<ellipse cy="-15" rx="85" ry="24" fill="url(#smoke)" opacity=".45"/>` : ""}
      ${c.aurora && !ash ? `<path d="M-64-30Q-27-55 0-35T64-43" fill="none" stroke="#93efd8" stroke-width="4" opacity=".6"/>` : ""}
      <g opacity="${ash ? .25 : dim}">${DRAWN.filter(t => c.things.includes(t)).map(t => t === "log pile" ? THING[t]!(logCount(c)) : THING[t]).join("")}</g>
      ${hasFlames(c) ? flame(0, 9, c.fire === "burning" ? .76 : 1.35) : c.fire === "embers" ? coals(0, 9, .42, true) : c.fire === "cold" ? coals(0, 9, .42, false) : ""}
      ${c.lit ? [-34, -14, 6, 22, 38].map(x => `<circle class="spark" style="--x:${x}px" cx="0" cy="-12" r="2.5" fill="#ffd98a"/>`).join("") : ""}
      ${ash ? [-22, 10, 30].map((x, i) => `<circle class="smoke" style="animation-delay:${i * 1.1}s" cx="${x}" cy="4" r="9" fill="#8d949c"/>`).join("") : ""}
      <path class="chosen" fill="#f1ffd6" d="M0-62Q1-54 6-53Q1-52 0-44Q-1-52-6-53Q-1-54 0-62"/>
      <text y="66">${esc(label)}</text></g>`;
  }
  const blaze = `<g class="blaze">${([[-48, 14, 1.5], [44, 16, 1.6], [-20, 24, 1.9], [18, 26, 2], [0, 6, 2.3]] as const).map((f: readonly [number, number, number]) => flame(...f)).join("")}</g><circle r="110" fill="url(#light)"/>`;

  function draw(clearings: Placed[]) {
    woods(clearings);
    $("forest").classList.toggle("bright",clearings.length>1 && clearings.every(c=>c.lit));
    for (const name in drawn) if (!clearings.some(c => c.name === name)) { drawn[name]!.g.remove(); delete drawn[name]; }
    for (const c of clearings) {
      const key = JSON.stringify(c) + data!.you, old = drawn[c.name];
      if (old && old.key === key) continue;
      const g = old ? old.g : $("glades").appendChild(document.createElementNS("http://www.w3.org/2000/svg", "g")) as Slot;
      const focused=g.contains(document.activeElement);
      g.innerHTML = c.title ? glade(c, old && old.c) : ""; drawn[c.name] = { key, g, c };
      if (focused) g.firstElementChild?.focus({preventScroll:true});
      const label=g.querySelector("text");
      if (label && label.getComputedTextLength()>166) {
        label.setAttribute("textLength","166"); label.setAttribute("lengthAdjust","spacingAndGlyphs");
      }
    }
  }
  /* The map has its own search field so opening it preserves the conversation. */
  let near = true;
  function look(close: boolean) {
    const map = $("map"), changed=near!==close;
    if (changed && !close) mapOpener=document.activeElement as Focusable | null;
    document.body.classList.toggle("exploring",!close && !data!.over);
    near = close;
    map.inert=near || !!data!.over;
    if (!near && !data!.over) showMap();
    showClearing(near); map.classList.toggle("on", !near);
    $("where").hidden = !!data!.over;
    $("where").querySelector("span")!.textContent = near ? "Forest" : "Back";
    if (!changed || data!.over) return;
    if (near) {
      if (searching) { invalidate(); ++mapRevision; setSearching(false); }
      clearDiscovery();
      const focus=mapOpener?.isConnected && mapOpener!==document.body && mapOpener.getClientRects().length ? mapOpener : $("where");
      focus.focus({preventScroll:true});
      mapOpener=null;
    } else {
      if (selected) refresh();
      if (matchMedia("(hover:hover)").matches) $("query").focus({preventScroll:true});
    }
  }
  /* The fire that ends a forest, out from where it began. */
  async function burn(from: string) {
    const at = data!.clearings.find(c => c.name === from)?.at;
    look(false); $("where").hidden = true;
    if (!at || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    burning = true;
    $("keeper").inert = true;
    tell(""); $("job").textContent = "";
    const distance = (c: Clearing) => Math.abs(c.at[0]-at[0]) + Math.abs(c.at[1]-at[1]);
    const order = [...data!.clearings].sort((a,b) => distance(a)-distance(b));
    await wait(450);
    let wave = -1;
    for (const c of order) {
      if (distance(c) !== wave) {
        if (wave >= 0) await wait(Math.min(750, 4600/order.length));
        wave = distance(c);
      }
      drawn[c.name]?.g.firstElementChild?.insertAdjacentHTML("beforeend", blaze);
    }
    await wait(850);
    draw(shown());
    document.body.classList.add("ending");
    await wait(950);
    $("keeper").inert = false;
    burning = false;
  }
  /* Dark woods everywhere but the glades. */
  function woods(clearings: Placed[]) {
    const rows = Math.max(3,Math.ceil(clearings.length/2));
    if (woods.count === clearings.length) return;
    woods.count = clearings.length; $("forest").setAttribute("viewBox", `0 0 390 ${rows * 144 + 12}`);
    const height=rows*144+12;
    const pines = Array.from({ length: (rows * 6 + 10) * 15 }, (_, i) => [(i % 15) * 30 - 18 + rand(i) * 22, Math.floor(i / 15) * 26 - 70 + rand(i + 999) * 18, i] as const)
      .filter(([x, y]) => !clearings.some(c => Math.hypot((x - X(c)) / 96, (y - 16 - Y(c)) / 64) < 1)).sort((a, b) => a[1] - b[1])
      .map(([x,y,i])=>{
        const shade=["#0b1825","#102934","#0c1d27","#153036"][Math.floor(rand(i+77)*4)];
        return `<g transform="translate(${x} ${y}) scale(${.85+rand(i+5)*.6})">
          <path fill="${shade}" d="M0-40L8-21 5-22 12-10 8-11 16 0Q0 4-16 0L-8-11-12-10-5-22-8-21Z"/>
          <path fill="#7cc2aa" opacity=".09" d="M0-40L8-21 5-22 12-10 8-11 16 0 5-4 1-17 4-16Z"/></g>`;
      }).join("");
    const flecks=many(rows*9,i=>`<circle cx="${rand(i+44)*390}" cy="${rand(i+900)*height}"
      r="${.45+rand(i+82)*.7}" fill="#d8ffae" opacity="${.15+rand(i+1)*.5}"/>`);
    $("woods").innerHTML=pines+`<ellipse cx="92" cy="50" rx="300" ry="230" fill="url(#pool)"/>`+flecks;
  }
  woods.count = -1;
  motionPreference.addEventListener("change",clearDiscovery);
  // Only an explicit lookup plays the discovery effect.
  function clearDiscovery() {
    $("glades").querySelector(".tracks")?.remove();
  }
  function revealPlace(place: Clearing) {
    clearDiscovery();
    if (document.hidden || near || data!.over) return;
    sound?.discover();
    if (motionPreference.matches) return;
    const marker=drawn[place.name]?.g.firstElementChild;
    if (!marker) return;
    // A winding stem and two thinner forks share points along each root.
    const strands=many(9,i=>{
      const angle=(i+rand(i+14)*.8)*Math.PI*2/9;
      const x=72*Math.cos(angle), y=39*Math.sin(angle);
      const tilt=angle*180/Math.PI, length=.65+rand(i+8)*.55;
      return `<g transform="translate(${x} ${y}) rotate(${tilt}) scale(${length} ${i%2 ? 1 : -1})">
        <path pathLength="1" d="M0 0C14 0 19 11 34 6S50-7 63-4Q74 0 88-8"/>
        <path pathLength="1" stroke-width=".75" d="M34 6Q40 9 45 20T68 29M45 20Q45 32 54 39M63-4Q67-17 80-22"/>
      </g>`;
    });
    marker.insertAdjacentHTML("afterbegin",`<g class="tracks" fill="none" stroke="#f8cb6e" stroke-width="1.2" stroke-linecap="round" aria-hidden="true">${strands}</g>`);
    const tracks=marker.firstElementChild!;
    tracks.addEventListener("animationend",()=>tracks.remove(),{once:true});
  }
  // Keep the name and flame together when the details or the viewport change height.
  function framePlace() {
    if (near || data?.over) return;
    const node=document.activeElement!.closest(".glade") || $("glades").querySelector(".selected");
    if (!node) return;
    const map=$("map"), frame=map.getBoundingClientRect();
    const top=node.querySelector(".chosen")!.getBoundingClientRect().top;
    const bottom=node.querySelector("text")!.getBoundingClientRect().bottom;
    if (top<frame.top || bottom>frame.bottom) map.scrollTop+=(top+bottom-frame.top-frame.bottom)/2;
  }
  new ResizeObserver(framePlace).observe($("view"));
  function showMap() {
    const place=selectedPlace();
    for (const c of data!.clearings) {
      const node=drawn[c.name]?.g.firstElementChild;
      if (!node || node.classList.contains("selected")===(c.mark===selected)) continue;
      node.classList.toggle("selected",c.mark===selected);
      node.setAttribute("aria-pressed",String(c.mark===selected));
    }
    const canMove = !conversation.busy && (conversation.idle || conversation.prompt.mode === "enter");
    const paused = !canMove && place && place.name !== data!.you ? " Finish your words before moving here." : "";
    const line=mapMessage || (place ? `${/^[aeiou]/i.test(place.name) ? "An" : "A"} ${place.name}. ${reportFor(place)}${paused}`
      : selected || searching ? "Looking for the clearing…" : "Enter a clearing’s full name to find it.");
    const result=$("result");
    const headingText=place ? place.title+" " : "";
    if (result.textContent!==headingText+line) {
      result.textContent=line;
      if (place) {
        const title=document.createElement("strong");
        title.textContent=headingText; result.prepend(title);
      }
    }
    const local=mine()?.ecology, offer=place?.ecology?.offer;
    $("ecology").hidden=!place?.ecology;
    const detail=place?.ecology?.line || "";
    if ($("ecology").textContent!==detail) $("ecology").textContent=detail;
    const bring=$("supply");
    bring.hidden=!(conversation.idle && offer && offer===local?.need && !local.supplied_by);
    if (!bring.hidden) {
      const label=`Bring ${offer} to ${mine()!.title}`;
      if (bring.textContent!==label) bring.textContent=label;
      bring.onclick=()=>supply(`bring ${offer} from ${place!.title}`);
    }
    const board=$("mapSign"), sign=place?.sign;
    const signKey=JSON.stringify(sign || null);
    if (board.dataset.sign!==signKey) {
      board.dataset.sign=signKey;
      board.hidden=!sign;
      board.replaceChildren();
      if (sign && "to" in sign) {
        const follow=document.createElement("button");
        follow.textContent="Sign → "+sign.to;
        follow.onclick=()=>findPlace(sign.to);
        board.append(follow);
      } else if (sign) {
        const message=document.createElement("bdi");
        message.textContent=sign.text;
        board.append(message);
      }
    }
    // Reading is always free. Moving to a place is an explicit choice, and a
    // draft or a preview makes the map a read-only detour until it is closed.
    $("visit").hidden = !canMove || !(place || missing) || place?.name === data!.you;
    $("visit").textContent = place ? "Enter " + place.title : "Start a new clearing";
    $("borrow").textContent = mine()?.title ? "Preview at " + mine()!.title : "Preview here";
    const memory=place && data!.memory?.mark===selected ? data!.memory : null;
    const canBorrow=!!(memory && data!.you && conversation.idle && place!.name!==data!.you);
    if (!canBorrow && document.activeElement===$("borrow")) $("mapNotes").focus({preventScroll:true});
    $("borrow").hidden=!canBorrow;
    $("memory").hidden=!memory;
    if (!memory) return;
    const key=JSON.stringify(memory);
    if ($("memory").dataset.entry===key) return;
    $("memory").dataset.entry=key;
    $("memoryArt").innerHTML=memory.sprig ? sprig(memory.sprig) : "";
    $("memoryWords").textContent=`“${memory.words}”`;
    $("memoryUse").textContent=memory.change;
  }
  $("visit").onclick=()=>{
    if ($("visit").hidden || searching || burning) return;
    const title = selectedPlace()?.title || missing;
    if (title) enter(title);
  };
  $("borrow").onclick=()=>{
    if ($("borrow").hidden || searching || !selected || data!.memory?.mark!==selected) return;
    return preview(data!.memory!.words);
  };
  function setSearching(busy: boolean) {
    searching=busy;
    $("search").setAttribute("aria-busy",String(busy));
    $("query").readOnly=busy;
  }
  async function findPlace(title?: string) {
    if (!title || searching || conversation.busy || burning || data!.over) return;
    const previous=selected, revision=++mapRevision;
    clearResult();
    if (near) look(false);
    setSearching(true);
    $("query").value=title;
    render();
    try {
      const result=await refresh(title);
      if (revision!==mapRevision || data!.over) return;
      const place=result?.clearings.find(c=>c.name===result.match);
      selected=place?.mark || null;
      missing=!place && result ? title : "";
      mapMessage=place ? "" : result ? "I can’t find that clearing. Do you know its full name?" : "I couldn’t reach the forest. Try again.";
      $("mapNotes").scrollTop=0;
      render();
      if (place) {
        $("query").value="";
        $("query").blur();
        drawn[place.name]?.g.firstElementChild?.focus({preventScroll:true});
        framePlace();
        if (previous!==place.mark && place.name!==data!.you) revealPlace(place);
      }
    } finally {
      if (revision===mapRevision) {
        setSearching(false);
        if (!selected && !near && !data!.over) { $("query").focus(); $("query").select(); }
      }
    }
  }
  $("query").oninput=()=>{
    if (missing || selected || mapMessage) {
      clearResult();
      render();
    }
  };
  $("search").onsubmit=e=>{e.preventDefault(); findPlace($("query").value.trim());};
  $("glades").onclick=e=>{
    if (burning || data!.over || searching) return;
    const g=(e.target as Element).closest<SVGGElement>(".glade"), c=g && data!.clearings.find(c=>c.name===g.dataset.name);
    if (!c) return;
    if (c.name===data!.you) return look(true);
    if (c.mark===selected) ($("visit").hidden ? $("mapNotes") : $("visit")).focus();
  };
  $("where").onclick=()=>{ if (!conversation.busy && !burning) look(!near); };
  $("glades").onkeydown=e=>{
    if (e.key==="Enter" || e.key===" ") { e.preventDefault(); e.target!.dispatchEvent(new MouseEvent("click",{bubbles:true})); return; }
    const offset={ArrowLeft:-1,ArrowRight:1,ArrowUp:-2,ArrowDown:2}[e.key];
    if (!offset) return;
    e.preventDefault();
    const nodes=shown().map(c=>drawn[c.name]!.g.firstElementChild);
    nodes[nodes.indexOf(e.target as SVGGElement | null)+offset]?.focus();
  };
  document.addEventListener("keydown",e=>{
    if (e.key==="Escape" && !near && !burning && !data!.over && !document.querySelector("dialog[open]")) {
      e.preventDefault(); look(true);
    }
  });

  function query(find: string) {
    if (burning || (searching && !find)) return null;
    // Keep the last result available across a draft detour, until another lookup.
    return {focus:near ? null : selected, find};
  }

  function render() {
    draw(shown());
    if (!near && !data!.over) showMap();
  }

  return {look, findPlace, burn, render, query, selectedPlace, resetLookup,
    get near() { return near; },
    get burning() { return burning; }
  };
}
