"""Private wishes for this installation. No game or model dependencies."""
import argparse
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

INBOX = Path(__file__).resolve().parent / "state" / "feedback" / "wishes.sqlite3"
CAPACITY = 1000


def receive(body, inbox=INBOX):
    """A receipt identifies one attempted delivery, even if its reply was lost."""
    if body.keys() != {"text", "receipt"}:
        return 400
    text, receipt = body["text"], body["receipt"]
    if not isinstance(receipt, str) or not re.fullmatch("[0-9a-f]{32}", receipt):
        return 400
    if not isinstance(text, str) or not text.strip() or len(text) > 500:
        return 400
    if re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff]", text):
        return 400

    inbox.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(inbox, timeout=0.25)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS wishes (
            id INTEGER PRIMARY KEY AUTOINCREMENT, receipt TEXT UNIQUE, note TEXT
        )""")
        db.execute("BEGIN IMMEDIATE")
        prior = db.execute("SELECT note FROM wishes WHERE receipt = ?", (receipt,)).fetchone()
        if prior:
            return 200 if prior[0] == text else 409
        if db.execute("SELECT count(*) FROM wishes").fetchone()[0] >= CAPACITY:
            return 503
        db.execute("INSERT INTO wishes (receipt, note) VALUES (?, ?)", (receipt, text))
    return 200


def review(inbox=INBOX):
    """Give the operator a consistent cutoff, excluding later arrivals from cleanup."""
    if not inbox.exists():
        return 0, []
    with closing(sqlite3.connect(inbox.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        last = db.execute("SELECT max(id) FROM wishes").fetchone()[0]
        groups = db.execute("""SELECT count(*), note FROM wishes
                               GROUP BY note ORDER BY count(*) DESC, min(id)""").fetchall()
    return last or 0, groups


def clear_through(last, inbox=INBOX):
    with closing(sqlite3.connect(inbox.as_uri() + "?mode=rw", uri=True)) as db, db:
        return db.execute("DELETE FROM wishes WHERE id <= ?", (last,)).rowcount


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clear-through", type=int, metavar="N", help="delete reviewed wishes through N")
    args = parser.parse_args()
    if args.clear_through is None:
        last, groups = review()
        for count, note in groups:
            print(count, json.dumps(note))
        print(f"Reviewed through {last}" if last else "Inbox empty")
    else:
        print(f"Removed {clear_through(args.clear_through)} wishes")
