import { renderClearing, spiritCue } from "./clearing.mjs";
import { APPROVAL, familiar } from "./conversation.mjs";
import { $ } from "./dom.mjs";
import { spiritPosition } from "./effects.mjs";
import { logCount } from "./clearing-model.mjs";
import { data, mine } from "./session.mjs";

export function fireLine(c, {mode, demonstration, question}) {
  if (demonstration) return "Private preview · Nothing saved yet.";
  if (mode === "place") return "Earlier names will still lead here.";
  if (mode === "confirm" && !question?.color_pattern) return question?.memory
    ? `${APPROVAL.share} teaches the spell without repeating it.`
    : `${APPROVAL.share} teaches the spell. ${APPROVAL.cast} also tries it here.`;
  if (mode === "teach") return "";
  if (mode === "name") return "A new spell";
  if (mode === "preview") return "Spell preview · Nothing cast yet";
  const status = { blazing: "The fire is blazing.", burning: "The fire is burning.", embers: "The embers are glowing.", cold: "The fire has gone out." }[c?.fire]
    || (c?.lit ? "The fire is burning." : c ? "The " + c.name : "");
  const logs = c && logCount(c);
  return c?.fire || logs ? status.replace(/\.$/, "") + " · " + (logs === 1 ? "1 log" : logs + " logs") : status;
}

export function createControls(conversation, map, {act, tell, namePlace, approve, dismiss}) {
  const field = $("text");
  let approvals = [], cancel = null;
  function showTitle() {
    const button=$("placard"), c=mine();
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
    button.style.top=Math.max(size/2,top)+"px";
  }
  new ResizeObserver(placeListener).observe($("view"));
  new MutationObserver(placeListener).observe($("view"),{attributes:true,attributeFilter:["class"]});
  $("listen").onclick=()=>{ if (!$("listen").hidden && map.near) act("listen","","spirit"); };
  new MutationObserver(placeListener).observe($("scene"), {childList:true, attributes:true, attributeFilter:["class"]});

  // Opening the examples leaves both the question and the draft in place.
  const ideas = $("ideas"), steps = $("steps"), suggest = $("suggest");
  $("keeper").addEventListener("keydown", event => {
    if (ideas.hidden || conversation.busy || event.key !== "Escape" || event.isComposing || event.repeat) return;
    event.preventDefault();
    const toggle = $("keeper").querySelector('[aria-controls="ideas"][aria-expanded="true"]');
    if (ideas.contains(event.target)) toggle.focus();
    toggle.click();
  });

  // Long replies need keyboard scrolling. Short replies don't need a Tab stop.
  const line = $("line");
  function sizeReply() {
    line.tabIndex = line.scrollHeight > line.clientHeight + 1 ? 0 : -1;
  }
  new ResizeObserver(sizeReply).observe(line);
  new MutationObserver(sizeReply).observe(line, {childList:true});

  // Rewrapping a long lesson on rotation can strand the last step below
  // the field. Leave a selection or an edit earlier in the draft alone.
  new ResizeObserver(() => {
    if (conversation.prompt.mode === "teach" && field.value && field.selectionStart === field.value.length) {
      field.scrollTop = field.scrollHeight;
    }
  }).observe(field);

  function updateInput() {
    const {mode, value} = conversation.prompt;
    if (field.value !== value) field.value = value;
    const known = ["say","preview"].includes(mode) && familiar(value, data?.phrases);
    field.classList.toggle("familiar", known);
    if (mode === "say") $("send").textContent = known ? "Cast" : "Ask";
    for (const button of approvals) button.disabled = !conversation.canApprove || !$("connection").hidden;
    spiritCue({familiar:known, hesitating:conversation.prompt.forest_loss === true});
    showTitle();
    placeListener();
  }

  function pending() {
    const {busy, prompt} = conversation;
    $("form").setAttribute("aria-busy", String(busy));
    field.disabled = !data;
    field.readOnly = conversation.locked;
    $("send").disabled = busy || !$("connection").hidden;
    $("undo").hidden = !conversation.canUndo(data?.last);
    $("undo").disabled = busy;
    suggest.disabled = busy;
    $("where").disabled = busy || !(prompt.mode === "enter" || conversation.canSpeak);
    for (const button of $("choices").querySelectorAll("button")) button.disabled = busy;
    updateInput();
  }

  function panel() {
    const p = conversation.prompt, {mode} = p;
    const reading = mode === "preview" || mode === "confirm";
    if (reading) $("line").setAttribute("aria-describedby", "job");
    else $("line").removeAttribute("aria-describedby");
    if (p.forest_loss) $("send").setAttribute("aria-describedby", "line");
    else $("send").removeAttribute("aria-describedby");
    // A local review can change between polls. Restore from the latest shared snapshot.
    if (!data.over && (p.demonstration || $("form").dataset.mode === "confirm")) {
      renderClearing(data, map.near, conversation.castingPreview || p);
    }
    $("form").dataset.mode = mode;
    const c = mine();
    spiritCue({mood:mode === "teach" || mode === "confirm" ? "unsure" : c?.burned ? "sorry" : c?.lit ? "pleased" : ""});
    const picks = [], examples = [];
    function pick(label, action, group = picks) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.onclick = action;
      group.push(button);
      return button;
    }
    const ending = data.over;
    document.body.classList.toggle("ending", !!ending);
    $("job").textContent = ending ? ending.score : fireLine(c, p);
    $("where").hidden = !!ending;
    const labels = {
      enter: ["Name a clearing", "Enter", 56],
      create: ["New clearing name", "Create", 56],
      arriving: ["Finding the clearing", "Enter", 56],
      place: ["Clearing name", c?.title ? "Rename" : "Name it", 56],
      name: ["Name your spell", "Next", 120],
      say: ["Speak to the spirit", "Ask"],
      preview: ["Speak to the spirit", p.command ? "Use lesson" : "Cast"],
      teach: ["Teach me…", "Review"],
      confirm: ["Yes, no, or new steps", "Reply"]
    };
    const [placeholder, send, limit] = labels[mode];
    field.placeholder = placeholder;
    field.setAttribute("aria-label", mode === "teach" ? "Describe the steps in your own words" : placeholder);
    // Preserve the whole pasted move for review. Validate by code point on submit.
    if (limit) field.maxLength = limit;
    else field.removeAttribute("maxlength");
    $("send").textContent = send;
    cancel = null;
    if (mode === "create" || (mode === "enter" && c && !ending)) cancel = pick("Cancel", () => {
      conversation.reset(!c || !!ending);
      tell(c && !ending ? `We’re still at ${c.title}.` : "Which clearing shall we find?");
      panel();
    });
    if (mode === "name" || mode === "place") cancel = pick("Cancel", dismiss);
    if (mode === "say" && p.resume) pick("Back to draft", () => {
      dismiss();
      field.focus();
    });
    const teaching = mode === "teach";
    suggest.hidden = mode !== "say" || !c || !!ending;
    suggest.setAttribute("aria-expanded", "false");
    ideas.hidden = true;
    if (teaching || !suggest.hidden) {
      const toggle = teaching ? pick("Ideas") : suggest;
      toggle.onclick = () => {
        ideas.hidden = !ideas.hidden;
        toggle.setAttribute("aria-expanded", String(!ideas.hidden));
        $("choices").hidden = !picks.length && ideas.hidden;
      };
      toggle.setAttribute("aria-controls", "ideas");
      toggle.setAttribute("aria-expanded", "false");
      $("hint").textContent = teaching ? "One spell can hold several steps." : "Scroll for ideas. Choose a step to add.";
      if (teaching) pick("Cancel", dismiss);
      for (const words of new Set(teaching ? data.ideas : data.asks)) pick(words, () => add(words), examples);
    }
    approvals = [];
    if (mode === "confirm") {
      if (!p.question?.color_pattern) approvals.push(pick(APPROVAL.share, () => approve(p.proposal, false)));
      if (!p.question?.memory) {
        const cast = pick(APPROVAL.cast, () => approve(p.proposal, true));
        if (p.forest_loss) cast.setAttribute("aria-describedby", "line");
        approvals.push(cast);
      }
      pick("No thanks", dismiss);
    }
    if (mode === "preview" && p.command) {
      pick(p.command, () => act("command", p.words));
      cancel = pick("Cancel", dismiss);
    } else if (mode === "preview") {
      const {words, origin} = p;
      cancel = pick("Cancel", dismiss);
      if (p.forest_loss) pick("Edit", () => {
        editInput(p.draft ?? field.value);
        field.focus();
      });
      if (origin && origin!==c.title) pick("Find "+origin,()=>map.findPlace(origin));
      if (!p.whole_request) pick("Trace spell", () => act("command", "trace "+words, "book"));
    }
    const focused = document.activeElement;
    const choice = focused?.parentElement === $("picks") ? focused.textContent : null;
    const keyboard = focused?.matches(":focus-visible");
    $("picks").replaceChildren(...picks);
    steps.replaceChildren(...examples);
    $("choices").hidden = !picks.length;
    pending();
    if (choice) {
      const same = [...$("picks").children].find(button => button.textContent === choice);
      (same || $(keyboard ? "text" : "line")).focus({preventScroll:true});
    }
  }

  function editInput(value) {
    const {mode} = conversation.prompt, wasBusy = conversation.busy;
    conversation.type(value);
    if (mode === "create") tell("Which clearing shall we find?");
    if (mode === "preview" && conversation.prompt.mode === "say") tell("I’m listening.");
    if (mode !== conversation.prompt.mode) return panel();
    if (wasBusy) pending();
    else updateInput();
  }

  function add(t) {
    const old = conversation.prompt.value.trim();
    const next = old ? `${old}, then ${t}` : t;
    if ([...next].length > 200) return tell("That’s too much for one lesson. Can you shorten it?");
    editInput(next);
    field.scrollTop = field.scrollHeight;
  }

  field.addEventListener("input", () => editInput(field.value));
  // Escape takes the way out a naming or preview detour shows as Cancel.
  // Leaving a lesson discards its draft, so that stays a deliberate choice.
  function escape() {
    if (!cancel || cancel.disabled) return false;
    cancel.click();
    return true;
  }
  return {panel, pending, updateInput, escape};
}
