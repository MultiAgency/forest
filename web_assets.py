"""The files required by a playable clearing, shared by the server and startup probe."""
import re


# The build writes flat, relative ES modules, including a lazy import of the PixiJS stage.
LOCAL_MODULE = re.compile(r"""\b(?:from\s*|import\s*\(?\s*)["']\./([\w.-]+\.mjs)["']""")


def routes(web):
    assets = {
        "/": ("index.html", "text/html"),
        "/game.css": ("game.css", "text/css"),
        "/play.md": ("play.md", "text/markdown"),
    }
    modules = {"app.mjs", "pixi.min.mjs"}
    for path in web.glob("*.mjs"):
        modules.add(path.name)
        if path.name != "pixi.min.mjs":
            modules.update(LOCAL_MODULE.findall(path.read_text()))
    for name in sorted(modules):
        assets["/" + name] = (name, "text/javascript")
    for name, _ in assets.values():
        path = web / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or empty web asset: {name}")
    return assets
