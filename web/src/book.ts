import { $ } from "./dom.ts";
import { many, sprig } from "./art.ts";
import { rand } from "./clearing-model.ts";
import { data, mine, post } from "./session.ts";
import type { Moment as Told, Story, Volume } from "./contract.ts";

// A moment whose words were withdrawn is left out of the book.
type Moment = Told & { readonly words: string };
const recalled = (memory: Story["memory"]) => (memory?.moments ?? []).filter((m): m is Moment => m.words !== null);
import type { Action, Conversation, Source } from "./conversation.ts";

// What the book asks of the dialogue.
export type BookDialogue = {
  act(action: Action, text: string, source: Source): unknown;
  writeSign(pointing: boolean): unknown;
  namePlace(): unknown;
};

// Two fronds shelter a spark at the close of a chapter.
const frond = `<path d="M80 23Q56 32 26 16M55 25Q50 19 49 13M42 23L32 26"/>
  <path fill="currentColor" stroke="none" d="M71 25Q61 24 59 14Q68 16 71 25M64 26Q57 35 46 31Q51 26 64 26M48 24Q37 21 35 11Q44 14 48 24M32 19Q22 20 14 12Q26 11 32 19"/>
  <circle cx="48" cy="11" r="2"/><circle cx="30" cy="27" r="1.5"/>`;
const seal = `<svg class="seal" viewBox="0 0 180 40" aria-hidden="true">
  <g stroke="#96bbb0" fill="none" color="#96bbb0">${frond}<g transform="translate(180 0) scale(-1 1)">${frond}</g></g>
  <path fill="#ffda94" d="M90 3Q91 17 100 19Q91 20 90 32Q89 20 80 19Q89 17 90 3"/>
  <circle fill="#ffda94" cx="90" cy="36" r="1.4"/></svg>`;

// The thread and its fine roots are decorative. Each passage is also a native disclosure.
const root = `<svg class="root" viewBox="0 0 32 46" aria-hidden="true">
  <path d="M10 0 Q8 12 11 19 T10 46 M11 19 Q13 12 23 10 M16 13 L16 8
    M11 24 Q10 29 3 33 M11 27 Q14 34 21 35 M16 33 L17 39"
    stroke="currentColor" stroke-width=".9" fill="none" stroke-linecap="round"/>
  <circle cx="11" cy="20" r="2.8" fill="#ffda94"/>
  <circle cx="24" cy="10" r="1.3" fill="currentColor"/></svg>`;

// Join a single speaker's consecutive actions for reading. Names on signs and
// deliveries can contain sentence breaks, so leave those passages verbatim.
const list = Intl.ListFormat && new Intl.ListFormat("en");
function prose(line: string, continuing=false) {
  const who=line?.match(/^(Someone|An agent) /)?.[1];
  if (!who || !list || !line.endsWith(".") || line.includes(" pointing to ") || line.includes(" brought ")) return line;
  const lines=line.slice(0,-1).split(". ");
  const actions: string[]=[];
  while (lines[0]?.startsWith(who+" ")) actions.push(lines.shift()!.slice(who.length+1));
  return [(continuing ? "They" : who)+" "+list.format(actions), ...lines].join(". ")+".";
}

function objects(items: readonly string[]) {
  const names: Record<string, string>={stones:"a ring of stones",flowers:"flowers",bunting:"bunting"};
  const labels=items.map(item=>names[item] || "a "+item);
  return list ? list.format(labels) : labels.join(" and ");
}

// Join matching passages only when we can describe exactly what both places
// already had and what each gained. Their two sources stay separate.
function sameGifts(a: Moment,b: Moment | undefined) {
  return a.added?.length && b?.added?.length && a.title && b.title && a.title!==b.title && a.place!==b.place &&
    a.forest===b.forest && !a.nested && !b.nested && a.words===b.words &&
    a.meaning===b.meaning && a.taught===b.taught && a.change===b.change && a.already.join()===b.already.join();
}

function telling(m: Moment,other: Moment | null | undefined,words: string) {
  if (m.nested) return `These words were woven into “${m.words}”. `+prose(m.change);
  const lead=m.words===words ? "" : `I heard “${m.words}”. `;
  if (!m.added?.length) return lead+prose(m.change);
  const before=m.already.length ? (other ? "Both clearings" : "This clearing")+" already had "+objects(m.already)+". " : "";
  return lead+before+"The words brought "+objects(m.added)+(other ? " to each." : ".");
}

export function initBook(conversation: Conversation, dialogue: BookDialogue) {
  // The book requests a snapshot only when opened. Reading a passage never sends a turn.
  const book = $("book"), paper = $("paper"), sections = [...book.querySelectorAll<HTMLButtonElement>("nav button")];
  let volume: Volume | null | undefined, opening = 0;
  function landscape(n: number) {
    const pines = many(27, i => {
      const x = i*16, h = Math.round(16+rand(n*61+i)*44+Math.abs(x-210)/10);
      return `<path transform="translate(${x} 98) scale(${h/60})" d="M0 -60L-9 -35L-5 -37L-15 -17L-9 -20L-21 0H21L9 -20L15 -17L5 -37L9 -35Z"/>`;
    });
    return `<svg aria-hidden="true" viewBox="0 0 420 100">
      <defs><linearGradient id="dusk${n}" x2="0" y2="1"><stop stop-color="#182e48"/><stop offset=".66" stop-color="#957b86"/><stop offset="1" stop-color="#f9bc79"/></linearGradient></defs>
      <rect width="420" height="100" rx="6" fill="url(#dusk${n})"/>
      <circle cx="${110+Math.round(rand(n)*210)}" cy="33" r="16" fill="#ffe4af"/>
      <path fill="#40546c" d="M0 50L60 25L134 64L192 44L237 64L306 34L420 78V99H0Z"/>
      <path fill="#243e52" d="M0 68L117 51L222 79L339 53L420 60V99H0Z"/>
      <g fill="#102531">${pines}</g></svg>`;
  }
  function showPage(index: number) {
    sections.forEach((button,i) => button.setAttribute("aria-pressed", String(index===i)));
    if (!volume) return;
    paper.replaceChildren();
    const add = <Tag extends keyof HTMLElementTagNameMap>(parent: Element,tag: Tag,text: string | null,style="") => {
      const el = document.createElement(tag);
      el.textContent=text; el.className=style; parent.append(el); return el;
    };
    function preview(b: HTMLButtonElement,words: string) {
      b.disabled=!conversation.canSpeak || !!data!.over;
      b.onclick=()=>{
        if (!conversation.canSpeak || data!.over) return;
        book.close();
        dialogue.act("preview",words,"book");
      };
    }
    function word(parent: Element,words: string,seed=volume!.sprigs?.[words]) {
      const b=add(parent,"button",`“${words}”`,"word");
      if (Array.isArray(seed)) b.insertAdjacentHTML("afterbegin",sprig(seed));
      preview(b,words);
    }
    function witness(parent: Element,m: Moment,when="") {
      const scene=add(parent,"div","","witness");
      add(scene,"small",`${when}Forest ${m.forest} · ${m.title || m.place}`);
      const who=m.agent ? "An agent" : "Someone";
      const spoken=m.nested
        ? `${who} spoke “${m.words}”, with these words woven in.`
        : `${who} spoke “${m.words}”.`;
      const outcome=prose(m.change,true);
      add(scene,"p",outcome ? spoken+" "+outcome : spoken);
    }
    function story(parent: Element,row: Story) {
      const {origin,memory}=row;
      const moments=recalled(memory);
      const page=add(parent,"div","","life");
      if (!data!.over && conversation.canSpeak) {
        preview(add(page,"button","Preview here","tryHere"),row.words);
      }
      const title=add(page,"h3",`“${row.words}”`);
      if (row.sprig) title.insertAdjacentHTML("afterbegin",sprig(row.sprig));
      const trail=add(page,"div","","memory");
      function passage(label: string,line: string) {
        const leaf=add(trail,"details","","leaf");
        const heading=add(leaf,"summary","");
        heading.insertAdjacentHTML("afterbegin",root);
        add(heading,"small",label);
        add(heading,"span",line);
        return add(leaf,"div","","evidence");
      }
      let forest=origin?.forest;
      if (origin) {
        const place=origin.where[0]!.toUpperCase()+origin.where.slice(1);
        const first=passage(place,`${origin.agent?"An agent":"Someone"} taught me to ${origin.meaning}.`);
        for (const note of row.notes) add(first,"p",note);
        for (const part of origin.parents || []) {
          if (part.words === null) continue;
          const branch=add(trail,"div","","branch");
          add(branch,"span","Woven from");
          if (data!.phrases?.includes(part.words)) word(branch,part.words,part.sprig);
          else {
            const name=add(branch,"em",`“${part.words}”`);
            if (part.sprig) name.insertAdjacentHTML("afterbegin",sprig(part.sprig));
          }
        }
      }
      for (let i=0;i<moments.length;i++) {
        const m=moments[i]!;
        if (forest && m.forest>forest) {
          add(trail,"p","The woods grew back. The words remained.","regrowth");
        }
        forest=m.forest;
        const other=sameGifts(m,moments[i+1]) ? moments[i+1] : null;
        if (other) i++;
        const where=m.title ? "At "+m.title : "In the "+m.place;
        const source=passage(other ? where+" and "+other.title : where,telling(m,other,row.words));
        for (const cast of other ? [m,other] : [m]) {
          if (cast.nested && cast.sprig) source.insertAdjacentHTML("afterbegin",sprig(cast.sprig));
          const speaker=cast.agent ? "An agent" : "Someone";
          const at=other ? " at "+cast.title : "";
          add(source,"p",`${speaker}${at} said “${cast.words}”. `+prose(cast.change,true));
        }
        if (m.meaning) add(source,"p",`It meant “${m.meaning}” then.`);
        if (m.taught) add(source,"p","Taught "+m.taught+".");
      }
      if (memory) {
        const places=memory.places;
        add(page,"p",`I heard these words in ${places} clearing${places===1?"":"s"}.`,"reach");
        const related=memory.woven.filter(w=>data!.phrases?.includes(w));
        for (const words of related) {
          const branch=add(trail,"div","","branch");
          add(branch,"span","Woven into");
          word(branch,words,moments.find(m=>m.nested && m.words===words)?.sprig);
        }
      } else add(page,"p","I remember the lesson. I haven’t seen these words change a clearing yet.","reach");
      return page;
    }
    function entry(row: Story) {
      const block=add(paper,"article","");
      word(block,row.words,row.sprig);
      const memory=row.memory;
      const moments=recalled(memory);
      if (moments.length) witness(block,moments.at(-1)!,moments.length>1?"Latest · ":"");
      if (!row.origin && !moments.length) {
        for (const note of row.notes) add(block,"p",note,"ink");
        return;
      }
      const fold=add(block,"details","","story");
      const toggle=add(fold,"summary","Follow these words");
      toggle.setAttribute("role","button");
      const label="Follow these words: "+row.words;
      toggle.setAttribute("aria-label",label);
      let scroll: number | undefined, page: HTMLElement | undefined;
      toggle.onclick=event=>{
        // Turn the page and restore its scroll position in the same frame.
        event.preventDefault();
        fold.open=!fold.open;
        if (fold.open) scroll=paper.scrollTop;
        block.classList.toggle("reading",fold.open);
        toggle.textContent=fold.open ? "‹ "+sections[index]!.textContent : "Follow these words";
        if (fold.open) toggle.removeAttribute("aria-label");
        else toggle.setAttribute("aria-label",label);
        if (fold.open) page=story(fold,row);
        else page?.remove();
        paper.scrollTop=fold.open ? 0 : scroll!;
      };
    }

    if (index===0) {
      add(paper,"h3",volume.title || volume.clearing);
      const local=mine()?.ecology;
      if (local && !data!.over) add(paper,"p",local.line,"ink");
      if (conversation.idle && !data!.over) {
        const tools=add(paper,"details","");
        add(tools,"summary","Tend this clearing");
        const signs=add(tools,"div","","signActions");
        add(signs,"button","Write a sign","word").onclick=()=>{
          book.close(); dialogue.writeSign(false);
        };
        add(signs,"button","Point to a clearing","word").onclick=()=>{
          book.close(); dialogue.writeSign(true);
        };
        add(signs,"button","Rename this place","word").onclick=()=>{
          book.close(); dialogue.namePlace();
        };
      }
      if (!volume.pages.length) add(paper,"p","Changes to this clearing will appear here.");
      for (const row of volume.pages) {
        const block=add(paper,"article","");
        // Withdrawn words leave the passage without a heading.
        if (row.words && row.margin) {
          const heading=add(block,"div","","borrowed");
          word(heading,row.words);
          add(heading,"small",row.margin,"margin");
        } else if (row.words) word(block,row.words);
        add(block,"p",prose(row.line));
      }
    } else if (index===1) {
      if (volume.words.length) {
        add(paper,"h3","Spells taught or cast here");
        volume.words.forEach(entry);
      }
      if (conversation.idle && !data!.over && data!.sequence) {
        add(paper,"p",`I remember “${data!.sequence}”. If you have a name for it, say “Let’s call that…”`,"ink");
      } else if (!volume.words.length) {
        add(paper,"p","No spells here yet. What would you like the forest to remember?");
      }
    } else {
      if (!volume.chapters.length) add(paper,"p","The first forest still stands.");
      for (const c of volume.chapters) {
        paper.insertAdjacentHTML("beforeend",landscape(c.number));
        add(paper,"h3",`Forest ${c.number}`);
        add(paper,"p",`${c.places} clearing${c.places===1?"":"s"} remembered.` +
          (c.ending ? " "+c.ending.score : c.fires==null?"":` ${c.fires} fire${c.fires===1?"":"s"} still burning when the forest fell.`));
        if (c.ending) add(paper,"p",c.ending.line,"ink");
        c.words.forEach(entry);
        if (!c.ending) add(paper,"p","The forest is gone. The spirit remembers.","ink");
        paper.insertAdjacentHTML("beforeend",seal);
      }
    }
    paper.scrollTop=0;
  }
  sections.forEach((button,i)=>button.onclick=()=>showPage(i));
  $("shut").onclick=()=>book.close();
  async function openBook(index: number) {
    const turn=++opening;
    volume=null; paper.textContent="Turning the pages…";
    $("report").open=false;
    book.showModal(); showPage(data!.over?2:index);
    const result=await post("book");
    if (turn!==opening || !book.open) return;
    if (!("pages" in result)) { paper.textContent=result.reply || "The book is unavailable."; return; }
    volume=result;
    showPage(sections.findIndex(b=>b.getAttribute("aria-pressed")==="true"));
  }
  $("folio").onclick=()=>openBook(0);
}
