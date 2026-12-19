// The elements index.html always provides, by id. test/page.test.ts keeps this true.
type Page = unknown
  & Record<"board" | "borrow" | "clearWish" | "closeWish" | "folio" | "listen" | "makeWish" | "placard" | "send" | "sendWish" | "shut" | "sound" | "suggest" | "supply" | "undo" | "visit" | "where", HTMLButtonElement>
  & Record<"report", HTMLDetailsElement>
  & Record<"book" | "wish", HTMLDialogElement>
  & Record<"choices" | "ecology" | "ideas" | "job" | "keeper" | "line" | "map" | "mapNotes" | "mapSign" | "memory" | "memoryArt" | "memoryUse" | "memoryWords" | "news" | "paper" | "picks" | "result" | "scene" | "steps" | "view", HTMLDivElement>
  & Record<"form" | "search", HTMLFormElement>
  & Record<"query", HTMLInputElement>
  & Record<"hint" | "wishStatus", HTMLParagraphElement>
  & Record<"connection", HTMLSpanElement>
  & Record<"text" | "wishNote", HTMLTextAreaElement>
  & Record<"glades" | "wishFirefly" | "wishMeteor" | "wishSeed" | "woods", SVGGElement>
  & Record<"forest" | "weather" | "wishLight", SVGSVGElement>;

// The scene draws a few elements of its own, which come and go.
type Find = { <Id extends keyof Page>(id: Id): Page[Id]; (id: "spirit" | "carried"): SVGGElement | null };

export const $ = ((id: string) => document.getElementById(id)) as Find;
export const wait = (ms: number) => new Promise(r => setTimeout(r, ms));
export const motionPreference=matchMedia("(prefers-reduced-motion: reduce)");
