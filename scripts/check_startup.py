"""Compare a running game with this build without entering or changing a clearing."""
import argparse
import json
import sys
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from web_assets import routes

WEB = ROOT / "web"


def check(base, *, expected_study=None):
    def fetch(route, kind):
        try:
            response = urlopen(base.rstrip("/") + route, timeout=10)
        except URLError as error:
            raise ValueError(f"{route} {error}") from error
        with response:
            if response.status != 200 or response.headers.get_content_type() != kind:
                raise ValueError(f"{route} expected {kind}, got {response.status} {response.headers.get_content_type()}")
            return response.read()

    def object_at(route):
        value = json.loads(fetch(route, "application/json"))
        if not isinstance(value, dict):
            raise ValueError(f"{route} expected a JSON object")
        return value

    assets = routes(WEB)
    for route, (name, kind) in assets.items():
        content = fetch(route, kind)
        if not content or content != (WEB / name).read_bytes():
            raise ValueError(f"{route} is empty or differs from this build")
    health = object_at("/healthz")
    if health.get("memory_kernel") != "2.4.0":
        raise ValueError(f"Expected Memory Kernel 2.4.0. Server reported {health.get('memory_kernel', 'no version')}.")
    if health.get("ready") is not True:
        raise ValueError("Game is not ready")
    if expected_study is not None and health.get("study") is not expected_study:
        expected = "open-v1 field study" if expected_study else "regular game"
        raise ValueError(f"Expected {expected}, got study={health.get('study')!r}")
    forest = object_at("/api/forest")
    if not isinstance(forest.get("clearings"), list) or "receipt" not in forest or "mark" not in forest:
        raise ValueError("Expected the shared-clearing API. Check the running server version.")
    print(f"Ready: {len(assets)} assets match, worker and forest available with Memory Kernel {health['memory_kernel']}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("--mode", choices=("regular", "study"), help="Check which forest is running.")
    args = parser.parse_args()
    try:
        check(args.base, expected_study=None if not args.mode else args.mode == "study")
    except (OSError, ValueError) as error:
        sys.exit(f"Startup check failed: {error}")
