import { renderClearing, spiritCue } from "./clearing.mjs";
import { familiar } from "./conversation.mjs";
import { $ } from "./dom.mjs";
import { spiritPosition } from "./effects.mjs";
import { logCount } from "./clearing-model.mjs";
import { data, mine } from "./session.mjs";

export function fireLine(c, {mode, demonstration, question}) {
  if (demonstration) return "Private preview · Nothing saved yet.";
  if (mode === "place") return "Earlier names will still lead here.";
  if (mode === "confirm" && !question?.color_pattern) return question?.memory
    ? "“Yes” shares the spell without repeating it."
    : "“Yes” shares it. “Yes, try it” also casts it.";
  if (mode === "teach") return "I’m listening.";
  if (mode === "name") return "A new spell";
  if (mode === "preview") return "Spell preview";
  const status = { blazing: "The fire is blazing.", burning: "The fire is burning.", embers: "The embers are glowing.", cold: "The fire has gone out." }[c?.fire]
    || (c?.lit ? "The fire is burning." : c ? "The " + c.name : "");
  const logs = c && logCount(c);
  return c?.fire || logs ? status.replace(/\.$/, "") + " · " + (logs === 1 ? "1 log" : logs + " logs") : status;
}

export function createControls(conversation, map, {act, tell, namePlace, dismiss}) {
  function showTitle() {
    const button=$("placard"), field=$("text"), c=mine();
    const title=conversation.prompt.mode==="place" ? field.value.trim() : c?.title;
    button.hidden=!title || !c || !!data.over;
    if (button.hidden) return;
    button.disabled=!conversation.idle;
    button.querySelector("span").textContent=title;
    button.setAttribute("aria-label",button.disabled ? title : "Rename "+title);
  }
  $("placard").onclick=()=>namePlace();
  $("undo").onclick=()=>act("undo");

  function placeListener() {
    const button=$("listen"), c=mine();
    button.hidden=!!(!c || data.over || !conversation.idle || $("scene").matches(".learning,.carrying"));
    if (button.hidden) return;
    const {scale,left,top}=spiritPosition(c), size=Math.max(60,88*scale);
    button.hidden=top<0 || $("view").clientHeight<52;
    button.style.width=button.style.height=size+"px";
    button.style.left=left+"px";
    button.style.top=Math.max(26,top)+"px";
  }
  new ResizeObserver(placeListener).observe($("view"));
  new MutationObserver(placeListener).observe($("view"),{attributes:true,attributeFilter:["class"]});
  $("listen").onclick=()=>{ if (!$("listen").hidden && map.near) act("listen","","spirit"); };
  new MutationObserver(placeListener).observe($("scene"), {childList:true, attributes:true, attributeFilter:["class"]});

  function lessonHint() {
    tell("One spell can hold several steps.");
  }
  const desktop = matchMedia("(min-width: 840px) and (min-height: 501px)");
  function sizeChoices() {
    if (desktop.matches) {
      $("more").hidden = true;
      return;
    }
    if ($("choices").classList.contains("expanded")) return;
    const row = $("picks");
    $("more").hidden = row.scrollWidth <= $("choices").clientWidth + 1;
  }
  function expandChoices(open) {
    $("choices").classList.toggle("expanded", open);
    $("more").setAttribute("aria-expanded", String(open));
    $("more").setAttribute("aria-label", open ? "Fewer suggestions" : "More suggestions");
    $("picks").scrollTo(0, 0);
    sizeChoices();
  }
  $("more").onclick = () => expandChoices(!$("choices").classList.contains("expanded"));
  desktop.addEventListener("change", () => expandChoices(false));
  new ResizeObserver(sizeChoices).observe($("choices"));

  function updateInput() {
    const {mode, value} = conversation.prompt;
    const field = $("text");
    if (field.value !== value) field.value = value;
    const known = ["say","preview"].includes(mode) && familiar(value, data?.phrases);
    field.classList.toggle("familiar", known);
    if (mode === "say") $("send").textContent = known ? "Cast" : "Ask";
    spiritCue({familiar:known});
    showTitle();
    placeListener();
  }

  function pending() {
    const {busy, prompt} = conversation;
    $("form").setAttribute("aria-busy", String(busy));
    $("text").disabled = !data;
    $("text").readOnly = conversation.locked;
    $("send").disabled = busy || !$("connection").hidden;
    $("undo").hidden = !conversation.canUndo(data?.last);
    $("undo").disabled = busy;
    $("where").disabled = busy || !(prompt.mode === "enter" || conversation.canSpeak);
    for (const button of $("picks").children) button.disabled = busy;
    updateInput();
  }

  function panel() {
    const p = conversation.prompt, {mode} = p;
    // A local review can change between polls. Restore from the latest shared snapshot.
    if (p.demonstration) $("line").setAttribute("aria-describedby", "job");
    else $("line").removeAttribute("aria-describedby");
    if (!data.over && (p.demonstration || $("form").dataset.mode === "confirm")) {
      renderClearing(data, map.near, p);
    }
    $("form").dataset.mode = mode;
    const c = mine();
    spiritCue({mood:mode === "teach" || mode === "confirm" ? "unsure" : c?.burned ? "sorry" : c?.lit ? "pleased" : ""});
    const picks = [], pick = (label, act) => picks.push([label, act]);
    const ending = data.over;
    document.body.classList.toggle("ending", !!ending);
    $("job").textContent = ending ? ending.score : fireLine(c, p);
    $("where").hidden = !!ending;
    const labels = {
      enter: ["Clearing name", "Enter", 56],
      create: ["New clearing name", "Create", 56],
      arriving: ["Finding the clearing", "Enter", 56],
      place: ["Clearing name", c?.title ? "Rename" : "Name it", 56],
      name: ["Name your spell", "Next", 120],
      say: ["Speak to the spirit", "Ask"],
      preview: ["Speak to the spirit", p.command ? "Use lesson" : "Cast"],
      teach: ["Choose steps or type your own", "Review"],
      confirm: ["Yes, no, or a different meaning", "Reply"]
    };
    const [placeholder, send, limit] = labels[mode];
    $("text").placeholder = placeholder;
    $("text").setAttribute("aria-label", placeholder);
    // Preserve the whole pasted move for review. Validate by code point on submit.
    if (limit) $("text").maxLength = limit;
    else $("text").removeAttribute("maxlength");
    $("send").textContent = send;
    if (mode === "create" || (mode === "enter" && c && !ending)) pick("Cancel", () => {
      conversation.reset(!c || !!ending);
      tell(c && !ending ? `We’re still at ${c.title}.` : "Which clearing shall we find?");
      panel();
    });
    if (mode === "name" || mode === "place") pick("Cancel", dismiss);
    if (mode === "teach") {
      pick("Hint", lessonHint);
      pick("Cancel", dismiss);
      for (const words of new Set(data.ideas)) pick(words, () => add(words));
    }
    if (mode === "preview" && p.command) {
      pick(p.command, () => act("command", p.words));
      pick("Cancel", dismiss);
    } else if (mode === "preview") {
      const {words, origin} = p;
      pick("Cancel", dismiss);
      if (origin && origin!==c.title) pick("Find "+origin,()=>map.findPlace(origin));
      pick("Trace spell", () => act("command", "trace "+words, "book"));
    }
    const focused = document.activeElement;
    const choice = focused?.parentElement === $("picks") ? focused.textContent : null;
    $("picks").replaceChildren(...picks.map(([label, action]) => {
      const button = document.createElement("button");
      button.textContent = label;
      button.onclick = action;
      return button;
    }));
    $("choices").hidden = !picks.length;
    expandChoices(false);
    pending();
    if (choice) {
      const same = [...$("picks").children].find(button => button.textContent === choice);
      (same || $("line")).focus({preventScroll:true});
    }
  }

  function editInput(value) {
    const {mode} = conversation.prompt, wasBusy = conversation.busy;
    conversation.type(value);
    if (mode === "create") tell("Which clearing shall we find?");
    if (mode !== conversation.prompt.mode) return panel();
    if (wasBusy) pending();
    else updateInput();
  }

  function add(t) {
    const input = $("text"), old = conversation.prompt.value.trim();
    const next = old ? `${old}, then ${t}` : t;
    if ([...next].length > 200) return tell("That’s too much for one lesson. Can you shorten it?");
    editInput(next);
    input.scrollTop = input.scrollHeight;
  }

  $("text").addEventListener("input", () => editInput($("text").value));
  return {panel, pending, updateInput};
}
