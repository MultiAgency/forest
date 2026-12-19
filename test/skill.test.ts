import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("../.agents/skills/spark-forest/", import.meta.url));

test("Spark Forest skill links resolve as literal paths in the editor", () => {
  const missing = [];
  for (const file of readdirSync(root, {recursive:true, encoding:"utf8"})) {
    if (!file.endsWith(".md")) continue;
    const path = resolve(root, file);
    const lines = readFileSync(path, "utf8").split("\n");
    let fence;
    for (const [index, line] of lines.entries()) {
      const marker = line.trimStart().match(/^(?:`{3,}|~{3,})/)?.[0];
      if (marker && !fence) fence = marker;
      else if (fence && line.trim() === fence) fence = undefined;
      if (fence) continue;
      const prose = line.replace(/`[^`]*`/g, "");
      for (const [, target] of prose.matchAll(/(?<!!)\[[^\]]*\]\(([^)]+)\)/g)) {
        if (!target || /^[a-z]+:\//i.test(target)) continue;
        // VS Code's prompt validator includes #headings in the filename.
        if (!existsSync(resolve(dirname(path), target))) missing.push(`${file}:${index+1} ${target}`);
      }
    }
  }
  assert.deepEqual(missing, [], "Link to the file and name the section in the text");
});
