import { $ } from "./dom.ts";
import { echoLight } from "./effects.ts";
import { data, discover, seen } from "./session.ts";
import type { Mark } from "./contract.ts";
import type { Conversation } from "./conversation.ts";
import type { Dialogue } from "./dialogue.ts";
import type { ForestMap } from "./map.ts";

// The server returns all unseen echoes on every poll. Leave the rest there
// until displayed, so reloading or undoing a pending action is safe.
let until = 0, place: Mark | null | undefined;
export function showNews(map: Pick<ForestMap, "near">, conversation: Conversation, dialogue: Pick<Dialogue, "act">) {
  const news = $("news");
  if (!data) return;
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
  const next = canRead ? data.echoes?.find(([id]) => id > seen) : undefined;
  news.classList.toggle("personal", !!next);
  if (next) news.dataset.echo = String(next[0]);
  else if (news.dataset.echo) delete news.dataset.echo;
  news.textContent = next ? next[1] : "";
  if (next) {
    const words = next[2];
    if (words && data.phrases.includes(words)) {
      const button=document.createElement("button");
      button.textContent=next[1];
      button.onclick=()=>{
        if (conversation.idle) dialogue.act("preview",words,"echo");
      };
      news.replaceChildren(button);
    }
    requestAnimationFrame(echoLight);
    news.scrollTop = 0;
    until = Date.now() + 6500;
    discover(next[0]);
  }
}
