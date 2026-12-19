import { $ } from "./dom.ts";
import { data, here, mine, snapshot, accept, saveLesson } from "./session.ts";
import { Conversation } from "./conversation.ts";
import { createDialogue } from "./dialogue.ts";
import { createMap } from "./map.ts";
import { initSound } from "./sound.ts";
import { initBook } from "./book.ts";
import { initWish } from "./wish.ts";
import { renderClearing } from "./clearing.ts";
import { showNews } from "./news.ts";
import type { Forest } from "./contract.ts";
import type { Dialogue } from "./dialogue.ts";

const conversation = new Conversation(draft => saveLesson(data?.mark, draft));
const map = createMap({
  conversation, refresh, invalidate,
  enter: title => dialogue.act("enter", title, "map"),
  supply: words => dialogue.act("command", words, "map"),
  preview: words => dialogue.act("preview", words, "map"),
  tell: line => dialogue.tell(line)
});
const dialogue: Dialogue = createDialogue(conversation, map, {refresh, entered});
initBook(conversation, dialogue);
const board = $("board");
// Where the sign here points, if it points anywhere.
function signpost() {
  const sign = mine()?.sign;
  return sign && "to" in sign ? sign.to : "";
}
board.onclick = () => {
  if (map.near) map.findPlace(signpost());
};
initSound(() => ({over:data?.over, hearth:map.near ? mine() : map.selectedPlace()}));

// A successful entry may outlive a failed or superseded first poll. Wait for
// the new clearing before enabling the form or offering another entry.
let arrival: { readonly returning: boolean } | null = null;
async function entered(returning: boolean) {
  map.resetLookup();
  arrival = {returning};
  await refresh();
  if (arrival) dialogue.tell("I’m looking for the clearing…");
}

// An action or search can supersede a slow background poll. Only the newest
// request may repaint the forest or schedule the next check for completion.
let active: object | null = null, timer: ReturnType<typeof setTimeout> | undefined, failures = 0;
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

async function refresh(find = ""): Promise<Forest | undefined> {
  const query = map.query(find);
  if (!query) return;
  clearTimeout(timer);
  const request = active = {};
  try {
    const now = await snapshot({...query, issue:conversation.issueId});
    if (request !== active) return;
    if (!now) {
      if (conversation.castingPreview) {
        conversation.clearCastingPreview();
        if (data) renderClearing(data, map.near);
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

async function render(now: Forest, was: Forest | null) {
  const book = $("book");
  const destination = !now.over && signpost();
  board.hidden = !destination;
  if (destination) board.setAttribute("aria-label", "Sign → "+destination);
  else board.removeAttribute("aria-label");
  $("folio").hidden = !now.you;
  if (book.open && (was?.over?.score !== now.over?.score || !now.you)) book.close();
  const ending = now.over;
  const changed = !!now.over !== !!was?.over;
  const staying = !ending && !!now.you && !arrival && now.mark === was?.mark;
  // Settle the turn before painting, so a refused or superseded cast cannot
  // cover the shared snapshot that tells us its outcome.
  const receipt = now.receipt || now.last;
  const finished = staying && conversation.complete(receipt, now.last);
  // Color the arrival only when the cast is still the latest change here.
  const spell = finished && finished.sprig && now.last?.id === receipt?.id ? finished.sprig : undefined;
  const drawing = conversation.castingPreview || conversation.prompt;
  if (!ending || (drawing.mode === "confirm" && drawing.demonstration)) renderClearing(now, map.near, staying ? drawing : undefined, spell);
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
