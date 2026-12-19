// The page's own modules, as the scripts import them from inside the browser.
// A specifier that starts with "/" is a path to the compiler, which never
// matches an exact ambient name, and an ambient module cannot re-export from a
// relative path. A pattern is still consulted, so each one matches its served
// path and takes the type of the source it is built from.
declare module "*/clearing.mjs" { const served: typeof import("../web/src/clearing.ts"); export = served; }
declare module "*/session.mjs" { const served: typeof import("../web/src/session.ts"); export = served; }
declare module "*/sound.mjs" { const served: typeof import("../web/src/sound.ts"); export = served; }
