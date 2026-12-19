// Vector fallback, map and Chronicle illustrations.
import type { Sprig } from "./contract.ts";
import type { Model, Opening } from "./clearing-model.ts";
import { hasFlames, freshFire, LOGS, BRUSH, filament, blooms, blossom, glints, petalPath, rand, rosette, signLines } from "./clearing-model.ts";
export {esc, tree, flame, coals, many, scene, sprig};

type Place = Model & { readonly burned?: boolean };
const esc = (s: string) => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const tree = (x: number, y: number, s: number, fill: string) => `<path fill="${fill}" d="M${x} ${y - 34 * s}l${11 * s} ${17 * s}h${-5 * s}l${9 * s} ${17 * s}h${-30 * s}l${9 * s} ${-17 * s}h${-5 * s}z"/>`;
const flame = (x: number, y: number, s: number) => `<g transform="translate(${x} ${y}) scale(${s})"><path class="flame" fill="url(#coal)" d="M0 0C-16 0-15-15-7-22-7-15-2-15-2-19-3-28 3-33 5-36 4-26 16-18 13-8 11-2 6 0 0 0z"/><path class="flame" fill="#fff2a4" d="M0 0C-8 0-8-8-3-12-2-8 1-9 2-16 6-11 8-8 7-4 6-1 3 0 0 0z"/></g>`;
/* Your own clearing, at eye level: the trees close round it, the sky above, and the fire in the middle. */
const many = (n: number, f: (i: number) => string) => Array.from({ length: n }, (_, i) => f(i)).join("");
// A single silhouette per pine, with uneven skirts of needles.
function spruce(x: number, y: number, h: number, fill: string) {
  const edge = (side: number) => many(9, i => {
    const w = side * (4 + i * 2.2) * (.8 + rand(i + x + side) * .4), j = 10 + i * 10;
    return `L${w*.7} ${j-3}l${w*.3} 4L${w*.7} ${j}l${-w*.1} 2L${w*.36} ${j}`;
  });
  return `<path fill="${fill}" transform="translate(${x} ${y-h}) scale(${h/100})" d="M0 0${edge(1)}L0 100Z M0 0${edge(-1)}L0 100Z"/>`;
}
const rock = (x: number, y: number, w: number, fill: string, top: string) => `<path fill="${fill}" d="M${x - w} ${y}q${-w * .1} ${-w * .7} ${w * .6} ${-w * .95}q${w * .7} ${-w * .2} ${w} ${w * .25}q${w * .5} ${w * .2} ${w * .4} ${w * .7}z"/><path fill="${top}" d="M${x - w * .75} ${y - w * .5}q${w * .2} ${-w * .4} ${w * .5} ${-w * .42}q${w * .5} ${-w * .12} ${w * .75} ${w * .15}q${-w * .7} 0 ${-w * 1.25} ${w * .27}z"/>`;
const steam = `<g fill="none" stroke="#fff5db" stroke-linecap="round" stroke-width="2.4">
  <path class="steam" d="M224 332q-6-6 0-12t0-12"/><path class="steam" style="animation-delay:-1.2s" d="M231 329q6-6 0-12t0-12"/></g>`;

// A floating rosette of shield lichen. Pixi reuses the same lobes and fruiting cups.
function lichen(name: string, color: string, threads = color) {
  const {seed,lobes} = rosette(name, color);
  const petals = lobes.map(({angle,width,length,color}) => {
    return `<g transform="rotate(${angle.toFixed(1)}) scale(${width} ${length.toFixed(2)})">
      <path fill="${color}" stroke="#def7cb" stroke-width=".65" stroke-opacity=".65"
        d="M-2-4C-9-13-3-13-8-18Q-12-23-6-24Q-6-29-1-26L1-22Q0-28 5-26Q10-27 9-22Q13-20 8-17C3-15 8-9 2-4Z"/>
      <path fill="#204b49" opacity=".34" d="M-2-4Q-8-13-5-16L-8-21Q-1-19-2-13L1-18L5-20Q0-14 2-7Z"/>
      <path fill="none" stroke="#ebffcf" opacity=".65" stroke-width=".85" d="M0-8Q-3-13 2-18L4-23M0-16L-4-20"/>
      <circle cx="-4" cy="-23" r=".95" fill="#edf5bf"/></g>`;
  }).join("");
  return `<g id="spirit"><g class="hover"><circle class="aura" r="50" fill="url(#leaf)"/>
    <g class="rhizines" fill="none" stroke="${filament(threads)}" stroke-width=".85" stroke-linecap="round">
      ${many(5,i=>{ const x=(i-2)*6, y=34-Math.abs(x)*.7+rand(seed+i)*5;
        return `<path d="M${x*.5} 9 Q${x-6} 24 ${x} ${y}m-2-9q5 1 6 6"/><circle cx="${x}" cy="${y}" r=".72"/>`; })}
    </g>
    <g data-layer="lichen">
      <g transform="scale(1 .77) rotate(-18)">
        ${petals}
      </g>
      <path fill="#244e47" d="M-13 0Q-11-10-3-7Q4-12 12-4Q16 6 5 9Q-7 13-13 0Z"/>
      <path fill="#112f35" d="M-11 1Q-6-7 0-5Q9-8 11 1Q7 8 0 7Q-9 9-11 1Z"/>
      ${([[-12,-12,3.3],[-6,-15,2],[15,6,2.4],[19,3,1.5]] as const).map(([x,y,r])=>`<g transform="translate(${x} ${y}) rotate(-25)">
        <ellipse rx="${r}" ry="${r*.8}" fill="#f5e4a6"/><ellipse rx="${r*.72}" ry="${r*.56}" fill="#b65536"/></g>`).join("")}
    </g>
    <g class="stardust" fill="#ffdd83">${[[-31,-14],[23,-24],[34,3],[-27,18],[14,28]].map(([x,y]) => `<path transform="translate(${x} ${y})" d="M0-5Q1-1 4 0Q1 1 0 5Q-1 1-4 0Q-1-1 0-5"/>`).join("")}</g>
    <path class="closed" d="M-7 1q2.5 3 5 0M2 1q2.5 3 5 0" stroke="#cfefbb" stroke-linecap="round" stroke-width="1.3" fill="none"/>
    <g class="blink" fill="#ebffd0"><ellipse cx="-4.4" cy="1" rx="1.55" ry="2.7"/><ellipse cx="4.4" cy="1" rx="1.55" ry="2.7"/></g>
  </g></g>`;
}
function coals(x: number, y: number, scale: number, warm: boolean, closeUp = false) {
  // Keep the high-value map symbols. Up close, let a few soft cores carry the heat.
  const map = warm ? ["#ac351d","#ff702a","#ffca62"] : ["#41444b","#727374","#949293"];
  const ash = warm ? ["#4c2824","#823c26","#a34826"] : ["#27242c","#48444a","#605a59"];
  const palette = closeUp ? ash : map;
  const cores = closeUp && warm ? [[-14,-5],[0,3],[14,0]].map(([cx,cy]) =>
    `<ellipse cx="${cx}" cy="${cy}" rx="10" ry="6" fill="url(#light)"/>`).join("") : "";
  const smoke = many(3, i => `<circle class="smoke" style="animation-delay:-${i*1.12}s" cx="${i*13-13}" cy="-8" r="16" fill="url(#smoke)"/>`);
  return `<g transform="translate(${x} ${y}) scale(${scale})">
    <ellipse rx="46" ry="13" fill="#0c1620"/>
    ${warm ? `<ellipse class="glow" rx="${closeUp ? 72 : 93}" ry="${closeUp ? 26 : 42}" fill="url(#light)"/>${smoke}` : ""}
    ${many(17,i => `<ellipse cx="${rand(i+76)*72-36}" cy="${rand(i+4)*16-8}" rx="${4+rand(i)*6}" ry="4" fill="${palette[i%3]}"/>`)}
    ${cores}
    </g>`;
}

function scene(c: Place, was?: Model | null, opening?: Opening | null) {
  const lit = hasFlames(c), ash = c.burned, has = (t: string) => c.things.includes(t), t = c.terrain, pick = (dark: string, warm: string, burnt?: string) => ash ? burnt || "#17171a" : lit ? warm : dark;
  const open = t === "meadow" || t === "ridge", horizon = t === "ridge" ? 318 : 300;
  const moon = t === "birch" ? 178 : 213;
  const stars = many(86, i => `<circle cx="${rand(i)*390}" cy="${rand(i+50)*216}" r="${.4+rand(i+90)}" fill="#f2f7ff" opacity="${.38+rand(i+20)*.6}"/>`);
  const sky = `<g class="moon"><circle cx="${moon}" cy="108" r="148" fill="url(#halo)"/>
    <circle cx="${moon}" cy="108" r="24" fill="#fff9db"/></g>
    <path fill="#d0edf2" opacity=".25" d="M68 140q53-9 101-5 23-10 63-3l75 6zM187 157q67-11 83-4 66-2 90 6z"/>
    <path fill="#405775" d="M0 163l63 22 42-24 56 45 25-9 40 20 87-60 84 33v148H0z"/>
    <path fill="#2c495e" d="M0 186l104 26 45 24 62-7 92-29 87-3v146H0z"/>`;
  const far = many(42, i => spruce(i*10, horizon, 34+rand(i)*27+Math.abs(i-20)*1.7, "#203e50"))
    + many(28, i => spruce(i*15, horizon+6, 20+rand(i+2)*36+Math.abs(i-13)*(open?2:8), "#132f3a"))
    + (open ? "" : many(10, i => spruce([10,40,62,98,120,292,317,342,376,398][i]!, horizon+24,
        142+rand(i+14)*91+(i===0||i===9?124:0), pick("#0b2229","#122728"))));
  const motes = ash ? "" : many(12, i => `<g class="mote" style="animation-delay:-${i*1.23}s"><circle cx="${rand(i+32)*380}" cy="${241+rand(i+85)*133}" r="1.5" fill="#daffae"/></g>`);
  const ground = `<path fill="${pick(t === "ridge" ? "#1c2730" : "#10241f", t === "ridge" ? "#4c4a48" : "#35452c", "#1d1c1f")}" d="M-10 ${horizon + 8}Q195 ${horizon - 14} 400 ${horizon + 8}V490H-10z"/>
    <ellipse cx="195" cy="353" rx="200" ry="145" fill="url(#pool)"/>
    ${many(108, i => `<path stroke="${i%3 ? "#070f18" : "#a9dcc2"}" opacity=".17" stroke-width="${1+rand(i)*2}" stroke-linecap="round" d="M${rand(i)*390} ${317+rand(i+55)*162}l${3+rand(i+8)*12} -1"/>`)}`;
  const backs: Record<string, string> = {
    pines: ([[34, 34], [352, 40]] as const).map(([x, w]) => `<path fill="${pick("#14201d", "#4a3525")}" d="M${x - w / 2} -10h${w}l8 356q-${w / 2 + 8} 10-${w + 16} 0z"/><path stroke="${pick("#0d1614", "#2f2118")}" stroke-width="2" fill="none" d="M${x - 6} 20v60M${x + 5} 90v80M${x - 8} 180v70M${x + 4} 260v60"/>`).join(""),
    birch: ([[26, 20], [74, 13], [322, 14], [368, 21]] as const).map(([x, w], k) => `<path fill="${pick("#5e6b69", "#d9cdb4", "#3a3a3d")}" d="M${x - w / 2} -10h${w}l3 ${342 + k % 2 * 8}h-${w + 6}z"/>${many(9, i => `<path stroke="${pick("#1d2827", "#3d332a")}" stroke-width="3" d="M${x - w / 2 + rand(i + k) * 4} ${14 + i * 36 + k * 7}h${w * .55}"/>`)}`).join(""),
    meadow: "",
    river: `<path fill="${pick("#173a4d", "#2c5a6c", "#20282e")}" d="M-10 316Q100 300 210 312T400 306V338Q300 330 200 344T-10 348z"/>${many(16, i => `<path stroke="${pick("#4e8aa3", i % 3 ? "#8fc0cf" : "#ffc278")}" stroke-width="1.6" stroke-linecap="round" d="M${rand(i) * 380} ${318 + rand(i + 30) * 20}h${10 + rand(i + 60) * 22}"/>`)}${rock(44, 352, 20, pick("#26343a", "#59605c"), pick("#3a4b52", "#8c8a7a"))}${rock(352, 350, 25, pick("#26343a", "#59605c"), pick("#3a4b52", "#8c8a7a"))}`,
    barn: `<path fill="${pick("#2c1a18", "#6b3325", "#232022")}" d="M8 342V196L92 132l84 64v146z"/><path stroke="${pick("#1f1210", "#4d231a")}" stroke-width="2" d="M28 182v160M50 166v176M134 166v176M156 182v160"/><path fill="none" stroke="${pick("#402622", "#94503a")}" stroke-width="7" stroke-linejoin="round" d="M-2 204L92 130l94 74"/><path fill="#0b0807" d="M58 342V228h68v114z"/>${has("lantern") ? '<path fill="#ffbe4d" opacity=".28" d="M58 342V228h68v114z"/>' : ""}`,
    ridge: `<path fill="${pick("#202d38", "#4a4a4c")}" d="M-10 330L40 214l34 40 26-22 44 100z"/><path fill="${pick("#2b3b48", "#6f6860")}" d="M40 214l34 40-18 30-26-18z"/><path fill="${pick("#1b2731", "#434447")}" d="M280 332l42-84 24 30 54-44v100z"/>` + many(c.distant, i => `<circle cx="${130 + i * 17}" cy="${306 - i % 3 * 5}" r="2.4" fill="#ffbe4d"/><circle cx="${130 + i * 17}" cy="${306 - i % 3 * 5}" r="9" fill="url(#light)"/>`) };
  // Ground with no name of its own has nothing behind it.
  const back = backs[t] ?? "";
  // Overhanging boughs frame the sky, leaving the moonlit pass open.
  const canopy = t === "pines" || t === "birch" ? [0,390].map((x, side) =>
    `<g transform="translate(${x} ${side*24}) scale(${side?-1:1} 1)">
      ${many(3, i => `<g transform="translate(0 ${i*64-9}) scale(${1.1-i*.25})">
        <path fill="#09191e" d="M0 0Q68 37 153 36L91 39 122 58Q76 42 0 24Z"/>
        ${many(11,j => `<path transform="translate(${j*12} ${14+Math.sqrt(j)*7}) rotate(${rand(i*20+j+side)*22-14})" fill="${j%2?"#081a20":"#0d2227"}" d="${t==="birch"?"M0 0Q23-3 26 19Q3 20 0 0":"M0-3Q26 3 40 21L22 14 33 27 14 18 20 33Q-1 18 0-3"}"/>`)}
      </g>`)}
    </g>`).join("") : "";
  const stumps = t === "birch" ? ([[112, 342], [268, 338], [306, 362]] as const).map(([x, y]) => `<path fill="${pick("#2a2a24", "#5b4430")}" d="M${x - 15} ${y}l-4 24h38l-4-24z"/><ellipse cx="${x}" cy="${y}" rx="15" ry="5" fill="${pick("#4a493d", "#a5835a")}"/><path fill="${pick("#10241f", "#35452c")}" d="M${x - 4} ${y - 3}q6 9 12 0l-2 18q-5 3-8-1z"/>`).join("") : "";
  const grass = () => BRUSH.map(([x,y,h],clump) => many(4, j => {
    const i=clump*4+j, size=h*(.58+rand(i+80)*.54);
    return `<g transform="translate(${x+rand(i)*26-13} ${y+rand(i+40)*6}) scale(${size/55}) rotate(${rand(i)*34-17})" fill="${pick(["#937349","#b99961","#887047"][i%3]!,"#d9ae4c")}" opacity=".82">
      <path d="M0 0Q-3-30-17-40Q-9-37 1-12Q2-31 0-53Q5-38 4-13Q9-31 18-32Q8-22 5 0Z"/>
      <path d="M1-38q-9-6-7-12l7 7q1-12 6-14l-3 12 6-6q-1 8-9 13" opacity=".85"/></g>`;
  })).join("");
  const danger = { hay: has("hay") ? [[84, 344, 1], [124, 352, 1.15], [104, 324, .95], [300, 372, 1.3]].map(([x, y, k]) => `<g transform="translate(${x} ${y}) scale(${k})"><rect x="-24" y="-22" width="48" height="24" rx="5" fill="${pick("#85703a", "#d9ac48")}"/><path stroke="${pick("#5c4d27", "#9a742c")}" stroke-width="2" d="M-9-22v24M9-22v24"/><path stroke="${pick("#a38b4a", "#f0cc72")}" stroke-width="1.4" d="M-20-16l9 3M0-12l8-3M13-5l8 2M-27 4l-7 3M26 3l8 4M-4 3l-3 5"/></g>`).join("") : "",
    brush: has("brush") ? grass() : "",
    branches: has("branches") ? ([[-14, 96, 1], [404, 118, -1], [-14, 196, .8], [404, 214, -.8]] as const).map(([x, y, k], n) => `<g transform="translate(${x} ${y}) scale(${k} ${Math.abs(k)})"><path fill="none" stroke="${pick("#2b221a", "#5d4029")}" stroke-width="9" stroke-linecap="round" d="M0 0Q90-6 182 44"/>${many(17, i => { const u = (i + 1) / 18, bx = 182 * u, by = 44 * u * u - 3; return `<path fill="${pick(i % 2 ? "#1f4a3c" : "#2a6150", i % 2 ? "#3f5c33" : "#57713a")}" d="M${bx - 9} ${by}q4 ${30 + rand(i + n) * 18} ${16 + rand(i) * 8} ${44 + rand(i + n) * 16}q3-28-1-44z"/>`; })}${[[30, 4, .8], [44, 6, 1.3], [78, 12, 1], [92, 16, 1.6], [126, 27, .9], [138, 32, 1.4], [166, 42, 1.1]].map(([x, y, s]) => `<g transform="translate(${x} ${y}) scale(${s} ${s})"><path fill="${pick("#d98a1f", "#ffb52e", "#3a2a1a")}" d="M-1-4h2q0 13 3 18 2 7-4 7t-4-7q3-5 3-18z"/><circle cx="-1.2" cy="16" r="1.2" fill="${pick("#ffdf9a", "#fff3cf", "#3a2a1a")}"/></g>`).join("")}</g>`).join("") : "" };
  // Real things and the spirit's daydream share one set of drawings. An imagined lantern casts no light.
  const furniture = (has: (t: string) => boolean, imagined?: boolean) => ({
    bench: has("bench") ? `<path fill="${pick("#2b2018", "#5f3f26")}" d="M40 398h14v28H40zM122 396h14v27h-14z"/><path fill="${pick("#4a3726", "#a9733f")}" d="M24 384q66-8 130-3l2 14q-66-4-131 4z"/><path fill="none" stroke="${pick("#35271b", "#7b5230")}" stroke-width="1.6" d="M34 391q58-7 112-4"/>` : "",
    lantern: has("lantern") ? `<path fill="none" stroke="${pick("#4a3a2b", "#6b4c30")}" stroke-width="7" stroke-linecap="round" d="M346 428V262q0-12-12-12h-20"/><path stroke="#2a2018" stroke-width="2" d="M316 251v14"/>${imagined ? "" : '<circle class="glow" cx="316" cy="282" r="50" fill="url(#light)" fill-opacity=".72"/>'}<rect x="305" y="266" width="22" height="30" rx="5" fill="#ffe0a0"/><path fill="none" stroke="#3a2a1c" stroke-width="3" d="M304 266h24M304 297h24M316 267v29"/>` : "",
    stones: (front: boolean) => has("stones") ? (front ? [[137, 424], [163, 435], [195, 439], [228, 435], [254, 424]] as const : [[142, 402], [170, 393], [221, 393], [249, 402]] as const).map(([x, y]) => rock(x, y + 6, 13, pick("#3b474c", "#7d766a"), pick("#59686e", "#c2a67c"))).join("") : "",
    tent: has("tent") ? `<path fill="${pick("#3b2a22", "#c9793f")}" d="M262 366l56-92 60 92z"/><path fill="${pick("#2b1f1a", "#a35c2d")}" d="M318 274l60 92h-34z"/><path fill="${pick("#140e0c", "#4a2916")}" d="M300 366l18-66 16 66z"/><path stroke="${pick("#241a14", "#6b4c30")}" stroke-width="3" d="M318 278v-12"/>` : "",
    hammock: has("hammock") ? `<path stroke="${pick("#2b221a", "#6b4c30")}" stroke-width="7" stroke-linecap="round" d="M22 372V286M150 372V286"/><path fill="${pick("#5a4b30", "#d8b26a")}" d="M22 298q64 72 128 0-64 42-128 0z"/><path fill="none" stroke="${pick("#75623f", "#f0d598")}" stroke-width="2" d="M30 305q56 52 112 0"/>` : "",
    bunting: has("bunting") ? `<path fill="none" stroke="${pick("#4c4638", "#c9b48a")}" stroke-width="2" d="M-5 212Q195 292 395 212"/>${many(13, i => { const u = (i + .5) / 13, x = -5 + 400 * u, y = 212 + 160 * u * (1 - u); return `<path fill="${pick(["#5a2f28", "#5e4a24", "#2a4550"][i % 3]!, ["#d9604c", "#e8b04a", "#5c9bb0"][i % 3]!)}" d="M${x - 9} ${y}h18l-9 20z"/>`; })}` : "",
    rug: has("rug") ? `<ellipse cx="195" cy="452" rx="96" ry="19" fill="${pick("#43222c", "#a4475a")}"/><ellipse cx="195" cy="452" rx="78" ry="13" fill="none" stroke="${pick("#6b5836", "#e8c27a")}" stroke-width="2.5"/><ellipse cx="195" cy="452" rx="40" ry="6" fill="${pick("#5a3040", "#c96a6f")}"/>` : "",
    flowers: has("flowers") ? many(9, i => { const x = 62 + rand(i + 2) * 78, y = 446 + rand(i + 60) * 22; return `<path stroke="${pick("#1f3a2a", "#4f7a41")}" stroke-width="2" d="M${x} ${y}v-13"/><circle cx="${x}" cy="${y - 15}" r="4.5" fill="${pick(["#6b4450", "#6f6238", "#544a6b"][i % 3]!, ["#e88fa8", "#f2d16b", "#b9a2e6"][i % 3]!)}"/><circle cx="${x}" cy="${y - 15}" r="1.5" fill="${pick("#3a2f1c", "#7a4b1e")}"/>`; }) : ""
  });
  const real = furniture(has), dream = furniture(t => c.dream?.includes(t), true);
  const wood = has("log pile") ? LOGS.slice(0, c.logs ?? 3).map(([x, y]) => `<circle cx="${x}" cy="${y}" r="11" fill="${pick("#805639", "#bc8353")}" stroke="${pick("#261a12", "#5f3f26")}" stroke-width="3"/><circle cx="${x}" cy="${y}" r="4" fill="none" stroke="${pick("#261a12", "#7b5230")}" stroke-width="1.5"/>`).join("") : "";
  // Each log leaves a little charcoal and wears a trail to the woodpile.
  const wear = Math.min(c.tended || 0, 16);
  const history = !wear ? "" : `<g class="worn">
    <path d="M213 433Q248 458 313 428" fill="none" stroke="${pick("#665646","#cb9256")}" stroke-width="${6+wear}" stroke-linecap="round" opacity="${.08+wear*.022}"/>
    ${many(wear*2, i => `<ellipse cx="${235+rand(i+72)*65}" cy="${438+rand(i+53)*12}" rx="${2+rand(i)*5}" ry="1.6" fill="${pick("#645342","#e2ad74")}" opacity=".45"/>`)}
    ${has("fire pit") ? `<ellipse cx="195" cy="420" rx="${39+wear}" ry="${13+wear*.6}" fill="#1d120f" opacity=".62"/>
    ${many(wear*3,i => `<ellipse cx="${195+Math.cos(i*2.4)*(40+rand(i)*17)}" cy="${420+Math.sin(i*2.4)*(14+rand(i)*8)}" rx="${1+rand(i)*3}" ry="1.7" fill="#231512" opacity=".7"/>`)}` : ""}
  </g>`;
  const pit = c.fire === "embers" || c.fire === "cold" ? coals(195,418,1,c.fire === "embers",true) : has("fire pit") ? `<path stroke="#2a1a10" stroke-width="15" stroke-linecap="round" d="M163 424l64-16M164 408l62 18"/><path stroke="${lit ? "#7a4526" : "#4b3526"}" stroke-width="9" stroke-linecap="round" d="M163 422l64-16M164 406l62 18"/>` : "";
  const steady = c.fire === "burning";
  const pool = lit ? `<ellipse cx="195" cy="408" rx="${steady ? 126 : 185}" ry="${steady ? 44 : 62}" fill="url(#light)"/>` : "";
  const fire = lit ? `<g class="landscape" transform="translate(195 418) scale(${steady ? .42 : .68}) translate(-195 -418)"><ellipse cx="195" cy="429" rx="53" ry="8" fill="#291914" opacity=".5"/>
    <circle class="glow" cx="195" cy="388" r="99" fill="url(#light)"/>${flame(174, 416, 2.1)}${flame(219, 417, 1.9)}${flame(195, 418, 3.5)}${many(steady ? 2 : 12, i => `<circle class="ember" style="animation-delay:${-i * .7}s;--x:${rand(i) * 80 - 40}px" cx="${178 + rand(i + 4) * 34}" cy="360" r="1.8" fill="#ffcf7a"/>`)}</g>` : "";
  const kettle = has("kettle") ? `<path stroke="${pick("#2c2f35", "#5a5d64")}" stroke-width="4" stroke-linecap="round" fill="none" d="M142 428L195 282 248 428M195 284v44"/><path fill="${pick("#22252a", "#44474e")}" d="M177 344q0-12 18-12t18 12l-3 16q-15 7-30 0zM212 344l12-7-9 15z"/><path fill="none" stroke="${pick("#22252a", "#44474e")}" stroke-width="3" d="M181 338q14-22 28 0"/>${lit ? steam : ""}` : "";
  // Balance long names over two lines so the lettering stays legible at phone size.
  const rows=signLines(c);
  const sign = has("sign") ? `<g><path stroke="${pick("#39291c","#745033")}" stroke-width="8" d="M84 383v-44"/>
    <path d="M26 325l76-2 40 2-2 8 3 12-4 8-110 1-5-5 3-14z" fill="${pick("#634832","#a06b3f")}" stroke="#38271d" stroke-width="2"/>
    <path d="M29 329q61-5 108 0M34 350l99-2" fill="none" stroke="#e7b47d" stroke-opacity=".5"/>
    ${rows.map((line,i)=>`<text x="84" y="${rows.length===1 ? 343 : 337+i*11}" text-anchor="middle"
      font-size="${rows.length===1 ? 14 : 11}" font-family="Bradley Hand, Segoe Print, Georgia, serif" font-style="italic"
      ${line.length>12 ? 'textLength="102" lengthAdjust="spacingAndGlyphs"' : ""} fill="#fff0ca">${esc(line)}</text>`).join("")}</g>` : "";
  const burnt = ash ? many(26, i => `<path stroke="#0c0c0e" stroke-width="2" d="M${rand(i) * 390} ${352 + rand(i + 12) * 120}l${rand(i + 5) * 8 - 4} -${6 + rand(i + 8) * 14}"/>`) + many(12, i => `<circle cx="${30 + rand(i + 3) * 330}" cy="${360 + rand(i + 33) * 100}" r="1.8" fill="#f0592b" opacity=".8"/>`) + `<g transform="translate(195 400) scale(3.4)">${[-32, 2, 34].map((x, i) => `<circle class="smoke" style="animation-delay:${i * 1.1}s" cx="${x}" r="18" fill="url(#smoke)"/>`).join("")}</g>` : "";
  const layer = (name: string, art: string) => art ? `<g data-layer="${name}">${art}</g>` : "";
  return `<g class="backdrop">
    <g class="landscape"><rect width="390" height="480" fill="url(#night)"/>${stars}${sky}${far}</g>
    ${layer("trees", t === "river" || t === "ridge" ? "" : back)}<g class="landscape">${ground}</g>${layer("terrain", (t === "river" || t === "ridge" ? back : "") + canopy + stumps)}<g class="landscape">${motes}</g></g>
    ${pool}<g data-layer="grass" ${ash ? 'opacity=".35"' : ""}>${danger.hay}${danger.brush}</g>${lit ? `<circle class="landscape" cx="195" cy="372" r="${steady ? 124 : 170}" fill="url(#light)" opacity="${steady ? .5 : .7}"/>` : ""}
    <g class="${lit && was && freshFire(c, was) ? "new" : ""}">${layer("bunting", real.bunting)}${layer("tent", real.tent)}${layer("hammock", real.hammock)}
      ${layer("trail", history)}${layer("rug", real.rug)}${layer("bench", real.bench)}${layer("lantern", real.lantern)}
      ${layer("stones", real.stones(false))}${layer("pit", pit)}${fire}${layer("kettle", kettle)}${layer("rim", real.stones(true))}
      ${layer("wood", wood)}${layer("flowers", real.flowers)}${layer("sign", sign)}${lit ? `<g transform="translate(195 392) scale(2.4)">${[-34, -14, 6, 22, 38].map(x => `<circle class="spark" style="--x:${x}px" cy="-12" r="2" fill="#ffd98a"/>`).join("")}</g>` : ""}</g>${c.dream?.length ? `<defs>${dreamFilter(filament(c.threads))}</defs><g class="dream" filter="url(#dream)">${(["bunting", "tent", "hammock", "rug", "bench", "lantern"] as const).map(t => dream[t]).join("")}${dream.stones(false)}${dream.stones(true)}${dream.flowers}</g>` : ""}
    <g data-layer="foreground">${burnt}<g ${ash ? 'opacity=".35"' : ""}>${danger.branches}</g>
    </g><g data-layer="fronds">${[0,390].map(x => `<path transform="translate(${x} 480) scale(${x?-1:1} 1)" fill="#06151a" d="M0 0v-76q17 15 16 39 5-29 26-32-3 23-17 36 23-12 36-9-6 16-25 23 24-6 45 1-14 6-22 7L102 0Z"/>`).join("")}</g>
    ${blooms(c,opening).map(([x,y]) => `<g class="arrival" transform="translate(${x} ${y}) scale(.75) rotate(${blossom(opening!.spell).turn})">${petalRing(opening!.spell, 0)}</g>`).join("")}
    ${glints(c,was,opening?.spell).map(([x,y,r,delay,color="#c9f7a0"]) => `<circle class="glint" style="animation-delay:${delay}s" cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`).join("")}${lichen(c.name, c.lichen, c.threads)}`;
}

// The spirit imagines in the color of its own threads: a pale, wavering wash.
function dreamFilter(color: string) {
  const row = (k: number) => `${.24*k} ${.47*k} ${.09*k} 0 ${.36*k}`;
  const [r, g, b] = [1, 3, 5].map(i => parseInt(color.slice(i, i + 2), 16) / 255);
  return `<filter id="dream" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".035" numOctaves="2" seed="7"/><feDisplacementMap in="SourceGraphic" scale="7" xChannelSelector="R" yChannelSelector="G"/><feColorMatrix type="matrix" values="${row(r!)} ${row(g!)} ${row(b!)} 0 0 0 1 0"/></filter>`;
}

// Petals open one after another from the given delay, around a seed.
function petalRing(spell: Sprig, delay: number) {
  const {petal, petals, radius} = blossom(spell);
  return many(petals,i=>`<g transform="rotate(${360*i/petals})"><g class="petal" style="--delay:${delay+30*i}ms">
    <path d="${petalPath(radius)}" fill="${petal}" fill-opacity=".76" stroke="${petal}" stroke-width=".65"/>
    <path d="M0 -2L0 -${radius-2}" stroke="#fff6ce" stroke-width=".65"/></g></g>`) +
    `<circle r="4.6" fill="#633e34" stroke="#fff1b8"/><circle r="2" fill="#ffd278"/>`;
}

// Original vector botanical plate, 64 × 76. Relatives share stem, foliage and curl.
// The blossom belongs to the expression. Keep player text out of the SVG.
function sprig([stem, flower]: Sprig) {
  const {leaf, petal, turn} = blossom([stem, flower]);
  const bend = stem % 2 ? 1 : -1, reach=12+stem%7, pairs=3+stem%3;
  const frond = many(pairs, i => [-1,1].map(side=>{
    const y=61-32*i/pairs+(side>0?3:0), length=side*(reach-i*1.2);
    const x=bend*4*Math.sin((68-y)/15);
    return `<g transform="translate(${x} ${y})">
      <path d="M0 0Q${length*.3} -11 ${length} -10Q${length*.8} -1 0 0Z" fill="${leaf}" opacity="${.62+i*.08}"/>
      <path d="M0 0Q${length*.3} -4 ${length*.77} -8" fill="none" stroke="#e7f9ce" stroke-width=".65"/></g>`;
  }).join(""));
  return `<svg class="sprig" aria-hidden="true" viewBox="0 0 64 76"><g transform="translate(32 0)">
    <path d="M0 72Q${11*bend} 43 0 20" fill="none" stroke="#d4ddad" stroke-width="1.6" stroke-linecap="round"/>
    ${frond}<g transform="translate(0 18) rotate(${turn})">${petalRing([stem, flower], 220)}</g>
    ${stem===flower?"":`<path d="M${bend*5} 49Q${bend*23} 41 ${bend*21} 26" fill="none" stroke="${leaf}" stroke-width="1.4"/>
      <circle cx="${bend*21}" cy="25" r="4" fill="${petal}" stroke="#ffe9c5"/>`}
  </g></svg>`;
}
