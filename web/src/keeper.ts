// The one road to the keeper. Every request is sent once: a turn that may have
// landed is never sent again on the player's behalf. Each answer is checked
// against the contract before any other module sees it.
import * as Cause from "effect/Cause";
import * as Context from "effect/Context";
import * as Data from "effect/Data";
import * as Effect from "effect/Effect";
import * as Layer from "effect/Layer";
import * as ManagedRuntime from "effect/ManagedRuntime";
import * as Schema from "effect/Schema";
import { mismatch, Refusal } from "./contract.ts";

// No answer came, or none came in time.
export class Unreachable extends Data.TaggedError("Unreachable")<{}> {}
// An answer came that the contract doesn't describe.
export class Unreadable extends Data.TaggedError("Unreadable")<{}> {}
// The keeper declined, and may have said why.
export class Refused extends Data.TaggedError("Refused")<{ readonly reply: string | undefined }> {}

export type Answer = { readonly ok: boolean; readonly body: unknown };

// Carries one request to the keeper. The browser uses fetch.
export class Wire extends Context.Service<Wire, (path: string, init: RequestInit) => Effect.Effect<Answer, Unreachable | Unreadable>>()("spark/Wire") {
  // One signal covers the whole request, from sending it to the last of its
  // body, so a request that is timed out or interrupted is aborted at either
  // stage. A body that stops arriving is the network's failure. Only a body
  // that arrived whole and is not JSON is unreadable.
  static readonly fetch = Layer.succeed(Wire, (path, init) => Effect.tryPromise({
    try: async signal => {
      const response = await fetch(path, {...init, signal});
      return {ok:response.ok, text:await response.text()};
    },
    catch: () => new Unreachable()
  }).pipe(Effect.flatMap(({ok, text}) => Effect.try({
    try: (): Answer => ({ok, body:JSON.parse(text)}), catch: () => new Unreadable()
  }))));
}

type Contract = Schema.Top & { readonly DecodingServices: never };

export const hear = <S extends Contract>(
  contract: S, path: string, patience: number, init: RequestInit = {}
): Effect.Effect<S["Type"], Unreachable | Unreadable | Refused, Wire> => Effect.gen(function* () {
  const send = yield* Wire;
  const {ok, body} = yield* send(path, init).pipe(
    Effect.timeoutOrElse({duration:patience, orElse:() => Effect.fail(new Unreachable())}));
  // A developer is told where the reply stopped matching: field names only.
  const read = <T extends Contract>(shape: T) => Schema.decodeUnknownEffect(shape)(body).pipe(Effect.mapError(error => {
    console.warn(`Unreadable reply from ${path.replace(/\?.*/, "")}: ${mismatch(error.issue)}`);
    return new Unreadable();
  }));
  if (!ok) return yield* new Refused({reply:(yield* read(Refusal)).reply});
  return yield* read(contract);
});

// One runtime for the life of the page. It holds nothing to release: leaving
// the page ends any request still in flight.
const runtime = ManagedRuntime.make(Wire.fetch);

// Settle a request that has already turned its failures into values. Anything
// left is a defect and is thrown.
export const settle = <A>(request: Effect.Effect<A, never, Wire>): Promise<A> =>
  runtime.runPromiseExit(request).then(exit => {
    if (exit._tag === "Success") return exit.value;
    throw Cause.squash(exit.cause);
  });
