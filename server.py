"""HTTP interface for Spark Forest."""
import gzip, json, os, signal, sqlite3
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import feedback
import game
import moderation
from web_assets import routes
from world import World, claim_save
from kernel_runtime import KERNEL_VERSION

ROOT = Path(__file__).parent
WEB = ROOT / "web"
ASSETS = routes(WEB)
# Compress each module once per build, outside the single-threaded request loop.
# A rebuilt file is compressed again. The list of files is read once, so a build
# that renames a shared chunk needs a restart: ./run.sh builds and restarts.
COMPRESSED = {}


def module(name):
    path = WEB / name
    stamp = path.stat().st_mtime_ns
    if COMPRESSED.get(name, (None,))[0] != stamp:
        COMPRESSED[name] = stamp, gzip.compress(path.read_bytes(), compresslevel=6)
    return COMPRESSED[name][1]


for _name, _kind in ASSETS.values():
    if _kind == "text/javascript": module(_name)
STATE = ROOT / "state" / "local"
STUDY = os.getenv("SPARK_STUDY") == "1"
if STUDY:
    import residents
    if os.getenv("RAILWAY_ENVIRONMENT_ID") and os.getenv("RAILWAY_VOLUME_MOUNT_PATH") != str(ROOT / "state"):
        raise RuntimeError("The field study requires local storage mounted at /forest/state")
    STATE = residents.SAVE
STATE.mkdir(parents=True, exist_ok=True)
SAVE_LOCK = claim_save(STATE)  # Held for the server process lifetime.
WORLD = World(STATE)
game.start(WORLD)

if STUDY:
    from threading import Thread
    population = Thread(target=residents.run, name="residents", daemon=True)

MOVES = {"enter", "say", "command", "undo", "teach", "cancel", "book", "listen", "name", "preview", "invent", "confirm"}


def ready():
    """A listening socket and an index page alone can't start a playable game."""
    if STUDY and not population.is_alive(): return False
    if not game.WORKER.is_alive():
        return False
    try:
        return all((WEB / name).stat().st_size for name, _ in ASSETS.values())
    except OSError:
        return False


class ForestServer(HTTPServer):
    request_queue_size = 128

    def handle_error(self, request, client_address):
        # HTTPServer's default error report includes the visitor's address.
        game.log_failure()


class Handler(BaseHTTPRequestHandler):
    timeout = 5  # one request at a time, so a silent caller can't hold up the rest

    withdrawn = None

    def check_visibility(self):
        try:
            self.withdrawn = moderation.load()
        except (sqlite3.Error, OSError):
            self.reply(503, {"reply": "The forest is temporarily unavailable."})
            return False
        return True

    def reply(self, code, body, kind="application/json", *, compressed=False):
        if self.withdrawn and kind == "application/json":
            body = moderation.public(self.withdrawn, body)
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(data)))
        if kind.startswith("text/html"):
            self.send_header("Permissions-Policy", "geolocation=()")
            self.send_header("Referrer-Policy", "no-referrer")
        elif kind == "application/json":
            self.send_header("Cache-Control", "no-store")
        if compressed:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        if WORLD.failed: return self.reply(503, {"reply": "The forest needs to restart."})
        url = urlparse(self.path)
        if url.path == "/healthz":
            ok = ready()
            return self.reply(200 if ok else 503, {"ready": ok, "memory_kernel": KERNEL_VERSION, "study": STUDY})
        if url.path in ASSETS:
            filename, mime = ASSETS[url.path]
            if mime == "text/javascript" and "gzip" in self.headers.get("Accept-Encoding", "").replace(",", " ").split():
                return self.reply(200, module(filename), mime + "; charset=utf-8", compressed=True)
            return self.reply(200, (WEB / filename).read_bytes(), mime + "; charset=utf-8")
        if not self.check_visibility(): return
        query = parse_qs(url.query)
        mark = query.get("at", [""])[0]
        find = query.get("find", [""])[0]
        if self.withdrawn and moderation.blocked(self.withdrawn, find):
            find = ""
        def number(key):
            value = query.get(key, [""])[0]
            return int(value) if value.isdecimal() and len(value) < 20 else 0
        if url.path == "/api/forest":
            return self.reply(200, game.forest(mark=mark, since=number("since"), issue=number("issue"),
                                               after=number("after") if "after" in query else None,
                                               known=query.get("known", [""])[0].split("."), find=find,
                                               focus=query.get("focus", [""])[0]))
        if url.path == "/api/look": return self.reply(200, game.look(mark=mark, find=find, issue=number("issue")))
        self.reply(404, {"reply": "not found"})

    def do_POST(self):
        wish = self.path == "/api/feedback"
        if wish:
            if self.headers.get_content_type() != "application/json":
                return self.reply(415, {"received": False})
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                return self.reply(403, {"received": False})
        elif WORLD.failed:
            return self.reply(503, {"reply": "The forest needs to restart."})
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 4000: raise ValueError()
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict): raise ValueError()
        except (ValueError, RecursionError):
            return self.reply(400, {"received": False} if wish else {"reply": "I didn't catch that."})
        if wish:
            try:
                code = feedback.receive(body)
            except (OSError, sqlite3.Error):
                game.log_failure()
                code = 503
            return self.reply(code, {"received": code == 200})
        if not self.check_visibility(): return
        if self.withdrawn and moderation.refused(self.withdrawn, body):
            return self.reply(200, {"failed": True, "reply": "Those words have been withdrawn."})
        action = self.path.removeprefix("/api/")
        if action not in MOVES: return self.reply(404, {"reply": "Open a clearing by name."})
        try:
            if action == "enter":
                answer = game.enter(str(body.get("text", "")), create=body.get("create") is True)
            elif not (ref := game.at(body.get("at"))):
                answer = {"failed": True, "reply": "Find the clearing again before continuing."}
            elif action != "book" and (over := WORLD.over()):
                answer = {"reply": game.lost(over)["line"], "over": True}
            else:
                answer = game.Dialogue(ref, agent=body.get("agent") is True).respond(action, body)
        except Exception:
            game.log_failure()
            return self.reply(500, {"reply": "Something went wrong at my end. Try again."})
        # A question, preview or unconfirmed definition belongs only to this tab.
        self.reply(200, answer)

    def log_message(self, *_): pass


def serve(handler=Handler):
    """Stop the separate grammar engine when the HTTP process is terminated."""
    def terminate(*_):
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, terminate)
    try:
        with ForestServer(("0.0.0.0", int(os.environ.get("PORT", "8787"))), handler) as server:
            print(f"Spark Forest listening on {server.server_port}", flush=True)
            if STUDY: population.start()
            server.serve_forever()
    finally:
        game.stop()


if __name__ == "__main__":
    serve()
