// Captured baselines are kept together or not at all. If any scenario asked for
// failed, none is written, so a failed capture leaves every baseline as it was.
import fs from "node:fs";

/** Writes each captured baseline to its file. Answers how many were written. */
export function keep(captured: ReadonlyMap<string, string>, failed: number): number {
  if (failed) return 0;
  for (const [file, text] of captured) fs.writeFileSync(file, text);
  return captured.size;
}
