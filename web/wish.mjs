import { $, motionPreference } from "./dom.mjs";

// Follow the visitor's clock. Keep the flight in the sky or beside the paper,
// even when the dialog fills almost the whole clearing on a phone.
function wishLight(dialog) {
  if (motionPreference.matches) return;
  const hour = new Date().getHours();
  const view = $("view").getBoundingClientRect();
  const paper = dialog.getBoundingClientRect();
  const sky = Math.max(38, Math.min(paper.top - 12, view.top + view.height * .26));
  const frame = (x, y, opacity, turn = 0, scale = 1) => ({
    transform:`translate(${x}px,${y}px) rotate(${turn}deg) scale(${scale})`, opacity
  });
  if (hour < 6 || hour >= 20) {
    const x = view.left + view.width * .09, distance = view.width * .78;
    const drop = Math.min(sky - 10, distance * .23);
    const angle = Math.atan2(drop, distance) * 180 / Math.PI;
    $("wishMeteor").animate([0,.2,.55,.9,1].map((t,i) => ({
      ...frame(x + distance*t, sky - drop*(1-t), [0,.9,1,.65,0][i], angle, [.1,.6,1,.45,.1][i]),
      offset:t
    })), 800);
  } else if (hour >= 17) {
    const grass = view.top + view.height * .74;
    const x = Math.min(view.left + view.width * .32, paper.left - 2);
    const sway = Math.min(24, x * .36);
    const rise = Math.max(60, grass - sky);
    $("wishFirefly").animate([
      frame(x, grass, 0, 0, .5), frame(x-sway, grass-rise*.19, 1, -14),
      frame(x, grass-rise*.48, .65, 12, .8), frame(x-sway, grass-rise*.78, 1, -8, 1.2),
      frame(x+12, sky, 0)
    ], {duration:980, easing:"ease-in-out"});
  } else {
    const x = view.left + view.width * .38;
    const lift = Math.min(90, sky - 14);
    $("wishSeed").animate([
      frame(x, sky, 0, -28), frame(x+18, sky-lift*.15, 1, -12),
      frame(x+38, sky-lift*.46, 1, 20), frame(x+32, sky-lift*.74, .9, 8),
      frame(x+60, sky-lift, 0, -22, .6)
    ], {duration:980, easing:"ease-out"});
  }
}

// Feedback is independent of the clearing, including during a failed first visit.
export function initWish() {
  const dialog = $("wish"), note = $("wishNote"), status = $("wishStatus");
  const send = $("sendWish"), clear = $("clearWish");
  let receipt;

  function update(message = "") {
    const tooLong = [...note.value].length > 500;
    send.disabled = note.readOnly || !note.value.trim() || tooLong;
    clear.disabled = note.readOnly || !note.value;
    status.textContent = tooLong ? "Keep your wish to 500 characters or fewer." : message;
  }
  note.oninput = () => {
    receipt = null;
    update();
  };
  clear.onclick = () => {
    note.value = "";
    note.oninput();
    note.focus();
  };
  send.onclick = async () => {
    if (send.disabled) return;
    note.readOnly = true;
    update("Sending…");
    let message;
    try {
      // A fresh receipt per wish. Keep it in memory only for an unchanged retry.
      receipt ??= Array.from(crypto.getRandomValues(new Uint8Array(16)),
        byte => byte.toString(16).padStart(2, "0")).join("");
      const response = await fetch("/api/feedback", {
        method:"POST", credentials:"omit", redirect:"error", signal:AbortSignal.timeout(10000),
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({text:note.value, receipt})
      });
      if (!response.ok || (await response.json()).received !== true) throw Error();
      note.value = "";
      receipt = null;
      message = "Thank you. Your wish reached the forest team.";
    } catch {
      message = "We couldn’t confirm delivery. Try sending again.";
    }
    note.readOnly = false;
    update(message);
  };
  $("closeWish").onclick = () => dialog.close();
  dialog.onclose = () => {
    $("wishLight").getAnimations({subtree:true}).forEach(a => a.cancel());
    if (!note.value) update();
  };
  $("makeWish").onclick = () => {
    dialog.showModal();
    wishLight(dialog);
  };
  $("makeWish").hidden = false;
}
