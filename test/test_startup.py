"""Exercise startup verification without a network or generated artwork."""
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import check_startup


class Startup(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        web = Path(temp.name)
        self.enterContext(patch.object(check_startup, "WEB", web))
        self.health = dict(ready=True, memory_kernel="2.4.0", study=False)
        self.forest = dict(clearings=[], receipt=None, mark=None)
        self.files = {
            "/": ("index.html", "text/html"),
            "/play.md": ("play.md", "text/markdown"),
            "/game.css": ("game.css", "text/css"),
            "/app.mjs": ("app.mjs", "text/javascript"),
            "/pixi.min.mjs": ("pixi.min.mjs", "text/javascript"),
        }
        for name, _ in self.files.values():
            (web / name).write_text(name)
        self.enterContext(patch.object(check_startup, "urlopen", self.fetch))

    def fetch(self, url, timeout):
        route = url.removeprefix("http://forest")
        if route in self.files:
            content, kind = self.files[route]
        else:
            data = {"/healthz": self.health, "/api/forest": self.forest}
            content, kind = json.dumps(data[route]), "application/json"
        response = BytesIO(content.encode())
        response.status = 200
        response.headers = unittest.mock.Mock()
        response.headers.get_content_type.return_value = kind
        return response

    def test_expect_the_right_forest(self):
        with patch("builtins.print"):
            check_startup.check("http://forest", expected_study=False)
            with self.assertRaisesRegex(ValueError, "open-v1"):
                check_startup.check("http://forest", expected_study=True)
            self.health["study"] = True
            check_startup.check("http://forest", expected_study=True)
            with self.assertRaisesRegex(ValueError, "regular game"):
                check_startup.check("http://forest", expected_study=False)
            del self.health["study"]
            with self.assertRaisesRegex(ValueError, "open-v1"):
                check_startup.check("http://forest", expected_study=True)

    def test_guide_matches_the_build(self):
        self.files["/play.md"] = ("old guide", "text/markdown")
        with self.assertRaisesRegex(ValueError, "/play.md"):
            check_startup.check("http://forest")

    def test_an_incomplete_build_cannot_match_itself(self):
        for source in ('import { draw } from "./absent.mjs"', 'import{draw}from"./absent.mjs"', 'import("./absent.mjs")'):
            with self.subTest(source=source):
                (check_startup.WEB / "app.mjs").write_text(source)
                self.files["/app.mjs"] = (source, "text/javascript")
                with self.assertRaisesRegex(ValueError, "absent.mjs"):
                    check_startup.check("http://forest")

    def test_reject_wrong_kernel_worker_and_forest(self):
        for field, value, message in (("memory_kernel", "2.3.0", "2.4.0"), ("ready", False, "not ready")):
            with patch.dict(self.health, {field: value}), self.assertRaisesRegex(ValueError, message):
                check_startup.check("http://forest")
        self.forest.pop("receipt")
        with self.assertRaisesRegex(ValueError, "shared-clearing"):
            check_startup.check("http://forest")
        self.forest = []
        with self.assertRaisesRegex(ValueError, "/api/forest"):
            check_startup.check("http://forest")
