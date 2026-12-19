// Build the browser modules. Each source file stays its own module, so the
// page, the startup probe and the browser checks address them as before.
// Only what they import from node_modules is gathered into shared chunks.
import fs from "node:fs";
import path from "node:path";
import { build, type Plugin } from "esbuild";

const root = path.resolve(import.meta.dirname, "..");
const web = path.join(root, "web"), source = path.join(web, "src");
const PIXI = "pixi.min.mjs";  // prepared separately by scripts/prepare_pixi.py

// The build removes only what a build wrote: its shared chunks, whose names
// change with their contents. Every other module is written over in place, and
// a file in web/ that has no source here is never touched.
const CHUNK = /^chunk-[A-Z0-9]{8}\.mjs$/;
for (const file of fs.readdirSync(web)) {
  if (CHUNK.test(file)) fs.rmSync(path.join(web, file));
}
const shared = { bundle: true, format: "esm", target: "es2023", minify: true, legalComments: "none", logLevel: "warning" } as const;

// A sibling source file is served as a module of its own.
const sibling = (prefix: string, filter: RegExp): Plugin => ({
  name: "served-modules",
  setup({ onResolve }) {
    onResolve({ filter }, ({ path: wanted, kind }) => kind === "entry-point" ? null :
      { path: `${prefix}${path.basename(wanted, ".ts")}.mjs`, external: true });
  }
});

const game = await build({
  ...shared,
  entryPoints: fs.readdirSync(source).filter(file => file.endsWith(".ts") && !file.endsWith(".d.ts")).map(file => path.join(source, file)),
  outdir: web, splitting: true, external: ["./" + PIXI], plugins: [sibling("./", /^\.\/[\w-]+\.ts$/)],
  outExtension: { ".js": ".mjs" }, chunkNames: "chunk-[hash]", metafile: true
});

// The visual study page loads the same modules the game serves. The image carries no study.
const study = path.join(root, "test/visual/study.ts");
if (fs.existsSync(study)) await build({
  ...shared, entryPoints: [study], outfile: path.join(root, "test/visual/study.mjs"),
  plugins: [sibling("/", /web\/src\/[\w-]+\.ts$/)]
});

const sizes = Object.entries(game.metafile.outputs).map(([file, { bytes }]) => [path.basename(file), bytes] as const);
for (const [file] of sizes) {
  if (file.startsWith("chunk-") && !CHUNK.test(file)) throw new Error(`${file} is a chunk the next build would not remove`);
}
const total = sizes.reduce((sum, [, bytes]) => sum + bytes, 0);
console.log(`Built ${sizes.length} modules, ${total} bytes: ` +
  sizes.filter(([file]) => file.startsWith("chunk-")).map(([file, bytes]) => `${file} ${bytes}`).join(", "));
