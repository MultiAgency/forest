// A single 390 × 480 stage, bottom aligned like the vector fallback.
import { Application, Container, Graphics, GraphicsContext, GraphicsPath, Sprite as PixiImage, Texture, isWebGLSupported } from "./pixi.min.mjs";
import { paperFilter } from "./procedural.ts";
import { watercolor } from "./watercolor.ts";
import { blooms, blossom, glints, petalPath } from "./clearing-model.ts";
import type { Kit } from "./watercolor.ts";
import type { Model, Opening, Point } from "./clearing-model.ts";
import type { Sprig } from "./contract.ts";
import type { Cues } from "./clearing.ts";

type Glints = ReturnType<typeof glints>;

export async function createGrove(fallback: (error: unknown) => void) {
  if (!isWebGLSupported()) throw Error("WebGL unavailable");
  const resolution = () => Math.min(2, devicePixelRatio);
  const app = new Application();
  await app.init({width:390, height:480, resolution:resolution(),
    preference:"webgl", antialias:true, autoStart:false, background:0x061127});
  const canvas = app.canvas;
  canvas.id = "grove";
  canvas.setAttribute("aria-hidden", "true");
  const textures = new Set<Texture>();
  app.ticker.maxFPS = 40;
  const stage = app.stage.addChild(new Container());
  const paper = paperFilter();
  const group = (parent=stage) => parent.addChild(new Container());
  const backdrop = group();
  backdrop.pivot.set(195,480);
  backdrop.position.set(195,480);
  const mountains = group(backdrop), stars = group(backdrop), mist = group(backdrop);
  const light = group(), flies = group(), roots = group(), rear = group(), flames = group(), sparks = group();
  const front = group(), effects = group(), spirit = group(), cargo = group();
  const {sin, cos, PI} = Math;
  let seed = 23;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function addImage(layer: Container, texture: Texture, x: number, y: number, w: number, h: number, tint=0xffffff) {
    const s = layer.addChild(new PixiImage(texture));
    s.anchor.set(.5); s.position.set(x,y); s.width = w; s.height = h; s.tint = tint;
    return s;
  }
  // Generate texture art once. No network assets or per-frame canvas uploads.
  function paint(w: number,h: number,fn: (g: CanvasRenderingContext2D) => void) {
    const canvas = document.createElement("canvas");
    canvas.width = 2*w; canvas.height = 2*h;
    const ctx = canvas.getContext("2d")!;
    ctx.scale(2,2);
    fn(ctx);
    const texture = Texture.from(canvas);
    textures.add(texture);
    texture.once("destroy", () => textures.delete(texture));
    return texture;
  }
  const glow = paint(96,96, g => {
    const fade = g.createRadialGradient(48,48,0,48,48,48);
    ["#fff","#ffffffad","#ffffff52","#ffffff18","#ffffff00"].forEach((v,i)=>fade.addColorStop(i/4,v));
    g.fillStyle = fade; g.fillRect(0,0,96,96);
  });
  const point = paint(8,8,g => { g.fillStyle="#fff"; g.beginPath(); g.arc(4,4,3.8,0,2*PI); g.fill(); });
  function shine(layer: Container,x: number,y: number,w: number,h: number,color: number,alpha=1) {
    const s = addImage(layer,glow,x,y,w,h,color);
    s.alpha = alpha; s.blendMode = "add";
    return s;
  }
  const starsInSky = Array.from({length:80},(_,i)=>{
    const r=i%7===0?2.4:1.35;
    return addImage(stars,point,random()*390,random()*171,r,r,0xfff7de);
  });
  const mists = Array.from({length:7},(_,i)=>
    shine(mist,0,235+i*10,240+random()*100,26+random()*46,0x9cbeff,.18));
  const shadows = ([[83,417,156,20],[300,420,92,17],[320,366,154,26]] as const).map(([x,y,w,h])=>
    addImage(light,glow,x,y,w,h,0x050912));
  const embers=shine(light,195,414,215,54,0xff3d08);
  const pool=shine(light,195,414,470,144,0xff9e32);
  const bloom=shine(light,195,375,340,325,0xff7021);
  const heat=shine(light,195,390,142,148,0xff7c18);
  const insects=Array.from({length:25},(_,i)=>{
    const color=i%3 ? 0xc8ff92 : 0xffdf69;
    return {x:random()*390,y:244+random()*143,
      aura:shine(flies,0,0,24,24,color),dot:addImage(flies,point,0,0,2.8,2.8,color)};
  });
  const tongues = flames.addChild(new Graphics());
  flames.position.set(195,412);
  const cinders = Array.from({length:36},(_,i)=>
    addImage(sparks,point,0,0,1.6+random()*2,3+random()*3,i%2?0xffc44e:0xfff3a3));
  const painting = watercolor({
    mountains, rear, front, cargo, spirit, addImage, shine, point, paint
  });

  const atmosphere = campEffects(effects, addImage, shine, point);
  const echo = memoryPulse(roots, effects, shine);
  stage.filters = [paper];
  stars.alpha = .24;
  mist.alpha = .48;
  let c: Model, cues: Cues, visible = false, burst = 0, time = 0, destroyed = false;
  function frame(ticker: {readonly deltaMS: number}) {
    const dt = cues.reduced ? 0 : Math.min(.06,ticker.deltaMS/1000);
    time += dt;
    const t = cues.reduced ? 0 : time, level = c.fire;
    const hot=level==="blazing", burning=hot||level==="burning", low=level==="embers";
    const power = hot ? 1 : burning ? .64 : low ? .16 : 0;
    burst=Math.max(0,burst-dt*1.25);
    const pulse=power*(.91+sin(t*11)*.06+sin(t*7.1)*.045+sin(t*23)*.026)+burst*.34;
    atmosphere.animate(t,pulse,burning,low,cues.reduced);
    painting.animate(t,c,cues,pulse);
    echo(spirit, cues.echo, cues.reduced);

    starsInSky.forEach((s,i)=>s.alpha=.52+.4*sin(i*19+t*(1+i%3*.4)));
    mists.forEach((s,i)=>s.x=38+i*51+sin(t*.16+i*5)*55);

    insects.forEach(({x,y,aura,dot},i)=>{
      dot.position.set(x+19*sin(t*.52+i*2),y+11*cos(t*.6+i*9)+sin(t*2+i)*2);
      aura.position.copyFrom(dot.position);
      dot.alpha=.68*Math.pow(.5+.5*sin(t*(.54+i%5*.08)+i*21),3);
      aura.alpha=dot.alpha*.55;
    });
    shadows.forEach((s,i)=>{
      s.alpha=.5+pulse*.48;
      s.x=[83,300,320][i]!+(i===0?-1:1)*pulse*21;
    });
    // Once the flames die down, keep the light close to the coals.
    embers.alpha=pulse*(low ? 1.65 : .83);
    pool.alpha=low ? 0 : pulse*.74;
    bloom.alpha=low ? 0 : pulse*.44;
    heat.alpha=pulse*.86;
    bloom.x=195+sin(t*5)*6; heat.y=389-9*pulse;
    flames.visible=burning;
    if(burning) {
      const size=.73;
      flames.scale.set(((hot?1:.71)+burst*.1)*size,((hot?1:.6)+burst*.17)*size);
      tongues.clear();
      // Bent cubic silhouettes share a base, with independently moving tips.
      for(const [x,w,height,phase,color] of [
        [-19,26,73,1,0xe94719],[18,26,83,3,0xff601a],[0,31,113,5,0xff9326],
        [-10,23,69,2,0xffbf34],[11,20,57,4,0xffdd49],[0,18,44,0,0xfff6b5]
      ] as const) {
        const f=t*5+phase, h=height*(1+sin(f)*.084+cos(2.8*f)*.034);
        // Narrow translucent washes split into wisps above the coals.
        const sway=sin(f*.78)*9, tip=x+sway+cos(f*1.4)*7;
        const a=w*.85;
        tongues.moveTo(x-a,3)
          .bezierCurveTo(x-a*1.3,-h*.38,x+sway+5,-h*.39,tip,-h)
          .bezierCurveTo(x+sway+9,-h*.78,x+a*.64,-h*.52,x+a,-h*.29)
          .quadraticCurveTo(x+a*1.35,9,x-a,3).fill({color,alpha:.68});
      }
    }
    cinders.forEach((s,i)=>{
      const u=(t*(.4+i%5*.063)+i*.618)%1;
      s.visible=i<(hot?24:burning?10:low?3:0)+burst*12;
      if(!s.visible)return;
      s.position.set(195+sin(i*17)*(20+u*38)+sin(t*3+i)*8,404-u*(low?42:148+i%7*8));
      s.rotation=.4*sin(t*3+i);s.alpha=sin(PI*u)*(low? .48:.94)*.64;
    });
  }

  function sync() {
    app.stop();
    if (!visible || !c || destroyed) return;
    if (cues.reduced) burst = 0;
    frame({deltaMS:0});
    app.render();
    if (!cues.reduced) app.start();
  }

  function resize() {
    const {clientWidth:w,clientHeight:h} = canvas;
    if (!w || !h || destroyed) return;
    app.renderer.resize(w,h,resolution());
    const scale = w/390;
    painting.resize(h/scale);
    backdrop.scale.set(Math.max(1,h/(480*scale)));
    stage.scale.set(scale);
    stage.position.set(0,h-480*scale);
    sync();
  }
  function onResize() {
    try { resize(); } catch(error) { fallback(error); }
  }
  const observer = new ResizeObserver(onResize);
  observer.observe(canvas);
  // Moving between displays can leave the CSS size unchanged. Watch the
  // actual density even above the cap, so a later move back is detected.
  let density: MediaQueryList;
  function watchDensity() {
    if (destroyed) return;
    density = matchMedia(`(resolution: ${devicePixelRatio}dppx)`);
    density.addEventListener("change", watchDensity, {once:true});
    if (app.renderer.resolution !== resolution()) onResize();
  }
  watchDensity();
  function contextLost() { fallback("WebGL context lost"); }
  canvas.addEventListener("webglcontextlost", contextLost);
  app.ticker.add(frame);
  return {
    canvas,
    paint(place: Model, was?: Model | null, opening?: Opening | null) {
      c = place;
      painting.select(c);
      atmosphere.select(c,glints(c,was,opening?.spell),time,blooms(c,opening),opening?.spell);
      ["bench","log pile","tent"].forEach((item,i)=>shadows[i]!.visible=c.things.includes(item));
      burst = was && c.fed > was.fed && c.fire === "blazing" ? 1 : 0;
    },
    update(state: Cues, shown: boolean) {
      cues = state;
      visible = shown;
      if (shown && (canvas.clientWidth !== app.screen.width || canvas.clientHeight !== app.screen.height ||
                    app.renderer.resolution !== resolution())) resize();
      else sync();
    },
    destroy() {
      destroyed = true;
      observer.disconnect();
      density.removeEventListener("change", watchDensity);
      canvas.removeEventListener("webglcontextlost", contextLost);
      app.destroy(false, {children:true});
      atmosphere.release();
      for (const texture of textures) texture.destroy(true);
    }
  };
}

function campEffects(effects: Container, addImage: Kit["addImage"], shine: Kit["shine"], point: Texture) {
  const lamp = shine(effects,316,281,124,130,0xffb454);
  const smoke = Array.from({length:3}, () => shine(effects,0,0,40,32,0xa89687));
  const steam = [0,1].map(() => effects.addChild(new Graphics())
    .moveTo(0,0).bezierCurveTo(-9,-9,9,-13,0,-24).stroke({width:2,color:0xfff7df,cap:"round"}));
  const dust = Array.from({length:30},()=>addImage(effects,point,0,0,4,4,0xd6ffae));
  // One blossom per new thing, as many as the dust allows. Its petals share a
  // context that is redrawn only when a spell lands; opening is transform only.
  const blossoms = Array.from({length:3}, () => {
    const context = new GraphicsContext(), bloom = effects.addChild(new Container());
    const petals = Array.from({length:9}, () => bloom.addChild(new Graphics(context)));
    bloom.addChild(new Graphics().circle(0,0,4.6).fill(0x633e34).stroke({width:1,color:0xfff1b8})
      .circle(0,0,2).fill(0xffd278));
    bloom.visible = false;
    return {context, bloom, petals};
  });

  let place: Model, glints: Glints, arrival: number, spots: readonly Point[] = [];
  return {
    select(c: Model, points: Glints, time: number, opening: readonly Point[], spell: Sprig | undefined) {
      place = c;
      glints = points;
      arrival = time;
      spots = opening;
      glints.forEach(([,,,,color=0xd6ffae],i) => { if (dust[i]) dust[i].tint = color!; });
      lamp.visible = c.things.includes("lantern");
      if (!spots.length) return;
      const {petal, petals:count, radius, turn} = blossom(spell!), shape = new GraphicsPath(petalPath(radius));
      blossoms.slice(0, spots.length).forEach(({context, bloom, petals}) => {
        context.clear().path(shape).fill({color:petal, alpha:.76}).stroke({width:.65, color:petal})
          .moveTo(0,-2).lineTo(0,2-radius).stroke({width:.65, color:0xfff6ce});
        bloom.rotation = turn*Math.PI/180;
        bloom.scale.set(.75);
        petals.forEach((g,j) => { g.visible = j < count; g.rotation = 2*Math.PI*j/count; });
      });
    },
    release() { for (const {context} of blossoms) context.destroy(); },
    animate(t: number,pulse: number,burning: boolean,low: boolean,reduced: boolean) {
      lamp.alpha=.36+.065*Math.sin(4*t);
      steam.forEach((s,i)=>{
        s.visible=place.things.includes("kettle") && burning;
        const u=reduced ? .25+i*.35 : (t/2.4+i*.5)%1;
        s.position.set(226+i*7+6*u,316-20*u);
        s.scale.x=i?-1:1;
        s.alpha=.4*Math.sin(Math.PI*u);
      });
      smoke.forEach((s,i)=>{
        s.visible=low;
        const u=(t/3.4+i/3)%1;
        s.position.set(182+i*13+Math.sin(5*u)*6,409-55*u);
        s.alpha=.28*Math.sin(Math.PI*u);
      });
      // The plate's unfurl: petals overshoot, then settle as the blossom drifts up and fades.
      const age=t-arrival, u=age/1.8;
      blossoms.forEach(({bloom,petals},i)=>{
        bloom.visible=!reduced && i<spots.length && u<1;
        if(!bloom.visible) return;
        bloom.position.set(spots[i]![0],spots[i]![1]-12*(1-(1-u)**2));
        bloom.alpha=.95*Math.max(0,Math.min(1,u/.08,(1-u)/.38));
        petals.forEach((g,j)=>{
          const p=Math.max(0,Math.min(1,(age-.03*j)/.52));
          g.scale.set(p<.7 ? .1+1.02*(1-(1-p/.7)**2) : 1.12-.12*(p-.7)/.3);
        });
      });
      dust.forEach((s,i)=>{
        const u=(t-arrival-i%10*.07)/1.1;
        s.visible=!reduced && i<glints.length && u>0 && u<1;
        if(s.visible) {
          const [x,y]=glints[i]!;
          s.position.set(x,y-20*u); s.alpha=Math.sin(Math.PI*u);
        }
      });
    }
  };
}

function memoryPulse(roots: Container, effects: Container, shine: Kit["shine"]) {
  const paths: readonly (readonly [delay: number, points: readonly Point[]])[]=[
    [0, [[0,391],[32,400],[59,423],[104,431],[139,452],[183,455],[215,450],[243,432],[262,412]]],
    [2, [[59,423],[83,452],[102,458],[118,475]]],
    [3, [[104,431],[127,420],[132,400]]],
    [5, [[183,455],[207,469],[231,465]]],
    [7, [[243,432],[273,440],[293,460],[325,455]]]
  ];
  const threads=roots.addChild(new Graphics());
  const tips=paths.map(()=>shine(roots,0,0,32,22,0xffbf53));
  const signal=shine(effects,0,0,27,27,0xffce64);
  const arrival=shine(effects,0,0,126,116,0xffb84f);
  return (spirit: Container,start: number | null | undefined,reduced: boolean)=>{
    const age=(performance.now()-Number(start))/1000;
    roots.visible=start!=null && !reduced && age<2.9;
    arrival.visible=signal.visible=roots.visible;
    if(!roots.visible)return;

    // Filaments grow together at forks, then recede into the forest floor.
    const fade=Math.min(1,(2.9-age)/1.1);
    threads.clear();
    paths.forEach(([delay,points],i)=>{
      const progress=age*5-delay, tip=tips[i]!;
      tip.visible=progress>=0 && progress<points.length;
      if(progress<0)return;
      let [x,y]=points[0]!;
      threads.moveTo(x,y);
      for(let j=1;j<points.length && progress>j-1;j++){
        const u=Math.min(1,progress-j+1);
        x+=(points[j]![0]-x)*u;
        y+=(points[j]![1]-y)*u;
        threads.lineTo(x,y);
      }
      threads.stroke({color:0xffda83,width:i ? .95 : 1.6,alpha:fade*(i ? .65 : .94),cap:"round"});
      tip.position.set(x,y);
      tip.alpha=fade*Math.min(1,points.length-progress);
    });
    const u=Math.max(0,Math.min(1,(age-1.6)/.58));
    signal.position.set(262+(spirit.x-262)*u+Math.sin(Math.PI*u)*13,412+(spirit.y-412)*u);
    signal.alpha=Math.sin(Math.PI*u);
    arrival.position.copyFrom(spirit.position);
    arrival.alpha=Math.max(0,1-Math.abs(age-2.18)/.7)*.82;
  };
}
