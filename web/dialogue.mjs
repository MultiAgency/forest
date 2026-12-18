import { $ } from "./dom.mjs";
import { createControls, fireLine } from "./controls.mjs";
import { celebrate, clearSparks, recall } from "./effects.mjs";
import { rememberSpell } from "./clearing.mjs";
import { sprig } from "./art.mjs";
import { logCount } from "./clearing-model.mjs";
import { data, mine, post, arrive, loadLesson } from "./session.mjs";
import { sound } from "./sound.mjs";

// A return belongs to the place. Anyone could have left these things here.
function homecoming(c) {
  const has = thing => c.things.includes(thing);
  if (c.fire === "cold") return "The ashes are cold. I kept a place beside them for you.";
  if (c.fire === "embers") return "Come closer. There’s still a little warmth in the coals.";
  if (c.fire && has("kettle")) return "Just in time. The kettle’s singing.";
  if (has("bench") && has("lantern")) return "Come sit by the lantern. There’s room on the bench.";
  if (c.mist && c.lichen === "silver") return "Here I am, almost the same silver as the mist.";
  if (has("bench")) return "I’ve grown fond of this bench. I left you the wide end.";
  if (c.aurora) return "Look up. The sky is dancing.";
  if (c.fire) return "The fire’s warm. Come sit with me.";
  if (has("flowers")) return "The flowers are here to greet you too.";
  if (c.mist) return "I heard you through the mist.";
  if (c.lichen === "copper") return "The moon is silver tonight, and here I am in copper.";
  if (c.lichen === "silver") return "The moonlight catches on my silver.";
  return c.look;
}

export function createDialogue(conversation, map, {refresh, entered}) {
  const {panel, pending, updateInput, escape} = createControls(
    conversation, map, {act, tell, namePlace, approve, dismiss}
  );
  let describedFire = null, arrivalTrace = null;
  function tell(line, seed, trace = null, warning = "") {
    clearSparks();
    arrivalTrace = trace;
    describedFire = null;
    const reply = $("line");
    // Keep the full spoken reply intact, even with an older server. Only
    // separate a warning supplied as the exact prefix of this reading.
    const loss = conversation.prompt.forest_loss && warning && line.startsWith(warning);
    reply.textContent = loss ? line.slice(warning.length) : line;
    if (seed) {
      reply.insertAdjacentHTML("afterbegin",sprig(seed));
      recall(seed, map.near ? mine() : null, conversation.prompt);
    }
    if (loss) {
      const caution = document.createElement("b");
      caution.className = "warning";
      caution.textContent = warning;
      reply.prepend(caution);
    }
    reply.scrollTop = 0;
  }

  function writeSign(pointing) {
    if (!conversation.idle || data.over) return;
    if (!map.near) map.look(true);
    const hint=pointing ? "Add an existing clearing’s full name." : "Add a message of up to 28 characters.";
    tell(hint+" Sending it replaces the public sign here.");
    conversation.type(pointing ? "leave a sign pointing to " : "leave a sign saying ");
    panel();
    $("text").focus();
  }

  function namePlace(proposal) {
    if (!conversation.canSpeak || data.over) return;
    conversation.namePlace(proposal || mine().title, mine().title);
    askName();
    if (!proposal) $("text").select();
  }

  function askName() {
    const c = mine();
    if (!map.near) map.look(true);
    tell(c.title ? `We call this place “${c.title}”. What shall we call it now?`
                 : `What shall we call this ${c.name}? I’ll remember it when you come back.`);
    panel();
    $("text").focus();
  }

  function approve(proposal, tryNow) {
    if (conversation.canApprove && conversation.prompt.proposal === proposal) {
      return act("confirm", "", "button", {tryNow});
    }
  }

  function dismiss() {
    conversation.dismiss();
    tell("I’ll be here.");
    panel();
  }

  function draftLine(prompt) {
    if (prompt.mode === "name") return prompt.definition
      ? `What shall we call “${prompt.definition}”?`
      : "What shall we call your spell?";
    return `You were teaching me “${prompt.question.words}”. You can edit the meaning before review.`;
  }

  async function act(action, text, source, options = {}) {
    if (!data || !$("connection").hidden || map.burning || (action !== "enter" && (!data.you || data.over))) return;
    if (action === "undo" && !conversation.canUndo(data.last)) return;
    const fromButton = document.activeElement?.matches("button:focus-visible");
    const request = conversation.begin(action, text, source, options);
    if (!request) return;
    pending();
    if (!map.near) map.look(true);
    const reply = await post(action, request.text, request.extra);
    if (!conversation.receive(request, reply)) return;
    if (fromButton && document.activeElement === document.body) $("line").focus({preventScroll:true});
    if (reply.lookup && options.lookup) {
      panel();
      return map.findPlace(options.lookup);
    }
    if (reply.failed) {
      tell(reply.reply);
      panel();
      return;
    }
    if (action === "enter") {
      if (reply.missing) {
        tell(reply.reply);
        panel();
        return;
      }
      const returning = arrive(reply.mark) || reply.mark === data.mark;
      $("text").blur();
      pending();
      return entered(returning);
    }

    const prompt = conversation.prompt;
    if (prompt.mode === "place") return askName();
    if (reply.name_needed && action !== "invent" && prompt.definition) {
      tell("I kept your meaning. " + reply.reply);
    } else if ((reply.stale && prompt.mode === "name") || (action === "invent" && reply.ask && prompt.value)) {
      tell(draftLine(prompt));
    } else {
      // A cast gets its flower with the settled effect, never twice.
      tell(reply.reply || "", reply.issue ? null : reply.sprig, reply.arrival, reply.warning);
    }
    panel();
    // A borrowed reading starts at the words, before any action. Leave
    // keyboard focus in place when the player asked by typing.
    if (action === "preview" && prompt.mode === "preview" && map.near &&
        !document.querySelector("dialog[open]")) $("line").focus({preventScroll:true});
    if (action === "name") { $("text").blur(); sound?.chime(); }
    if (reply.learned) celebrate(reply.sprig, !!reply.issue);
    if (action === "listen") describedFire = mine()?.fire;
    await refresh();
  }

  // A held Enter must not submit the next turn when the spirit replies.
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && !e.repeat && !e.isComposing && !e.defaultPrevented &&
        map.near && !document.querySelector("dialog[open]") && escape()) {
      e.preventDefault();
      $("text").focus();
      return;
    }
    if (e.key !== "Enter" || e.isComposing) return;
    if (e.repeat) e.preventDefault();
    else if (e.target === $("text")) {
      e.preventDefault();
      $("form").requestSubmit();
    }
  });

  $("form").onsubmit = event => {
    event.preventDefault();
    const command = conversation.submit(data?.phrases);
    if (!command) {
      if (!conversation.busy && conversation.prompt.mode === "place") {
        tell("What name should I write?");
        $("text").focus();
      }
      return;
    }
    const {action, text, source} = command;
    if (text && [...text].length > 200) {
      if (conversation.prompt.mode === "confirm") {
        conversation.edit();
        panel();
      }
      tell("Please shorten that to 200 characters or fewer.");
      return;
    }
    if (action === "invent" && [...text].length > 60) {
      tell("Choose a spell name up to 60 characters.");
      return;
    }
    if (action === "dismiss") return dismiss();
    if (action === "edit") {
      conversation.edit();
      tell("What should I do differently?");
      panel();
      $("text").focus();
      return;
    }
    if (action === "find") return act("say", conversation.prompt.value, "lookup", {lookup:text});
    return act(action, text, source);
  };

  function greet(again = false) {
    const c = mine();
    if (conversation.resumeLesson(data.mark, loadLesson(data.mark))) {
      tell(draftLine(conversation.prompt));
    } else {
      const memory = data.arrival_memory;
      const welcome = again ? `Welcome back to ${c.title}. ${homecoming(c)}` : "";
      if (memory?.words && memory.mark === c.mark && memory.change) {
        const note = again && memory.woven || `${memory.change} I remember the words they used.`;
        tell(again ? `${welcome} ${note}` : `${note} ${memory.conditions ?? c.look}`, null, memory.trace);
        if (map.near) rememberSpell(memory.sprig, memory.trace.slice(memory.trace.indexOf(":")+1));
      } else if (again) {
        tell(welcome);
      } else {
        const need = c.fire ? "" : "A fire would warm us both.\n";
        tell(`${c.look.replace(". ", ".\n")}\n${need}What shall we do?`);
      }
      if (again || arrivalTrace) describedFire = c.fire;
    }
    panel(); map.look(true);
  }

  function update(was, finished) {
    const c = mine(), prior = was?.clearings.find(o => o.name === data.you);
    const {mode} = conversation.prompt;
    conversation.forgetStaleAttribution(data.arrival_memory?.trace);
    $("job").textContent = fireLine(c, conversation.prompt);
    updateInput();
    if (finished) {
      tell(finished.line, finished.sprig);
      if (finished.spell) {
        const name = document.createElement("strong");
        name.textContent = (finished.learned ? "I learned " : "") + `“${finished.spell}”`;
        $("line").prepend(name);
        sound?.spell(finished.sprig);
      }
      panel();
      return;
    }
    if (!prior) return;
    const changed = prior.fire !== c.fire;
    if ((changed || prior.fed !== c.fed || prior.tended !== c.tended || logCount(prior) !== logCount(c)) && conversation.hearthChanged()) {
      tell("The fire has changed. Ask me again.");
      panel();
      return;
    }
    if (mode !== "say" || conversation.busy) return;
    const newTurn = was.last?.id !== data.last?.id || was.last?.status !== data.last?.status;
    if (newTurn && data.last?.change && conversation.idle) {
      tell(data.last.change);
    } else if (changed && prior.fire && prior.fed === c.fed &&
        (describedFire === prior.fire || $("line").textContent === was.last?.line || $("line").textContent.endsWith(prior.look))) {
      tell(c.fire === "cold" ? "The ashes are cold. I’ll curl up here awhile." : c.look);
    } else if (arrivalTrace && arrivalTrace !== data.arrival_memory?.trace) {
      // A withdrawal or undo can erase the trace while we're still here.
      // Never introduce a second memory on a background poll.
      tell(c.look);
    }
    if (changed || newTurn || was.last?.undoable !== data.last?.undoable) panel();
  }

  return {act, namePlace, writeSign, tell, greet, panel, update};
}
