import { Texture, Graphics, Container, ColorMatrixFilter, DisplacementFilter, type Sprite } from "./pixi.min.mjs";
import { campTextures, clearingSeed, clearingWash, daydream, lichenTexture, ripple, surroundings } from "./procedural.ts";
import { LOGS, filament, spiritHome } from "./clearing-model.ts";
import type { Paint } from "./procedural.ts";
import type { Model } from "./clearing-model.ts";
import type { Cues } from "./clearing.ts";

// What the stage lends its painters.
export type Kit = {
  readonly addImage: (layer: Container, texture: Texture, x: number, y: number, w: number, h: number, tint?: number) => Sprite;
  readonly shine: (layer: Container, x: number, y: number, w: number, h: number, color: number, alpha?: number) => Sprite;
  readonly point: Texture; readonly paint: Paint;
};
type Easel = Kit & Readonly<Record<"mountains" | "rear" | "front" | "cargo" | "spirit", Container>>;

export function watercolor({mountains, rear, front, cargo, spirit, addImage, shine, point, paint}: Easel) {
  const {sin,cos,PI}=Math;
  const {pot,log:wood}=campTextures(paint);
  let seed: number;
  const landscape=addImage(mountains,Texture.WHITE,195,240,390,480);
  landscape.tint=0xe2e7ff;
  // Repaint only the affected texture. Never destroy Pixi's shared white texture.
  function layer(parent: Container,x: number,y: number,w: number,h: number) {
    const image = addImage(parent,Texture.WHITE,x,y,w,h);
    let key: string;
    return Object.assign((next: string, generate: () => Texture) => {
      if (key === next) return;
      const old = image.texture;
      image.texture = generate();
      image.width=w; image.height=h;
      if (old !== Texture.WHITE) old.destroy(true);
      key = next;
    }, {image});
  }
  const furnishings = layer(rear,195,240,390,480);
  // The spirit's daydream: imagined things washed pale and wavering, never lit.
  const dream = layer(rear,195,240,390,480), waver = addImage(rear,ripple(paint),0,0,180,180);
  waver.texture.source.addressMode = "repeat";
  waver.renderable = false;
  const pale = new ColorMatrixFilter();
  pale.desaturate();
  pale.brightness(1.45, true);
  dream.image.filters = [new DisplacementFilter({sprite:waver, scale:8}), pale];
  dream.image.visible = false;
  const base=rear.addChild(new Container()), props=front.addChild(new Container());
  const kettle=addImage(props,pot,195,345,110,166);
  const copper=shine(props,194,348,53,25,0xff7821);
  const logs=LOGS.map(([x,y],i)=>{
    const s=addImage(props,wood,x,y,41,27);
    s.rotation=(i-1)*.08;
    return s;
  });
  const pileShadow=addImage(base,wood,310,434,68,11,0x061023);
  pileShadow.alpha=.62;
  addImage(cargo,wood,0,23,43,24);
  const kindling=[-1,1].map(side=>{
    const s=addImage(base,wood,195,416,76,20);
    s.scale.x*=side;
    s.rotation=side*.19;
    return s;
  });

  const fungus=spirit.addChild(new Container());
  const halo=shine(fungus,0,1,99,62,0xb0baff);
  const lines=fungus.addChild(new Graphics());
  const tips=Array.from({length:9},()=>({
    light:shine(fungus,0,0,8,8,0xffbf60),
    bead:addImage(fungus,point,0,0,1.8,1.8,0xffefb5)
  }));
  const body=fungus.addChild(new Container());
  const lichen = layer(body,0,0,72,60);
  const face=fungus.addChild(new Graphics());
  const knot=shine(fungus,0,22,22,22,0xffb43a);
  const ash=base.addChild(new Graphics());
  for(let i=0;i<38;i++){
    const x=195+Math.sin(i*34)*43, y=419+Math.cos(i*29)*9;
    ash.ellipse(x,y,2+i%5,.8+i%3).fill({color:i%3?0x151522:0xb7a298,alpha:.55});
  }
  // Three bright fissures among the charred logs survive a grayscale view.
  const coals=Array.from({length:11},(_,i)=>{
    const core=i===3 || i===5 || i===7;
    return shine(base,160+i*7,416+sin(i*4)*6,core?19:13,core?11:7,core?0xffb856:0xff530b);
  });
  let lessonStart: number | undefined, top=0, height=480, terrain: Model["terrain"];
  return {
    resize(visibleHeight: number) {
      height=visibleHeight;
      top=480-height;
      // Preserve some sky at phone heights while keeping the hearth anchored.
      landscape.height=Math.max(385,Math.min(480,height));
      landscape.y=480-landscape.height/2;
    },
    select(c: Model) {
      const place = clearingSeed(c.name);
      if (place !== seed || terrain !== c.terrain) {
        const old=landscape.texture;
        landscape.texture=clearingWash(paint,place,c.terrain);
        landscape.width=390;
        this.resize(height);
        if (old !== Texture.WHITE) old.destroy(true);
        seed=place;
        terrain=c.terrain;
      }
      lichen(c.name+"/"+c.lichen, () => lichenTexture(paint,c));
      const key = JSON.stringify([seed,c.terrain,c.things,c.title,c.sign,c.mark,c.tended,c.distant]);
      furnishings(key, () => surroundings(paint,c,seed));
      dream.image.visible = c.dream.length > 0;
      dream.image.tint = filament(c.threads);
      if (c.dream.length) dream(JSON.stringify([seed,c.dream]), () => daydream(paint,c,seed));
      kettle.visible=copper.visible=c.things.includes("kettle");
    },
    animate(t: number,c: Model,cues: Cues,pulse: number) {
      const {reduced,learning,familiar,carry,tuck}=cues, level=c.fire;
      const heat=Math.min(1,pulse);
      dream.image.alpha = reduced ? .5 : .5+.08*sin(t*1.9);
      waver.position.set(reduced ? 0 : t*9%180, reduced ? 0 : t*5%180);
      cargo.visible=!!carry;
      kettle.tint=0x969bb7+Math.round(heat*102)*0x10000+Math.round(heat*83)*0x100;
      copper.alpha=heat*.31;
      const count=c.logs;
      pileShadow.visible=count>0;
      logs.forEach((s,i)=>{
        s.visible=i<count;
        s.tint=0x8493b0+Math.round(heat*114)*0x10000+Math.round(heat*94)*0x100;
      });
      const low=level==="embers" || level==="cold";
      ash.visible=!!level;
      for(const log of kindling) {
        log.visible=!!level;
        log.tint=low?0x474354:0xbe8066;
      }
      coals.forEach((s,i)=>{
        s.visible=level==="embers";
        s.alpha=.85+sin(t*2+i)*.13;
      });

      if(!learning) lessonStart=undefined;
      else if(lessonStart===undefined) lessonStart=t;
      const u=learning?(reduced ? .5 : Math.min(1,(t-lessonStart!)/1.4)):0;
      const remembered=familiar || learning;
      const intertwined=cues.composed;
      const attentive=remembered || cues.mood==="unsure" || (cues.hesitating && level==="cold");
      const cold=level==="cold" && !attentive;
      const rise=sin(PI*u);
      const [x,y]=spiritHome(c,attentive);
      if (carry) {
        spirit.position.set(...carry.spirit);
        cargo.position.set(...carry.log);
        cargo.rotation=carry.tilt;
        spirit.rotation=0;
        spirit.scale.set(1);
      } else {
        const wake=cues.wake && !reduced ? Math.max(0,1-(performance.now()-cues.wake)/1150) : 0;
        const bob=sin(t*1.24)*(cold?1:3.5)*(1-tuck)-rise*14;
        spirit.position.set(x+(258-x)*wake+sin(t*.65)*2*(1-tuck),Math.max(top+30,y+(411-y)*wake*wake+bob-16*sin(PI*wake)));
        spirit.rotation=((cold ? .2 : attentive ? -.34 : -.12)+sin(t*.84)*.065)*(1-tuck)+rise*.41+wake;
        spirit.scale.set(cold ? .74 : attentive ? 1.17 : 1);
      }
      body.scale.set(1-.22*tuck,1-.1*tuck);
      body.alpha=cold ? .68 : 1;
      halo.alpha=(cold ? .05 : .25+rise*.27)*(1-.85*tuck);
      face.clear();
      for(const x of [-4.4,4.4]) {
        if(learning && u>.26 && u<.78) {
          face.moveTo(x-2.6,2).quadraticCurveTo(x,-2,x+2.6,2).stroke({color:0xfff5be,width:1.45});
        } else if(cold || (!reduced && t%5.6>5.45)) {
          face.moveTo(x-2.5,1).quadraticCurveTo(x,4,x+2.5,1).stroke({color:0xcfefbb,width:1.3});
        } else face.ellipse(x,1,1.55,attentive?3.1:2.7).fill(0xebffd0);
      }
      for(let i=0;i<Math.min(5,cues.rings!);i++)
        face.circle(-6+i*3,-8-Math.sin(i*.8)*2,.85).fill(0xfff5be);
      lines.clear();
      const strands=5+Math.min(4,cues.lessons!);
      const color=remembered ? 0xffcb68 : filament(c.threads);
      const spread=1-.7*tuck;
      tips.forEach(({light,bead},i)=>{
        light.visible=bead.visible=i<strands;
        if(i>=strands)return;
        const side=i*4/(strands-1)-2, sway=sin(t*1.46+i*.65+seed%13)*(1-tuck);
        const x=(side*(cold?3:8)+sway*3)*spread;
        const y=((cold?22:37)-Math.abs(side)*4+cos(t*1.25+i)*2*(1-tuck))*cues.filamentScale;
        const mid=intertwined && !cold ? -x+side*2 : x*.6+sway*3;
        const forkX=.125*side*2-.75+.375*mid+.125*x;
        const forkY=.375+.375*13+.375*y*.53+.125*y;
        lines.moveTo(side*2,3).bezierCurveTo(-2,13,mid,y*.53,x,y)
          .moveTo(forkX,forkY).quadraticCurveTo(mid+2*spread,y*.65,x+4*spread,y-4)
          .stroke({width:(remembered?1:.64)+.3*tuck,color,alpha:cold ? .26 : .86,cap:"round"});
        light.position.set(x,y);
        bead.position.set(x,y);
        light.alpha=(remembered && !cues.hesitating ? .88 : .12)*(1-tuck);
        bead.tint=remembered?0xffefb5:color;
        bead.alpha=cold ? .18 : .86;
      });
      knot.alpha=rise;
      if(learning) {
        // The strands close around an amber seed as the new meaning settles.
        for(const side of [-1,1]) lines.moveTo(0,4)
          .bezierCurveTo(side*34,12,side*11,39,0,27)
          .quadraticCurveTo(-side*4,22,0,21)
          .stroke({width:1.25,color:0xffdf83,alpha:rise});
      }
    }
  };
}
