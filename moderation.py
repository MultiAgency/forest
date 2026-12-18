"""Reversible public withdrawal. Only an installation operator can change the list."""
import argparse
import re
import sqlite3
import unicodedata
from contextlib import closing
from getpass import getpass
from pathlib import Path

DB = Path(__file__).resolve().parent / "state" / "moderation" / "withdrawals.sqlite3"


def update(action, text, path=DB):
    words = " ".join(unicodedata.normalize("NFC", text).split())
    if action not in ("hide", "restore") or not 1 <= len(words) <= 200:
        raise ValueError("Use 1–200 characters of reported wording.")
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS hidden (key TEXT PRIMARY KEY, words TEXT)")
        if action == "hide":
            result = db.execute("INSERT OR IGNORE INTO hidden VALUES (?, ?)", (words.lower(), words))
        else:
            result = db.execute("DELETE FROM hidden WHERE key = ?", (words.lower(),))
        return bool(result.rowcount)


def load(path=DB):
    """Take one snapshot per request. Never modify the grammar, history or save."""
    if not path.exists():
        return None
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        terms = [row[0] for row in db.execute("SELECT words FROM hidden ORDER BY length(words) DESC")]
    if terms:
        phrases = [r"\s+".join(map(re.escape, term.split())) for term in terms]
        return re.compile(r"(?<!\w)(?:" + "|".join(phrases) + r")(?!\w)", re.I)


def blocked(pattern, value):
    return isinstance(value, str) and pattern.search(unicodedata.normalize("NFC", value)) is not None


def refused(pattern, body):
    # Include suspended lessons opened before the operator intervened.
    question = body.get("question")
    return any(blocked(pattern, data.get(key))
               for data in (body, question) if isinstance(data, dict)
               for key in ("text", "sequence", "definition", "words", "request", "about"))


def public(pattern, value, field=None):
    """Project public game JSON. Drop interactive references instead of offering a redacted spell."""
    if isinstance(value, dict):
        if field == "sprigs":  # Spell names are also keys in the Chronicle.
            return {k: v for k, v in value.items() if not blocked(pattern, k)}
        if field in ("sign", "memory", "arrival_memory") and any(blocked(pattern, v) for v in value.values()):
            return None
        return {k: public(pattern, v, k) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        if field == "echoes":
            value = [row[:2] if len(row) > 2 and blocked(pattern, row[2]) else row for row in value]
        if field in ("words", "phrases", "familiar", "aliases", "woven", "ideas", "asks", "parts"):
            value = [v for v in value if not blocked(pattern, v.get("words") if isinstance(v, dict) else v)]
        return [public(pattern, v) for v in value]
    if not isinstance(value, str) or field in ("mark", "proposal", "reading", "undo", "status", "outcome"):
        return value
    if field in ("sequence", "spell", "words", "spoken", "origin") and blocked(pattern, value):
        return None
    return pattern.sub("[withdrawn]", unicodedata.normalize("NFC", value))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("hide", "restore"))
    args = parser.parse_args()
    try:
        changed = update(args.action, getpass("Exact wording (hidden): "))
    except ValueError as problem:
        parser.error(str(problem))
    print("Updated public visibility." if changed else "No change.")
