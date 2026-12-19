import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";

// dom.ts promises the scripts that these elements exist. Hold it to the page.
test("every element the scripts rely on is in the page, with the tag they expect", () => {
  const page = fs.readFileSync(new URL("../web/index.html", import.meta.url), "utf8");
  const tags = new Map([...page.matchAll(/<([a-zA-Z0-9]+)\b[^>]*?\bid="([^"]+)"/g)].map(([, tag, id]) => [id!, tag!]));
  const types = fs.readFileSync(new URL("../web/src/dom.ts", import.meta.url), "utf8");
  const promised = [...types.matchAll(/& Record<([^,]+), (\w+)>/g)];
  assert.ok(promised.length > 5);
  for (const [, ids, kind] of promised) {
    for (const [, id] of ids!.matchAll(/"([\w-]+)"/g)) {
      const tag = tags.get(id!);
      assert.ok(tag, `#${id} is missing from index.html`);
      const expected = kind!.replace(/^(HTML|SVG)|Element$/g, "").toLowerCase();
      const known: Record<string, string> = { div: "div", p: "paragraph", textarea: "textarea", svg: "svg", g: "g" };
      assert.equal(known[tag] ?? tag, expected, `#${id}`);
    }
  }
});
