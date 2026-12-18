"""Run a study worker in an offline forest, one observation per submitted move."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def output_dir(study):
    """Mirror a study's relative path under ignored, local state."""
    directory = ROOT / "state" / study.relative_to(ROOT)
    directory.mkdir(parents=True, exist_ok=True)
    return directory


@contextmanager
def worker(script, *arguments):
    command = [
        "docker", "run", "--rm", "--init", "-i", "--network", "none",
        "--platform", "linux/amd64", "-v", f"{ROOT}:/forest:ro",
        "-w", "/forest", "-e", "PYTHONPATH=/forest",
        os.environ.get("SPARK_TEST_IMAGE", "spark-forest:2.4.0"), "python", "-Bu", script, *arguments,
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
        def read():
            line = child.stdout.readline()
            if not line:
                raise RuntimeError(f"{script} stopped before returning an observation")
            return json.loads(line)

        def submit(move):
            print(json.dumps(move), file=child.stdin, flush=True)
            return read()

        try:
            yield read(), submit
        finally:
            child.stdin.close()
            try:
                code = child.wait(timeout=60)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
                raise
        if code:
            raise RuntimeError(f"{script} exited with status {code}")


def reserve(directory, name):
    """Count an attempt before calling the provider, including failures and retries."""
    (directory / f"{name}.call").touch(exist_ok=False)
