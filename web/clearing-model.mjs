// A renderable place contains no drafts, commands, player credentials or engine objects.
// Fire stages and discoveries have already been decided by the server.
export const hasFlames = c => c.lit && c.fire !== "embers";
export const LOGS = [[301,424], [325,424], [313,404]];
// Dry brush grows along the verge. Leave a break beneath the spirit
// so even its finest threads have dark ground behind them.
export const BRUSH = [
  [15,382,47], [42,367,35], [62,378,27], [86,358,36], [108,361,22],
  [125,373,28], [156,365,16], [286,364,21], [308,359,29], [339,373,43],
  [354,379,30], [382,367,44]
];
export const logCount = c => c.things.includes("log pile") ? c.logs ?? 3 : 0;
export const freshFire = (c, was) => c.fed > (was.fed || 0) && was.mark === c.mark;

// Things the spirit can imagine before anything is made. Both renderers paint
// these from one drawing. A sign's words are never imagined.
export const DREAMABLE = ["bunting", "tent", "hammock", "rug", "bench", "lantern", "stones", "flowers"];

// A review is pictured whole or not at all.
export const pictured = demo => demo && (demo.things || []).every(t => DREAMABLE.includes(t)) ? demo : undefined;

export function clearingModel(data, prompt) {
  const home = data.clearings.find(c => c.name === data.you);
  const c = home ?? data.free?.[0];
  if (!c) return null;
  // Apply only the reviewed visual fields to a new drawing on each live snapshot.
  const demo = home && home.mark && !data.over && prompt?.mode === "confirm" &&
    prompt.question?.mark === home.mark ? pictured(prompt.demonstration) : null;
  // A review imagines its sky and the spirit's color; it never makes them. Changed sky is
  // half there either way, and the spirit tries a color on its threads alone.
  const live = {lichen:c.lichen ?? "green", mist:!!c.mist, aurora:!!c.aurora};
  const dreamSky = ["mist", "aurora"].filter(k => demo?.[k] != null && demo[k] !== live[k]);
  const distant = c.terrain === "ridge"
    ? data.clearings.filter(other => other.name !== c.name && other.lit).length : 0;
  return {
    name:c.name, terrain:c.terrain, title:c.title, mark:c.mark, look:c.look,
    sign:c.sign && {...c.sign},
    things:[...c.things], fire:c.fire || "", lit:!!c.lit, fed:c.fed || 0,
    logs:logCount(c), tended:c.tended || 0, lichen:live.lichen, threads:demo?.lichen ?? live.lichen,
    dream:(demo?.things || []).filter(t => !c.things.includes(t)), dreamSky,
    mist:live.mist || dreamSky.includes("mist"), aurora:live.aurora || dreamSky.includes("aurora"),
    distant:Math.min(9, distant)
  };
}

// A new lesson elsewhere can change the threads without changing anything at home.
export function memoryModel(data) {
  return {lessons:data.phrases?.length || 0, rings:data.rings || 0,
    composed:data.last?.status === "merged" && !!data.last.composed};
}

export function spiritHome(c, attentive=false) {
  return attentive ? [265,297] : c.fire === "cold" ? [258,411] : c.fire === "embers" ? [252,368] :
    c.things.includes("kettle") ? [274,295] : [247,304];
}

// One path and impact clock for both renderers. A log stays on the pile until pickup.
export function carryPose(was, c, progress) {
  const [x,y] = LOGS[logCount(was)-1] || LOGS[2];
  const route = [[0,...spiritHome(was)], [.29,x,y-28], [.56,260,333], [.79,204,352], [1,...spiritHome(c)]];
  const i = route.findIndex(([at], i) => i && progress <= at);
  const [a, ax, ay] = route[i-1], [b, bx, by] = route[i];
  const u = (progress-a)/(b-a);
  const spirit = [ax+(bx-ax)*u, ay+(by-ay)*u];
  const log = i === 1 ? [x,y-28] : i === 4 ? [ax+(195-ax)*u,ay+(390-ay)*u] : spirit;
  return {spirit, log, tilt:i === 4 ? .21*u : 0};
}

export const rand = n => (Math.sin(n * 127.1) * 43758.5453) % 1 / 2 + .5;

export const filament = color => color === "silver" ? "#d6edff" : color === "copper" ? "#f6b596" : "#b6dec0";

const SPOT = { bench: [88, 392], lantern: [316, 282], stones: [195, 428], "fire pit": [195, 412], tent: [322, 330], rug: [195, 452], hammock: [84, 330], bunting: [195, 250], "log pile": [350, 440], kettle: [195, 340], flowers: [100, 455], sign: [84, 345] };  // where the spirit's magic shows

// A spell's blossom, the same on its Chronicle plate and where it lands.
// Relatives share the leaf; the petals belong to the expression.
export function blossom([stem, flower]) {
  return {leaf:["#88bda1","#9bbcd1","#b8ca81","#6bbdb8"][stem % 4],
    petal:["#ffb393","#bee7fa","#d3b3ff","#f4d081","#efacab"][flower % 5],
    petals:5+(flower>>>5)%5, radius:10+(flower>>>10)%5, turn:flower%57};
}
export const petalPath = radius => `M0 1Q-8 -8 0 -${radius}Q8 -8 0 1`;

// The things a change just made here. Entering a place makes nothing.
export const added = (c, was) => !was || was.mark !== c.mark ? [] :
  c.things.filter(t => SPOT[t] && !was.things.includes(t));

// A spell that built something arrives in its own colors. Other changes keep the renderer's green.
export function glints(c, was, spell) {
  const colors = spell && blossom(spell);
  return added(c, was).flatMap(t => Array.from({length:10}, (_,i) =>
    [SPOT[t][0]+rand(i)*90-45, SPOT[t][1]+rand(i+9)*50-30, 1.5+rand(i+3)*2, i*.07,
      colors && (i%3 === 2 ? colors.leaf : colors.petal)]));
}

// An opening names a spell and the things it is responsible for: what a cast
// just made, or what a returning visitor finds. Its blossom opens just above
// each. The hearth's opens in front of the flames, the flowers' beside their
// bed, where the Chronicle button covers it on phones.
const BLOOM = { "fire pit": [195, 446], flowers: [152, 448] };
export const blooms = (c, opening) => !opening ? [] :
  opening.things.filter(t => SPOT[t] && c.things.includes(t)).map(t => BLOOM[t] || [SPOT[t][0], SPOT[t][1]-22]);

// The palette can change without replacing the individual spirit.
export function rosette(name, color) {
  const seed = Array.from(name).reduce((n,ch) => (n*31 + ch.codePointAt(0)) >>> 0, 0) % 65521;
  const palette = color === "silver"
    ? [["#698bb2","#bed7e6","#7095a5","#94adc9"],["#e4f4ff","#bdc9ff","#fffdfa","#c8f1fa"]]
    : color === "copper"
    ? [["#9d4948","#d37358","#934431","#b97063"],["#ef8e64","#dd6d51","#ffd7aa","#efab94"]]
    : [["#579c8b","#92b599","#397a75","#73aa89"],["#c6d68b","#91bb76","#d6e4ab","#86c7a5"]];
  const whorl = (count, size, offset, colors) => Array.from({length:count}, (_,i) => {
    const k = seed+offset+i;
    return {angle:(i+rand(k)*.34)*360/count, width:size, length:size*(.76+rand(k+28)*.38),
      color:colors[i%colors.length]};
  });
  return {seed, lobes:[...whorl(11,1,0,palette[0]), ...whorl(8,.72,40,palette[1])]};
}

export function signLines(c) {
  const inscription=c.sign?.to ? "→ "+c.sign.to : c.sign?.text || c.title || c.name || "";
  const letters=Array.from(inscription);
  // The map shows the full inscription when the board runs out of room.
  if (letters.length>30) {
    const space=letters.lastIndexOf(" ",29);
    const end=space>=20 ? space : 29;
    letters.splice(letters[end-1]==="." ? end-1 : end,letters.length,"…");
  }
  const breaks=letters.map((ch,i)=>ch===" "?i:0).filter(i=>i>=letters.length-17 && i<=17 && i>0);
  const middle=letters.length/2;
  const fold=breaks.sort((a,b)=>Math.abs(a-middle)-Math.abs(b-middle))[0] || Math.ceil(middle);
  return letters.length<=14 ? [inscription] : [letters.slice(0,fold).join(""),letters.slice(fold).join("").trim()];
}

// A woven spell carries the first two notes of its ancestor, just as it carries its stem.
export function spellNotes([stem, flower]) {
  const scale = [392, 440, 523.25, 587.33, 659.25, 784, 880, 1046.5];
  const start = stem % 4;
  const answer = (flower >>> 8) % 4 + 2;
  return [scale[start], scale[start + 1 + (stem >>> 5) % 3],
          scale[answer + 1 + (flower >>> 16) % 2], scale[answer]];
}
