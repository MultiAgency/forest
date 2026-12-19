// How a failing generated test is run again. fast-check prints, with the
// minimized failure, a seed, a shrink path and, for a sequence of steps, a
// replayPath. Give all three back and the same sequence fails the same way:
//
//   SEED=-1819918769 SHRINK=116:1:2 STEPS=AAAAB:F \
//     node --test --test-name-pattern='breaks a promise' test/property/conversation.test.ts
//
// RUNS changes how many cases a passing run generates.
import assert from "node:assert/strict";
import type * as fc from "fast-check";

const env = (name: string, shape: RegExp, what: string) => {
  const value = process.env[name];
  if (value === undefined) return undefined;
  assert.match(value, shape, `${name} must be ${what}. Got “${value}”.`);
  return value;
};
const seed = env("SEED", /^-?\d+$/, "the seed fast-check printed, a whole number");
const path = env("SHRINK", /^\d+(:\d+)*$/, "the path fast-check printed, like 116:1:2");
// The order of the steps that failed, as fast-check wrote it after replayPath=.
export const steps = env("STEPS", /^[A-Za-z0-9+/]*:[A-Za-z0-9+/]*$/, "the replayPath fast-check printed, like AAAAB:F");
const runs = env("RUNS", /^[1-9]\d*$/, "a whole number of cases from 1");
assert.ok(!path || seed, "SHRINK needs the SEED it was printed with.");
assert.ok(!steps || (seed && path), "STEPS needs the SEED and SHRINK it was printed with.");

export const replaying = seed !== undefined;
// A replay stops at the failure it was asked for instead of shrinking it again.
export const run = (cases: number): fc.Parameters<unknown> => ({
  numRuns:Number(runs ?? cases),
  ...(seed !== undefined && {seed:Number(seed)}),
  ...(path !== undefined && {path, endOnFailure:true})
});
