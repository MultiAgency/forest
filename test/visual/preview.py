"""Serve the visual study on its own or alongside a separate playable forest."""
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WEB = ROOT / "web"
FILES = {"/study.mjs": HERE / "study.mjs", "/study.css": HERE / "study.css"}


def study_page():
    html = (WEB / "index.html").read_text()
    if html.count('src="/app.mjs"') != 1:
        raise ValueError("Expected one game startup script in web/index.html")
    html = html.replace('src="/app.mjs"', 'src="/study.mjs"')
    return html.replace("</head>", '<link rel="stylesheet" href="/study.css"></head>').encode()


class StudyRoutes:
    def do_GET(self):
        path = self.path.partition("?")[0]
        if path == "/study" or (path == "/" and self.standalone):
            body, kind = study_page(), "text/html; charset=utf-8"
        elif path in FILES:
            body = FILES[path].read_bytes()
            kind = "text/css" if path.endswith(".css") else "text/javascript"
        elif self.standalone:
            return self.send_error(404)
        else:
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__" and sys.argv[1:] == ["play"]:
    sys.path.insert(0, str(ROOT))
    from server import Handler, serve

    class Preview(StudyRoutes, Handler):
        standalone = False

    try:
        serve(Preview)
    except KeyboardInterrupt:
        pass
elif __name__ == "__main__":
    # Serve only the web modules and styles. Never start the keeper or open a save.
    FILES["/game.css"] = WEB / "game.css"
    FILES.update({"/" + path.name: path for path in WEB.glob("*.mjs")})

    class Study(StudyRoutes, BaseHTTPRequestHandler):
        standalone = True

    port = int(os.getenv("PREVIEW_PORT", "8797"))
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Study)
    except OSError as error:
        sys.exit(f"Cannot start the study on port {port} ({error.strerror}). "
                 "Set PREVIEW_PORT to a free port and try again.")
    with server:
        print(f"Spark Forest study on http://127.0.0.1:{server.server_port}/study", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
