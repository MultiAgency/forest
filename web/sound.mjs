import { $ } from "./dom.mjs";
import { spellNotes } from "./clearing-model.mjs";

// Sound is opt-in. One noise buffer supplies the wind, fire and wood textures.
export let sound;
function forestSounds(ctx, surroundings) {
  const master = ctx.createGain(), noise = ctx.createBuffer(1, ctx.sampleRate * 4, ctx.sampleRate);
  master.gain.value = .45;
  master.connect(ctx.destination);
  const samples = noise.getChannelData(0);
  for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
  function voice(hz, volume, duration, delay = 0, texture = false) {
    const start = ctx.currentTime + delay, gain = ctx.createGain();
    gain.connect(master);
    const src = texture ? ctx.createBufferSource() : ctx.createOscillator();
    if (texture) {
      src.buffer = noise; src.loop = true;
      const filter = ctx.createBiquadFilter();
      filter.type = "bandpass"; filter.frequency.value = hz;
      src.connect(filter).connect(gain);
    } else {
      src.frequency.value = hz;
      src.connect(gain);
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
    const heat = quiet ? 0 : ({blazing: 1, burning: .65, embers: .16}[hearth?.fire] || 0);
    wind.setTargetAtTime(quiet ? 0 : .065 + .055 * Math.sin(ctx.currentTime * .52), ctx.currentTime, .6);
    fire.setTargetAtTime(.25 * heat, ctx.currentTime, .25);
    if (Math.random() < heat * .55) voice(900 + Math.random() * 2400, .15, .065, Math.random() * .2, true);
    if (!quiet && ctx.currentTime > chirp) {
      for (let i = 0; i < 3; i++) voice(3100 + 35 * i, .009, .105, .12 * i);
      chirp = ctx.currentTime + 4 + Math.random() * 7;
    }
  }
  const timer = setInterval(ambient, 260);
  function knock(delay) {
    voice(185, .24, .14, delay);
    voice(520, .35, .095, delay, true);
  }
  return { ctx, master,
    spell(seed, preview = false) {
      if (document.hidden) return;
      if (!seed) return this.chime();
      const notes = spellNotes(seed);
      // A half-remembered opening on preview, the full phrase when it takes root.
      notes.slice(0, preview ? 2 : 4).forEach((hz, i) => {
        const at = [0, .145, .41, .59][i];
        voice(hz, preview ? .04 : .068, i === 3 ? 1.15 : .72, at);
        voice(hz * 2.002, .011, .28, at);
      });
    },
    chime() { voice(659, .065, .48); voice(988, .04, .62, .11); },
    discover() { [392,587,784].forEach((hz,i)=>voice(hz,.045-i*.008,.75,.115*i)); },
    gather() { voice(1700, .13, .42, 0, true); knock(.16); knock(.33); },
    land() { knock(0); voice(830, .24, .65, .04, true); },
    stop() { clearInterval(timer); master.gain.setTargetAtTime(0, ctx.currentTime, .012); setTimeout(() => ctx.close(), 80); }
  };
}
$("sound").hidden = !window.AudioContext;

export function initSound(surroundings) {
  $("sound").onclick = () => {
    if (sound) { sound.stop(); sound = null; }
    else {
      sound = forestSounds(new AudioContext(), surroundings);
      sound.ctx.resume();
      sound.chime();
    }
    $("sound").setAttribute("aria-pressed", String(!!sound));
  };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) sound?.ctx.suspend();
    else sound?.ctx.resume();
  });
}
