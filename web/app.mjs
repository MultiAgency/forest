import { $ } from "./dom.mjs";
import { data, here, mine, snapshot, accept, saveLesson } from "./session.mjs";
import { Conversation } from "./conversation.mjs";
import { createDialogue } from "./dialogue.mjs";
import { createMap } from "./map.mjs";
import { initSound } from "./sound.mjs";
import { initBook } from "./book.mjs";
import { initWish } from "./wish.mjs";
import { renderClearing } from "./clearing.mjs";
import { showNews } from "./news.mjs";

const conversation = new Conversation(draft => saveLesson(data?.mark, draft));
const map = createMap({
  conversation, refresh, invalidate,
  enter: title => dialogue.act("enter", title, "map"),
  supply: words => dialogue.act("command", words, "map"),
  preview: words => dialogue.act("preview", words, "map"),
  tell: line => dialogue.tell(line)
});
const dialogue = createDialogue(conversation, map, {refresh, entered});
initBook(conversation, dialogue);
const board = $("board");
board.onclick = () => {
  if (map.near) map.findPlace(mine()?.sign?.to);
};
initSound(() => ({over:data?.over, hearth:map.near ? mine() : map.selectedPlace()}));

// A successful entry may outlive a failed or superseded first poll. Wait for
// the new clearing before enabling the form or offering another entry.
let arrival = null;
async function entered(returning) {
  map.resetLookup();
  arrival = {returning};
  await refresh();
  if (arrival) dialogue.tell("I’m looking for the clearing…");
}

// An action or search can supersede a slow background poll. Only the newest
// request may repaint the forest or schedule the next check for completion.
let active, timer, failures = 0;
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    if (!conversation.building) clearTimeout(timer);
  } else refresh();
});
function invalidate() {
  active = null;
  clearTimeout(timer);
  if (!document.hidden || conversation.building) {
    timer = setTimeout(refresh, conversation.building && !failures ? 400 : 1500);
  }
}

async function refresh(find = "") {
  const query = map.query(find);
  if (!query) return;
  clearTimeout(timer);
  const request = snapshot({...query, issue:conversation.issueId});
  active = request;
  try {
    const now = await request;
    if (request !== active) return;
    if (!now) {
      if (conversation.castingPreview) {
        conversation.clearCastingPreview();
        renderClearing(data, map.near);
      }
      failures++;
      if (!data || failures >= 2) {
        $("connection").hidden = false;
        $("send").disabled = true;
      }
      return;
    }
    failures = 0;
    $("connection").hidden = true;
    const was = data;
    accept(now);
    await render(now, was);
    $("send").disabled = conversation.busy;
    return now;
  } finally {
    if (request === active) invalidate();
  }
}

async function render(now, was) {
  const book = $("book");
  const destination = !now.over && mine()?.sign?.to;
  board.hidden = !destination;
  if (destination) board.setAttribute("aria-label", "Sign → "+destination);
  else board.removeAttribute("aria-label");
  $("folio").hidden = !now.you;
  if (book.open && (was?.over?.score !== now.over?.score || !now.you)) book.close();
  const ending = now.over;
  const changed = !!now.over !== !!was?.over;
  const staying = !ending && now.you && !arrival && now.mark === was?.mark;
  // Settle the turn before painting, so a refused or superseded cast cannot
  // cover the shared snapshot that tells us its outcome.
  const receipt = now.receipt || now.last;
  const finished = staying && conversation.complete(receipt, now.last);
  // Color the arrival only when the cast is still the latest change here.
  const spell = finished?.sprig && now.last?.id === receipt.id ? finished.sprig : undefined;
  const drawing = conversation.castingPreview || conversation.prompt;
  if (!ending || drawing.demonstration) renderClearing(now, map.near, staying ? drawing : undefined, spell);
  if (ending && (arrival || changed)) {
    map.resetLookup();
    conversation.reset(true);
    if (was) await map.burn(ending.from);
    else map.look(false);
    dialogue.panel();
    dialogue.tell(ending.line);
  }
  map.render();
  if (!ending && now.you) {
    if (!staying) {
      conversation.reset();
      dialogue.greet(arrival?.returning ?? true);
    } else dialogue.update(was, finished);
  } else if (!ending && (arrival || !was || was.you || changed)) {
    conversation.reset(true);
    dialogue.panel();
    map.look(true);
    dialogue.tell(here
      ? "The trees are young again. I still know the old words. Where shall we meet?"
      : "I’m a lichen spirit.\nWhisper a name, old or new.\nI’ll meet you there.");
  }
  arrival = null;
  showNews(map, conversation, dialogue);
}

refresh();
initWish();
