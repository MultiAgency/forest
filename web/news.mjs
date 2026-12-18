import { $ } from "./dom.mjs";
import { echoLight } from "./effects.mjs";
import { data, discover, seen } from "./session.mjs";

// The server returns all unseen echoes on every poll. Leave the rest there
// until displayed, so reloading or undoing a pending action is safe.
let until = 0, place;
export function showNews(map, conversation, dialogue) {
  const news = $("news");
  if (place !== data.mark || !data.you || data.over) {
    place = data.mark;
    until = 0;
    delete news.dataset.echo;
    news.classList.remove("personal");
    news.textContent = "";
    if (!data.you || data.over) return;
  }
  if (Date.now() < until) return;
  const canRead = map.near && !document.hidden && !document.querySelector("dialog[open]") &&
    news.getClientRects().length && conversation.idle;
  const next = canRead && data.echoes?.find(([id]) => id > seen);
  news.classList.toggle("personal", !!next);
  if (next) news.dataset.echo = next[0];
  else if (news.dataset.echo) delete news.dataset.echo;
  news.textContent = next ? next[1] : "";
  if (next) {
    if (next[2] && data.phrases.includes(next[2])) {
      const button=document.createElement("button");
      button.textContent=next[1];
      button.onclick=()=>{
        if (conversation.idle) dialogue.act("preview",next[2],"echo");
      };
      news.replaceChildren(button);
    }
    requestAnimationFrame(echoLight);
    news.scrollTop = 0;
    until = Date.now() + 6500;
    discover(next[0]);
  }
}
