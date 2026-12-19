import { Filter, GlProgram, type Texture } from "./pixi.min.mjs";
import { BRUSH, rosette, signLines } from "./clearing-model.ts";
import type { Model } from "./clearing-model.ts";
export { clearingSeed, paperFilter, clearingWash, campTextures };

type Brush = CanvasRenderingContext2D;
export type Paint = (w: number, h: number, fn: (g: Brush) => void) => Texture;
type Ink = [fill?: string | null, stroke?: string, width?: number];

// One seed per named place. A new visit, build or renderer switch uses the
// same valley without persisting extra world state.
function clearingSeed(name: string) {
  let value=2166136261;
  for(const char of name) value=Math.imul(value^char.codePointAt(0)!,16777619);
  return value>>>0;
}

function washRandom(seed: number) {
  return () => {
    seed=(Math.imul(1664525,seed)+1013904223)>>>0;
    return seed/4294967296;
  };
}

// A single paper pass over the entire clearing, including the moving layers.
// A stationary paper tooth displaces edges. Let dark pigment pool where the
// neighbouring washes differ, keeping the centers of highlights luminous.
function paperFilter() {
  const vertex=`
    in vec2 aPosition;
    out vec2 vTextureCoord;
    uniform vec4 uInputSize, uOutputFrame, uOutputTexture;
    void main() {
      vec2 p=aPosition*uOutputFrame.zw+uOutputFrame.xy;
      gl_Position=vec4(p.x*2.0/uOutputTexture.x-1.0,
        (p.y*2.0/uOutputTexture.y-1.0)*uOutputTexture.z,0.,1.);
      vTextureCoord=aPosition*uOutputFrame.zw*uInputSize.zw;
    }`;
  const fragment=`
    in vec2 vTextureCoord;
    uniform sampler2D uTexture;
    uniform vec4 uInputClamp, uInputPixel;
    out vec4 finalColor;
    float grain(vec2 p) {
      vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
      q+=dot(q,q.yzx+33.33);
      return fract((q.x+q.y)*q.z)-.5;
    }
    vec3 wash(vec2 uv) {
      return texture(uTexture,clamp(uv,uInputClamp.xy,uInputClamp.zw)).rgb;
    }
    void main() {
      vec2 px=uInputPixel.zw, p=floor(vTextureCoord*uInputPixel.xy);
      float dry=grain(p), tooth=grain(floor(p*.49));
      vec2 uv=vTextureCoord+px*vec2(dry+tooth,tooth-dry)*.56;
      vec3 c=wash(uv);
      vec3 wet=(wash(uv+px*vec2(1.,1.4))+wash(uv-px*vec2(1.,1.4)))*.5;
      vec3 pigment=mix(c,wet,.105)-.105*abs(c-wet);
      finalColor=vec4(pigment+(dry*.061+tooth*.035)*(.3+pigment),1.);
    }`;
  return new Filter({glProgram:GlProgram.from({vertex,fragment}), resolution:"inherit"});
}

function clearingWash(paint: Paint,seed: number,terrain: Model["terrain"]) {
  const r=washRandom(seed), {sin,cos,PI}=Math;
  return paint(390,480,g=>{
    function gradient(y: number,h: number,colors: readonly string[]) {
      const wash=g.createLinearGradient(0,y,0,y+h);
      colors.forEach((color,i)=>wash.addColorStop(i/(colors.length-1),color));
      return wash;
    }
    function pool(x: number,y: number,w: number,h: number,color: string) {
      g.save();g.translate(x,y);g.scale(w,h);
      const shade=g.createRadialGradient(0,0,0,0,0,1);
      shade.addColorStop(0,color);shade.addColorStop(1,"transparent");
      g.fillStyle=shade;g.fillRect(-1,-1,2,2);g.restore();
    }
    function line(x: number,y: number,u: number,v: number,color: string,width: number) {
      g.strokeStyle=color;g.lineWidth=width;g.beginPath();g.moveTo(x,y);g.lineTo(u,v);g.stroke();
    }
    function dot(x: number,y: number,radius: number,color: string) {
      g.beginPath();g.arc(x,y,radius,0,2*PI);g.fillStyle=color;g.fill();
    }
    function pine(x: number,y: number,h: number,color: string) {
      const lean=(r()-.5)*h*.08;
      line(x,y,x+lean,y-h,color,h*.018);
      g.fillStyle=color;
      for(let i=0;i<18;i++) {
        const a=.02+i*.048, base=y-h*(1-a), cx=x+lean*(1-a);
        for(const side of [-1,1]) {
          const len=h*(.018+a*.22)*(.56+r()*.57)*side;
          g.beginPath();g.moveTo(cx,base-h*.046);
          g.quadraticCurveTo(cx+len*.52,base+h*.052,cx+len,base+h*.061);
          for(let j=8;j>=0;j--)g.lineTo(cx+len*j/9,base+h*(.06+r()*.061));
          g.closePath();g.fill();
          if(h>100) for(let j=0;j<13;j++){
            const u=j/13;
            const x=cx+len*u, y=base+h*(.028+.04*u);
            line(x,y,x+len*(.12+r()*.26),y+h*(.018+r()*.066),color,h*.005);
          }
        }
      }
    }
    g.fillStyle=gradient(0,194,["#091433","#253d88","#6272b1","#d4afc8","#f8c39f"]);
    g.fillRect(0,0,390,480);
    for(let i=0;i<120;i++)pool(r()*390,r()*202,12+r()*92,4+r()*39,i%2?"#c3cfff23":"#11133524");
    for(let i=0;i<160;i++)dot(r()*390,r()*150,r()*.66+.12,"#f9ead0ac");
    const moon=129+81*r();
    pool(moon,91,75,75,"#ffdeada8");pool(moon,91,27,27,"#ffebbcc5");
    dot(moon,91,11,"#fff2d2");
    for(let i=0;i<19;i++)dot(moon+r()*13-6,91+r()*13-6,r()*1.65,"#e5b89136");
    // Recursive broken ridgelines, followed by a wash of valley mist.
    function ridge(x: number,y: number,u: number,v: number,roughness: number) {
      if(u-x<1.5){g.lineTo(u,v);return;}
      const mid=(u+x)/2, z=(y+v)/2+(r()-.5)*roughness;
      ridge(x,y,mid,z,roughness*.63);ridge(mid,z,u,v,roughness*.63);
    }
    ["#7776ac","#505d98","#30467c","#233967"].forEach((color,i)=>{
      let y=174+i*29;
      const peak=i%2 ? 73+r()*80 : 224+r()*72;
      g.beginPath();g.moveTo(0,y);
      ridge(0,y+7,peak,y-26,57);ridge(peak,y-26,390,y+8,65);
      g.lineTo(390,360);g.lineTo(0,360);
      g.fillStyle=gradient(y-24,74,[color,"#a4a8d1",color]);g.fill();
      g.save();g.clip();
      for(let j=0;j<58;j++){
        const x=r()*390;
        g.beginPath();g.moveTo(x,y-42);
        ridge(x,y-42,x+24+r()*62,y+23,24);
        g.lineTo(x+22,y+13);
        g.fillStyle=j%2?"#efc6ca19":"#1a286c1d";g.fill();
      }
      g.restore();
      for(let j=0;j<15;j++)pool(r()*390,y+18+r()*31,40+r()*80,9+r()*13,"#ffe6eb3d");
    });
    ["#294677","#18375d","#102845"].forEach((color,i)=>{
      const count=100-i*33;
      for(let j=0;j<count;j++){
        const x=j*390/count+r()*5, h=(18+i*18+r()*26)*(1+Math.abs(x-195)/190);
        pine(x,294+i*19+sin(x*.021)*11,h,color);
      }
      if(i<2) for(let j=0;j<10;j++)pool(r()*390,279+i*16,94,28,"#a0c8e556");
    });
    g.fillStyle=gradient(305,175,["#193855","#274352","#172937","#09192a"]);
    g.beginPath();g.moveTo(-10,302);g.quadraticCurveTo(195,333,400,304);
    g.lineTo(400,490);g.lineTo(-10,490);g.fill();
    for(let i=0;i<130;i++)pool(r()*390,319+r()*170,16+r()*71,r()*13+3,i%2?"#081b3080":"#58948930");
    for(let i=0;i<1600;i++){
      const x=r()*390,y=319+r()*162;
      line(x,y,x+r()*9,y-r()*1.4,i%3?"#040f2038":"#a2b49a42",r()+.2);
    }
    for(let i=0;i<200;i++){
      const x=r()*390,y=319+r()*24;
      line(x,y,x-2+r()*6,y-r()*8,"#66969a40",1);
    }
    // Framing boughs and delicate understory leave the hearth open.
    for(const side of [-1,1]) {
      g.save();if(side===-1){g.translate(390,0);g.scale(-1,1);}
      if(!["meadow","ridge"].includes(terrain)) {
        pine(56,332,180+r()*72,"#0c223a");
        pine(12,359,383+r()*60,"#081933");
        for(let j=0;j<80;j++) {
          const x=22+r()*68;
          line(x,303+r()*54,x+12,319+r()*43,"#15375352",1);
        }
        for(let j=0;j<5;j++) {
          const y=j*32-20,end=75+r()*89-j*10;
          line(0,y,end,y+42,"#081931",5);
          for(let i=0;i<56;i++) {
            const x=r()*end, base=y+42*x/end;
            const depth=(1-x/end)*24+6;
            line(x,base,x+r()*19,base+depth*r(),"#0a1d34d8",.7+2*r());
          }
        }
      }
      for(let i=0;i<26;i++) {
        const x=r()*64,y=380+r()*110,h=13+r()*41;
        const angle=r()*2-1;
        g.save();g.translate(x,y);g.rotate(angle);
        line(0,0,0,-h,"#477065",.7);
        for(let j=1;j<10;j++)for(const d of [-1,1]){
          const w=sin(j*PI/10)*h*.16;
          line(0,-h*j/10,d*w,-h*j/10-w*.73,i%3?"#346166":"#186064",1.5);
        }
        if(i%4===0)dot(0,-h,1+r(),"#dfc28c");
        g.restore();
      }
      g.restore();
    }
    // The trunks reach the top of the painting, including the extra sky on tall phones.
    if(terrain==="birch") birches(g,washRandom(seed+3));
  });
}

function campTextures(paint: Paint) {
  const r=washRandom(813);
  const log=paint(110,74,g=>{
    const bark=g.createLinearGradient(0,6,0,65);
    ["#e7af66","#95502b","#532a23","#241624"].forEach((c,i)=>bark.addColorStop(i/3,c));
    g.fillStyle=bark;g.beginPath();g.roundRect(7,7,78,60,18);g.fill();
    for(let i=0;i<62;i++){
      const x=10+r()*49,y=11+r()*50;
      g.beginPath();g.moveTo(x,y);g.lineTo(x+9,y-1);g.lineTo(x+15+r()*16,y+2);
      g.strokeStyle=i%3?"#33192b85":"#f6c37393";g.lineWidth=1+r()*2;g.stroke();
    }
    for(const [size,color] of [[31,"#37202a"],[26,"#edb66d"],[22,"#bb6e36"],[20,"#e9a454"],[14,"#ab5e34"],[12,"#eda653"],[5,"#a65034"]] as const){
      g.fillStyle=color;g.beginPath();g.ellipse(81,37,size*.79,size,.16,0,Math.PI*2);g.fill();
    }
  });
  const pot=paint(220,332,g=>{
    const shape=(d: string,fill: string | CanvasGradient | null,stroke?: string,width=2)=>{
      const path=new Path2D(d);
      if(fill){g.fillStyle=fill;g.fill(path);}
      if(stroke){g.lineWidth=width;g.strokeStyle=stroke;g.stroke(path);}
    };
    g.lineCap="round";
    const frame="M6 326L110 8 214 326M110 8V80Q110 95 118 84M69 136Q64 80 110 80Q156 80 152 136";
    shape(frame,null,"#161020",7);shape(frame,null,"#856754",2);
    for(let i=0;i<4;i++)shape("M95 "+(29+i*5)+"l30 -5",null,"#ad784d",3);
    const copper=g.createLinearGradient(59,0,161,0);
    ["#351e31","#b26a45","#733536","#d68c53","#713234","#311f26"].forEach((c,i)=>copper.addColorStop(i/5,c));
    shape("M137 144C171 146 157 111 180 106L190 106Q178 108 172 145L147 166Z",copper,"#311826",4);
    const belly="M73 125Q112 120 147 125C178 184 156 195 110 195C64 195 42 179 73 125Z";
    shape(belly,copper,"#1c1222",4);
    g.save();g.clip(new Path2D(belly));
    const soot=g.createLinearGradient(0,130,0,194);
    soot.addColorStop(0,"#1f244443");soot.addColorStop(.74,"#ffc36012");soot.addColorStop(1,"#120f21");
    g.fillStyle=soot;g.fillRect(40,117,141,92);
    for(let i=0;i<430;i++){
      g.fillStyle=i%2?"#f7bf774d":"#2e122f54";
      g.fillRect(55+r()*110,120+r()*74,r()*4,1+r()*2);
    }
    g.restore();
    shape("M61 128Q110 97 159 128Q110 134 61 128Z",copper,"#211c34",4);
    shape("M105 112v-6h10v6",null,"#472029",6);
    shape("M63 144Q113 151 157 144M76 124Q100 115 121 118",null,"#f9c788",2);
  });
  return {log,pot};
}

// These washes become local Pixi textures. All curves and lettering are drawn
// from place data, including the sign, with no DOM measurements or image loads.
function brushes(g: Brush) {
  g.lineCap="round";
  g.lineJoin="round";
  function ink(path: Path2D,fill?: string | null,stroke?: string,width=1) {
    if (fill) { g.fillStyle=fill; g.fill(path); }
    if (stroke) { g.strokeStyle=stroke; g.lineWidth=width; g.stroke(path); }
  }
  function shape(d: string,...colors: Ink) { ink(new Path2D(d),...colors); }
  function oval(x: number,y: number,w: number,h: number,...colors: Ink) {
    const p=new Path2D();
    p.ellipse(x,y,w,h,0,0,Math.PI*2);
    ink(p,...colors);
  }
  function line(x: number,y: number,u: number,v: number,color: string,width=1) {
    g.strokeStyle=color; g.lineWidth=width;
    g.beginPath(); g.moveTo(x,y); g.lineTo(u,v); g.stroke();
  }
  return {shape,oval,line};
}

export function lichenTexture(paint: Paint,c: Model) {
  const {lobes}=rosette(c.name,c.lichen);
  return paint(72,60,g=>{
    const {shape,oval}=brushes(g);
    g.translate(36,30);
    g.save();
    g.scale(1,.77); g.rotate(-Math.PI/10);
    for (const {angle,width,length,color} of lobes) {
      g.save();
      g.rotate(angle*Math.PI/180); g.scale(width,length);
      shape("M-2-4C-9-13-3-13-8-18Q-12-23-6-24Q-6-29-1-26L1-22Q0-28 5-26Q10-27 9-22Q13-20 8-17C3-15 8-9 2-4Z",
        color,"#def7cba6",.65);
      shape("M-2-4Q-8-13-5-16L-8-21Q-1-19-2-13L1-18L5-20Q0-14 2-7Z","#204b4957");
      shape("M0-8Q-3-13 2-18L4-23M0-16L-4-20",null,"#ebffcfa6",.85);
      oval(-4,-23,.95,.95,"#edf5bf");
      g.restore();
    }
    g.restore();
    shape("M-13 0Q-11-10-3-7Q4-12 12-4Q16 6 5 9Q-7 13-13 0Z","#244e47");
    shape("M-11 1Q-6-7 0-5Q9-8 11 1Q7 8 0 7Q-9 9-11 1Z","#112f35");
    for(const [x,y,r] of [[-12,-12,3.3],[-6,-15,2],[15,6,2.4],[19,3,1.5]] as const) {
      oval(x,y,r,r*.82,"#fff2c2");
      oval(x,y,r*.71,r*.56,"#b65536");
    }
  });
}

function birches(g: Brush,r: () => number) {
  const {oval,line}=brushes(g);
  for(const [x,w] of [[19,24],[59,11],[334,14],[374,22]] as const) {
    const bark=g.createLinearGradient(x-w/2,0,x+w/2,0);
    bark.addColorStop(0,"#344667"); bark.addColorStop(.6,"#a7b6c8"); bark.addColorStop(1,"#657388");
    g.fillStyle=bark; g.fillRect(x-w/2,0,w,338);
    for(let i=0;i<60;i++){
      const y=r()*336;
      line(x-w/2+r()*w*.45,y,x+r()*w*.47,y-r()*3,"#152741aa",.4+r()*2);
    }
    oval(x,338,w*.85,4,"#102338");
  }
}

function landmark(g: Brush,c: Model,r: () => number) {
  const {shape,oval,line}=brushes(g);
  if(c.terrain==="river") {
    shape("M-10 313 Q100 293 201 312 T400 308V345Q310 329 200 346T-10 353Z","#385f81");
    for(let i=0;i<120;i++) {
      const x=r()*390,y=317+r()*24;
      line(x,y,x+4+r()*24,y-r()*2,i%5?"#98cae677":"#fcd9b5b0",.3+r());
    }
  } else if(c.terrain==="barn") {
    shape("M8 342V202L92 138 176 205V342Z","#543341","#341d2c",3);
    for(let i=0;i<32;i++) {
      const x=12+i*5.1;
      line(x,147+Math.abs(92-x)*.75,x+r()*2,339,i%2?"#b16a4c77":"#38203599",2+r()*3);
    }
    shape("M-4 211L92 133 188 211",null,"#17192b",12);
    shape("M0 205L92 130 188 205",null,"#9b7772",3);
    shape("M56 343V231H128V343",c.things.includes("lantern")?"#7d4931":"#130f22","#351f28",4);
    shape("M79 195V175H105V195Z","#1c1f33","#9b7772",2);
  } else if(c.terrain==="ridge") {
    shape("M-10 330L40 214l34 40 26-22 44 100ZM280 332l42-84 24 30 54-44v100Z","#24334a");
    shape("M40 214l34 40-18 30-26-18ZM322 248l23 30-6 22-16-13Z","#485370");
    for(let i=0;i<c.distant;i++) {
      const x=130+i*17,y=306-i%3*5;
      oval(x,y,9,8,"#ffad5036"); oval(x,y,2.2,2.2,"#ffbb77");
    }
  } else if(c.terrain==="meadow") {
    for(let i=0;i<280;i++) {
      const x=r()*390,y=325+r()*45;
      line(x,y,x+4,y-4-r()*9,"#69888b8c",.9);
      if(i%3===0) oval(x+4,y-9,1.3,.9,i%2?"#c7bbc7":"#c7987e");
    }
  }
}

function wildGrowth(g: Brush,c: Model,seed: number) {
  const {shape,oval,line}=brushes(g);
  const has=(item: string)=>c.things.includes(item);
  if(has("hay")) {
    for(const [x,y] of [[78,344],[128,349],[102,320],[312,369]] as const) {
      g.fillStyle="#b58a50"; g.fillRect(x-24,y-22,48,24);
      for(const d of [-9,9]) line(x+d,y-22,x+d,y+2,"#634029",2);
      line(x-20,y-19,x+20,y-20,"#e4c389",2);
    }
  }
  if(has("branches")) {
    for(const [x,y,s] of [[0,129,1],[390,112,-1],[0,199,.8],[390,219,-.8]] as const) {
      g.save(); g.translate(x,y); g.scale(s,Math.abs(s));
      shape("M0 0Q86 -6 160 42",null,"#352433",7);
      for(let i=0;i<20;i++) {
        const u=i/20,bx=u*160,by=u*u*46-4;
        shape(`M${bx} ${by}q-10 14 19 45q3-25-19-45`,i%2?"#1a4745":"#346059");
        if(i%3===2) oval(bx,by+19,2.3,6,"#dd8b44");
      }
      g.restore();
    }
  }
  if(!has("brush")) return;
  const r=washRandom(seed+5);
  for(const [x,y,h] of BRUSH){
    oval(x,y,23,4,"#10182b66");
    for(let j=0;j<13;j++) {
      const dx=r()*38-19, top=y-h*(.42+r()*.68)+Math.abs(dx)*.42;
      const color=["#b89264","#92634e","#d5b17c","#87625a"][j%4]!;
      const base=x+dx*.45, tip=x+dx+4;
      shape(`M${base} ${y}Q${base} ${top+9} ${tip} ${top}Q${base+2} ${top+12} ${base+1.5} ${y}`,color+"ab");
      if(j%3===0) oval(tip,top,.9,1.7,"#e8c28fc9");
      else line(base+dx*.14,(y+top)/2,tip-7,top+5,color+"8c",.75);
    }
  }
}

export function surroundings(paint: Paint,c: Model,seed: number) {
  return paint(390,480,g=>{
    landmark(g,c,washRandom(seed+3));
    wildGrowth(g,c,seed);
    furnish(g,c,seed);
  });
}

// Only what the spirit imagines, from the same drawings as the real things.
export function daydream(paint: Paint,c: Model,seed: number) {
  return paint(390,480,g=>furnish(g,{...c,things:c.dream,tended:0},seed));
}

// Soft blots that make a daydream waver. Seeded, so every frame study repeats.
export function ripple(paint: Paint) {
  const r=washRandom(9157);
  return paint(64,64,g=>{
    g.fillStyle="rgb(128,128,128)"; g.fillRect(0,0,64,64);
    for(let i=0;i<90;i++) {
      const x=r()*64,y=r()*64,size=4+r()*9,v=Math.floor(r()*255);
      for(const dx of [-64,0,64]) for(const dy of [-64,0,64]) {
        const wash=g.createRadialGradient(x+dx,y+dy,0,x+dx,y+dy,size);
        wash.addColorStop(0,`rgba(${v},${255-v},128,.55)`); wash.addColorStop(1,`rgba(${v},${255-v},128,0)`);
        g.fillStyle=wash; g.fillRect(x+dx-size,y+dy-size,2*size,2*size);
      }
    }
  });
}

function furnish(g: Brush,c: Model,seed: number) {
  const has=(thing: string)=>c.things.includes(thing);
  const {shape,oval,line}=brushes(g);
  if(has("bunting")) {
    shape("M-5 205Q195 274 395 205",null,"#ccbda4",1.5);
    for(let i=0;i<13;i++) {
      const u=(i+.5)/13,x=400*u-5,y=205+138*u*(1-u);
      shape(`M${x-9} ${y}h18l-9 19z`,["#d97762","#e9af64","#67a6ac"][i%3]!);
    }
  }
  if(has("tent")) {
    shape("M262 366L318 274 378 366Z","#b8663b","#613538",2);
    shape("M318 274L378 366H344Z","#824438");
    shape("M300 366L318 300 334 366Z","#2b2132");
    shape("M259 365L318 274 382 365",null,"#f4bb7b",1.4);
  }
  if(has("hammock")) {
    shape("M22 372V286M150 372V286",null,"#52372d",7);
    shape("M22 298q64 72 128 0-64 42-128 0Z","#bc916a","#f3cb98",1.5);
  }
  if(c.tended) {
    const wear=Math.min(16,c.tended), r=washRandom(seed+7);
    g.save(); g.globalAlpha=.11+wear*.022;
    shape("M213 433Q248 458 313 428",null,"#d9955c",6+wear);
    g.restore();
    for(let i=0;i<wear*2;i++) oval(235+r()*65,438+r()*12,2+r()*5,1.6,"#d9a57770");
    if(has("fire pit")) {
      oval(195,420,39+wear,13+wear*.6,"#170f19ad");
      for(let i=0;i<wear*3;i++) oval(195+Math.cos(i*2.4)*(40+r()*17),420+Math.sin(i*2.4)*(14+r()*8),1+r()*3,1.7,"#201321bd");
    }
  }
  if(has("rug")) {
    oval(195,452,96,19,"#8c3e57","#532b3d",2);
    oval(195,452,78,13,null,"#e8c27a",2);
    oval(195,452,38,6,"#b66274");
  }
  if(has("bench")) {
    shape("M47 398v28M129 396v27",null,"#4c342c",13);
    shape("M24 384q66-8 130-3l2 14q-66-4-131 4z","#a9733f","#4d302b",2);
    shape("M29 386q62-7 122-3",null,"#eeb36e",2);
    shape("M34 391q58-7 112-4",null,"#7b5230",2);
  }
  if(has("lantern")) {
    shape("M346 428V262q0-12-12-12h-20",null,"#533633",7);
    shape("M344 422V262q0-10-10-10h-19",null,"#b07e50",1.5);
    line(316,252,316,267,"#302427",2);
    shape("M305 266h22v30h-22z","#ffe7ad","#3e3029",2);
    shape("M301 266l15-8 15 8zM303 297h26", "#412d30","#2b2023",2);
    line(316,267,316,296,"#7b4c38",2);
  }
  if(has("stones")) {
    for(let i=0;i<11;i++) {
      const a=i*2*Math.PI/11,x=195+60*Math.cos(a),y=419+23*Math.sin(a);
      oval(x,y,13,7,"#555466","#242635",1.4);
      oval(x-2,y-3,9,3.8,"#a49784");
    }
  }
  if(has("flowers")) {
    const r=washRandom(seed+17);
    for(let i=0;i<12;i++) {
      const x=73+r()*65,y=443+r()*23;
      line(x,y,x+1,y-14,"#579276",2);
      for(let j=0;j<5;j++) oval(x+3*Math.cos(j*1.26),y-15+3*Math.sin(j*1.26),2,2,["#e88fa8","#f2d16b","#b9a2e6"][i%3]!);
      oval(x,y-15,1.8,1.8,"#ffe4a1");
    }
  }
  if(has("sign")) {
    g.save();
    line(84,383,84,339,"#745033",8);
    shape("M26 325l76-2 40 2-2 8 3 12-4 8-110 1-5-5 3-14z","#86522e","#38271d",2);
    shape("M29 329q61-5 108 0M34 350l99-2",null,"#e7b47d88");
    const rows=signLines(c);
    g.textAlign="center"; g.font="italic "+(rows.length===1?14:11)+"px 'Bradley Hand','Segoe Print',Georgia,serif"; g.fillStyle="#fff0ca";
    rows.forEach((row,i)=>g.fillText(row,84,rows.length===1?343:337+i*11,104));
    g.restore();
  }
}
