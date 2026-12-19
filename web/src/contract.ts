// What the keeper sends, as the browser reads it. server.py and game.py decide
// every value here. test/contract.test.ts checks these shapes against replies
// the Python application really gave.
import * as Schema from "effect/Schema";
// Named one by one: taking them out of the namespace at run time would ship all of Schema.
import { Array as List, Boolean as Flag, NullOr, Number as Count, String as Text, Struct, optionalKey as maybe } from "effect/Schema";
import type { Issue } from "effect/SchemaIssue";

// A bookmark names a place and grants nothing. A title is what players type,
// and a clearing's name is its kind of ground. Only a mark opens a clearing.
export const Mark = Text.pipe(Schema.brand("Mark"));
export type Mark = typeof Mark.Type;

// Turns, echoes and visits are all counted in turns.
export const TurnId = Count.pipe(Schema.brand("TurnId"));
export type TurnId = typeof TurnId.Type;

// What a visitor was told on arrival: the turn and the thing it left.
export const Trace = Text.pipe(Schema.brand("Trace"));
export type Trace = typeof Trace.Type;

// Three tokens the keeper issues and takes back unread. Each answers a
// different question, so none may stand in for another.
export const Proposal = Text.pipe(Schema.brand("Proposal"));
export type Proposal = typeof Proposal.Type;
export const Reading = Text.pipe(Schema.brand("Reading"));
export type Reading = typeof Reading.Type;
export const UndoProof = Text.pipe(Schema.brand("UndoProof"));
export type UndoProof = typeof UndoProof.Type;

// A spell's stem and flower.
export const Sprig = Schema.Tuple([Count, Count]);
export type Sprig = typeof Sprig.Type;

// An operator can withdraw reported wording from public view (moderation.py).
// Text the visitor could act on arrives as null: a sign, a spell's name, the
// words of a question or a reading. Anywhere else the wording is replaced by
// this mark, even where the keeper names a kind of ground or the state of a fire.
export const Withdrawn = Schema.Literal("[withdrawn]");
export type Withdrawn = typeof Withdrawn.Type;

export const Terrain = Schema.Literals(["pines", "birch", "meadow", "ridge", "river", "barn"]);
export type Terrain = typeof Terrain.Type;
export const Fire = Schema.Literals(["blazing", "burning", "embers", "cold"]);
export type Fire = typeof Fire.Type;

// A sign carries a message or points to a clearing, never both.
export const Sign = Schema.Union([Struct({ text: Text }), Struct({ to: Text })]);
export type Sign = typeof Sign.Type;

const Ecology = Struct({
  offer: Text, need: Text, purpose: Text, supplied_by: NullOr(Text), renews: Count, line: Text
});

// Unclaimed ground, drawn before anyone arrives.
export const Plot = Struct({
  name: Text, terrain: Schema.Union([Terrain, Withdrawn]), at: Schema.Tuple([Count, Count]), things: List(Text)
});
export type Plot = typeof Plot.Type;

export const Clearing = Struct({
  ...Plot.fields,
  title: maybe(Text), mark: maybe(Mark), sign: maybe(NullOr(Sign)),
  ecology: Ecology, look: Text, fire: NullOr(Schema.Union([Fire, Withdrawn])), lit: Flag, burned: Flag,
  fed: maybe(Count), logs: maybe(Count), tended: maybe(Count),
  lichen: maybe(Text), mist: maybe(Flag), aurora: maybe(Flag)
});
export type Clearing = typeof Clearing.Type;

// The latest change to a clearing, as every visitor is told it.
const Turn = Struct({
  id: TurnId, status: Text, line: NullOr(Text), undoable: NullOr(TurnId), composed: Flag, change: Text
});
export type Turn = typeof Turn.Type;

// The outcome of one visitor's own turn. It names no capability.
const Receipt = Struct({
  id: TurnId, status: Text, line: NullOr(Text), outcome: maybe(Text), changed: maybe(Flag),
  spell: maybe(NullOr(Text)), learned: maybe(Flag), sprig: maybe(NullOr(Sprig))
});
export type Receipt = typeof Receipt.Type;

const Ending = Struct({ score: Text, from: Text, line: Text });

// The words a looked-up place is known for.
const PlaceMemory = Struct({ mark: Mark, words: Text, meaning: Text, change: Text, sprig: NullOr(Sprig) });

// What a returning visitor finds still standing, and who left it.
const ArrivalMemory = Struct({
  mark: Mark, words: Text, trace: Trace, change: Text, sprig: NullOr(Sprig),
  woven: maybe(Text), conditions: maybe(Text)
});
export type ArrivalMemory = typeof ArrivalMemory.Type;

const Echo = Schema.Tuple([TurnId, Text, maybe(Text)]);

export const Forest = Struct({
  you: NullOr(Text), mark: NullOr(Mark), last: NullOr(Turn), sequence: NullOr(Text), receipt: NullOr(Receipt),
  clearings: List(Clearing), match: NullOr(Text), memory: NullOr(PlaceMemory), arrival_memory: NullOr(ArrivalMemory),
  echoes: List(Echo), free: List(Plot), fires: Count, rings: Count, over: NullOr(Ending),
  phrases: List(Text), ideas: List(Text), asks: List(Text)
});
export type Forest = typeof Forest.Type;

// The keeper reads its own question and drawing back, so keep what we don't know.
const kept = [Schema.Record(Text, Schema.Unknown)] as const;
export const Question = Schema.StructWithRest(Struct({
  words: Text, mark: Mark, request: maybe(Text), inventing: maybe(Flag),
  color_pattern: maybe(Flag), memory: maybe(Count)
}), kept);
export type Question = typeof Question.Type;

// A question whose words were withdrawn. It can be shown to nobody and answered by nobody.
const Withheld = Schema.StructWithRest(Struct({ words: Schema.Null }), kept);

export const Demonstration = Schema.StructWithRest(Struct({
  things: maybe(List(Text)), lichen: maybe(Text), mist: maybe(Flag), aurora: maybe(Flag)
}), kept);
export type Demonstration = typeof Demonstration.Type;

// The fire as it stood when a reading was given.
export const Hearth = List(NullOr(Count));
export type Hearth = typeof Hearth.Type;

// Every spoken answer. The keeper sets only the fields a reply needs.
export const Reply = Struct({
  reply: Text, failed: maybe(Flag), stale: maybe(Flag), lookup: maybe(Flag),
  about: maybe(Text), arrival: maybe(Trace), cue: maybe(Text),
  // A lesson under way.
  ask: maybe(Flag), confirm: maybe(Flag), name_needed: maybe(Flag), learned: maybe(Flag),
  question: maybe(Schema.Union([Question, Withheld])), proposal: maybe(Proposal), definition: maybe(Text), demonstration: maybe(Demonstration),
  // A spell read before it is cast.
  reading: maybe(Reading), words: maybe(NullOr(Text)), origin: maybe(NullOr(Text)), hearth: maybe(Hearth),
  command: maybe(Text), whole_request: maybe(Flag), forest_loss: maybe(Flag), warning: maybe(Text),
  // A turn begun, and the proof that takes it back.
  issue: maybe(TurnId), undo: maybe(UndoProof), sprig: maybe(NullOr(Sprig)),
  // A clearing's name.
  naming: maybe(Text), previous: maybe(NullOr(Text)), title: maybe(Text)
});
export type Reply = typeof Reply.Type;

// Finding a clearing: it exists, it could be made, or the name won't do.
export const Entry = Schema.Union([
  Struct({ mark: Mark, title: Text, clearing: Text, created: Flag }),
  Struct({ missing: Schema.Literal(true), title: Text, reply: Text }),
  Struct({ reply: Text })
]);
export type Entry = typeof Entry.Type;

const Moment = Struct({
  issue: TurnId, forest: Count, agent: Flag, place: Text, title: maybe(NullOr(Text)), words: NullOr(Text),
  taught: NullOr(Text), sprig: maybe(NullOr(Sprig)), meaning: NullOr(Text),
  already: List(Text), added: List(Text), nested: Flag, change: Text
});
export type Moment = typeof Moment.Type;

const Story = Struct({
  words: Text, notes: List(Text), sprig: maybe(NullOr(Sprig)),
  origin: NullOr(Struct({
    where: Text, forest: Count, meaning: Text, agent: Flag,
    parents: List(Struct({ words: NullOr(Text), sprig: maybe(NullOr(Sprig)) }))
  })),
  memory: NullOr(Struct({ places: Count, moments: List(Moment), woven: List(Text) }))
});
export type Story = typeof Story.Type;

export const Volume = Struct({
  number: Count, clearing: NullOr(Text), title: maybe(NullOr(Text)),
  pages: List(Struct({ line: Text, words: NullOr(Text), margin: maybe(Text) })),
  sprigs: Schema.Record(Text, NullOr(Sprig)),
  words: List(Story),
  chapters: List(Struct({
    number: Count, places: maybe(NullOr(Count)), fires: maybe(NullOr(Count)),
    ending: NullOr(Ending), words: List(Story)
  }))
});
export type Volume = typeof Volume.Type;

// The Chronicle, or the reason it stays shut.
export const Book = Schema.Union([Volume, Struct({ reply: Text })]);

export const Wish = Struct({ received: Flag });

// A refusal still speaks, when it can.
export const Refusal = Struct({ reply: maybe(Text) });

// Where a reply stopped matching, for a developer: field names and positions,
// never a value. A name the contract does not define is a player's, so it is left out.
const FIELDS = new Set([Plot, Clearing, Ecology, Turn, Receipt, Ending, PlaceMemory, ArrivalMemory, Forest, Reply, Moment,
  Story, Volume, Wish, Refusal, ...Entry.members].flatMap(shape => Object.keys(shape.fields)).concat(
  ["text", "to", "words", "mark", "request", "inventing", "color_pattern", "memory", "things", "where", "parents",
    "places", "moments", "woven", "pages", "margin", "chapters", "ending", "fires", "number"]));

function faults(issue: Issue, path: readonly PropertyKey[]): string[] {
  switch (issue._tag) {
    case "Pointer": return faults(issue.issue, [...path, ...issue.path]);
    case "Filter": case "Encoding": return faults(issue.issue, path);
    case "Composite": return issue.issues.flatMap(inner => faults(inner, path));
    case "AnyOf": if (issue.issues.length) return issue.issues.flatMap(inner => faults(inner, path));
  }
  const at = path.map(key => typeof key === "number" ? `[${key}]` : typeof key === "string" && FIELDS.has(key) ? `.${key}` : ".…").join("");
  return [`${at.replace(/^\./, "") || "the reply"} (${issue._tag})`];
}

export const mismatch = (issue: Issue): string => [...new Set(faults(issue, []))].slice(0, 4).join(", ");
