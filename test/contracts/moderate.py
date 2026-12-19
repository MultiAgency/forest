"""Project recorded replies through the real moderation, one withdrawn term at a time.

Reads a corpus of {endpoint, status, body} on stdin and writes, for each reply,
every distinct projection that differs from the original, with a count of the
terms that produce it. A term is any whole text in the reply, or any word of one.
The contract test decodes each projection. Nothing here leaves the process but
shapes the test already holds.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import moderation


def texts(value):
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from texts(inner)
    elif isinstance(value, list):
        for inner in value: yield from texts(inner)
    elif isinstance(value, str):
        yield value


def terms(body):
    found = set()
    for text in texts(body):
        words = " ".join(unicodedata.normalize("NFC", text).split())
        if 1 <= len(words) <= 200: found.add(words.lower())
        found.update(word.lower() for word in re.findall(r"\w[\w’'-]*\w|\w", words))
    return sorted(found)


def pattern(term):
    # The same pattern moderation.load builds from its table.
    return re.compile(r"(?<!\w)(?:" + r"\s+".join(map(re.escape, term.split())) + r")(?!\w)", re.I)


out = []
for index, heard in enumerate(json.load(sys.stdin)):
    seen = {}
    original = json.dumps(heard["body"], sort_keys=True)
    for term in terms(heard["body"]):
        projected = moderation.public(pattern(term), heard["body"])
        key = json.dumps(projected, sort_keys=True)
        if key != original:
            seen.setdefault(key, {"body": projected, "terms": 0, "example": term})["terms"] += 1
    out.append({"index": index, "endpoint": heard["endpoint"], "projections": list(seen.values())})
json.dump(out, sys.stdout)
