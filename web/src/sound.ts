import { $ } from "./dom.ts";
import { spellNotes } from "./clearing-model.ts";
import type { Clearing, Forest, Sprig } from "./contract.ts";

// What the forest sounds like depends on where the visitor is looking.
type Surroundings = () => { readonly over: Forest["over"] | undefined; readonly hearth: Pick<Clearing, "fire"> | undefined };

// Sound is opt-in. One noise buffer supplies the wind, fire and wood textures.
export let sound: ReturnType<typeof forestSounds> | null | undefined;
function forestSounds(ctx: AudioContext, surroundings: Surroundings) {
  const master = ctx.createGain(), noise = ctx.createBuffer(1, ctx.sampleRate * 4, ctx.sampleRate);
  master.gain.value = .45;
  master.connect(ctx.destination);
  const samples = noise.getChannelData(0);
  for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
  function voice(hz: number, volume: number, duration: number, delay = 0, texture = false) {
    const start = ctx.currentTime + delay, gain = ctx.createGain();
    gain.connect(master);
    let src: AudioBufferSourceNode | OscillatorNode;
    if (texture) {
      const grain = src = ctx.createBufferSource();
      grain.buffer = noise; grain.loop = true;
      const filter = ctx.createBiquadFilter();
      filter.type = "bandpass"; filter.frequency.value = hz;
      grain.connect(filter).connect(gain);
    } else {
      const tone = src = ctx.createOscillator();
      tone.frequency.value = hz;
      tone.connect(gain);
    }
    gain.gain.value = 0;
    if (duration) {
      gain.gain.setValueAtTime(0, start);
      gain.gain.linearRampToValueAtTime(volume, start + .005);
      gain.gain.exponentialRampToValueAtTime(.0001, start + duration);
    }
    if (texture) src.start(start, Math.random() * 3);
    else src.start(start);
    if (duration) src.stop(start + duration);
    return gain.gain;
  }
  const wind = voice(410, 0, 0, 0, true), fire = voice(210, 0, 0, 0, true);
  let chirp = 0;
  function ambient() {
    if (ctx.state !== "running") return;
    const {over, hearth} = surroundings();
    const quiet = document.hidden || over;
    const heat = quiet ? 0 : (({blazing: 1, burning: .65, embers: .16} as Partial<Record<string, number>>)[hearth?.fire ?? ""] || 0);
    wind.setTargetAtTime(quiet ? 0 : .065 + .055 * Math.sin(ctx.currentTime * .52), ctx.currentTime, .6);
    fire.setTargetAtTime(.25 * heat, ctx.currentTime, .25);
    if (Math.random() < heat * .55) {
      const embers = hearth?.fire === "embers";
      const hz = embers ? 550 + Math.random() * 650 : 900 + Math.random() * 2400;
      voice(hz, embers ? .075 : .15, .065, Math.random() * .2, true);
    }
    if (!quiet && ctx.currentTime > chirp) {
      for (let i = 0; i < 3; i++) voice(3100 + 35 * i, .009, .105, .12 * i);
      chirp = ctx.currentTime + 4 + Math.random() * 7;
    }
  }
  const timer = setInterval(ambient, 260);
  function knock(delay: number) {
    voice(185, .24, .14, delay);
    voice(520, .35, .095, delay, true);
  }
  return { ctx, master,
    spell(seed: Sprig | null | undefined, kind: "cast" | "preview" | "learn" = "cast") {
      if (document.hidden) return;
      if (!seed) return this.chime();
      const preview = kind === "preview";
      const notes = spellNotes(seed);
      // A half-remembered opening on preview, the full phrase when it takes root.
      notes.slice(0, preview ? 2 : 4).forEach((hz, i) => {
        const at = [0, .145, .41, .59][i];
        const settling = kind === "learn" && i === 3;
        const duration = i !== 3 ? .72 : settling ? .6 : 1.15;
        voice(hz, preview || settling ? .04 : .068, duration, at);
        voice(hz * 2.002, settling ? .006 : .011, .28, at);
      });
    },
    chime() { voice(659, .065, .48); voice(988, .04, .62, .11); },
    discover() { [392,587,784].forEach((hz,i)=>voice(hz,.045-i*.008,.75,.115*i)); },
    gather() { voice(1700, .13, .42, 0, true); knock(.16); knock(.33); },
    land() { knock(0); voice(830, .24, .65, .04, true); },
    fadeOut() {
      clearInterval(timer);
      master.gain.setValueAtTime(master.gain.value, ctx.currentTime);
      master.gain.linearRampToValueAtTime(0, ctx.currentTime + .025);
    }
  };
}

export function initSound(surroundings: Surroundings) {
  const button = $("sound");
  if (!window.AudioContext) return;
  button.hidden = false;
  const key = "spark-sound";
  let enabled = false, fading: AudioContext | null | undefined, closeTimer: ReturnType<typeof setTimeout> | undefined;
  try { enabled = localStorage.getItem(key) === "on"; } catch { /* Start silent. */ }
  button.setAttribute("aria-pressed", String(enabled));

  function remember(on: boolean) {
    enabled = on;
    button.setAttribute("aria-pressed", String(on));
    try { localStorage.setItem(key, on ? "on" : "off"); }
    catch {
      // A full store may still let us remove a previous opt-in.
      if (!on) {
        try { localStorage.removeItem(key); } catch { /* This visit only. */ }
      }
    }
  }

  function finishFade() {
    clearTimeout(closeTimer);
    fading?.close();
    fading = null;
  }

  function mute() {
    remember(false);
    if (!sound) return;
    sound.fadeOut();
    fading = sound.ctx;
    sound = null;
    closeTimer = setTimeout(finishFade, 80);
  }

  async function syncVisibility() {
    const current = sound;
    if (!current) return;
    try {
      if (document.hidden) await current.ctx.suspend();
      else await current.ctx.resume();
    } catch {
      if (current === sound) mute();
    }
  }

  function start() {
    finishFade(); // A fast re-enable must not leave two forests playing.
    try {
      sound = forestSounds(new AudioContext(), surroundings);
      syncVisibility();
    } catch { mute(); }
  }

  // A saved preference arms playback. The first gesture can instead turn it off.
  const first = new AbortController();
  function restore(event: Event & { readonly pointerType?: string; readonly key?: string }) {
    if (!event.isTrusted || document.hidden || button.contains(event.target as Node | null)) return;
    if (event.type === "pointerdown" && event.pointerType !== "mouse") return;
    if (event.type === "keydown" && event.key === "Escape") return;
    first.abort();
    start();
  }
  if (enabled) {
    for (const type of ["pointerdown", "pointerup", "keydown", "click"]) {
      document.addEventListener(type, restore, {capture:true, signal:first.signal});
    }
  }
  button.onclick = () => {
    first.abort();
    if (enabled) return mute();
    remember(true);
    start();
    sound?.chime();
  };
  document.addEventListener("visibilitychange", syncVisibility);
}
