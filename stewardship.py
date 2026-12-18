"""Offline spell retirement and targeted erasure for one Spark Forest save."""

import argparse
import json
import os
import sys
import uuid
import warnings
from collections import Counter
from copy import deepcopy
from getpass import GetPassWarning, getpass
from pathlib import Path

from world import LICHEN, World, claim_save, map_mark, names, place_name, valid_title


def snapshot(root):
    """Read without opening World, which would automatically recover a journal."""
    places = root / "clearings"
    if not places.is_dir() or places.is_symlink():
        raise ValueError("Select the save directory containing clearings.")
    if (root / "pending.json").exists() or list(root.glob("*.new")) or list(places.glob("*.new")):
        raise ValueError("Unfinished save. Complete recovery and inspect temporary files first.")
    paths = [root / name for name in ("issues.json", "lessons.json", "grammar.json")]
    paths.extend(sorted(places.glob("*.json")))
    if any(p.is_symlink() or (p.exists() and p.stat().st_nlink != 1) for p in paths):
        raise ValueError("Linked save files require manual review.")
    data = {str(p.relative_to(root)): json.loads(p.read_text()) for p in paths if p.is_file()}
    if any(i["status"] in ("open", "building") for i in data.get("issues.json", [])):
        raise ValueError("Unsettled actions. Recover the forest first.")
    return data


def dependencies(rows):
    """Use Kernel resolution, including successor chains and nested calls."""
    if not rows:
        return {}
    from spark import (
        FOREST,
        FORM,
        TEACHER,
        ConstructionStore,
        LocalGrammar,
        expand,
        resolver,
    )

    store = ConstructionStore(LocalGrammar(rows))
    graph = {}
    for row in store.live():
        if row.kind != "taught" or row.unit != "root":
            raise ValueError("Unknown construction type. No changes made.")
        resolve = resolver(store, FOREST, row.provenance[TEACHER])
        _, uses, problems = expand(row.meaning, resolve, root=row.id)
        if problems:
            raise ValueError("Unresolved construction dependency. Review the grammar first.")
        graph[row.id] = (row.provenance[FORM], set(uses))
    if len(graph) != len(rows):
        raise ValueError("Unexpected inactive or duplicate rows in grammar.")
    return graph


def contains(value, match, *, keys=False):
    if isinstance(value, dict):
        return any((keys and match(k)) or contains(v, match, keys=keys) for k, v in value.items())
    if isinstance(value, list):
        return any(contains(v, match, keys=keys) for v in value)
    return isinstance(value, str) and match(value)


def retire(data, match, erase, counts):
    rows = data.get("grammar.json", [])
    graph = dependencies(rows)
    lessons = data.get("lessons.json", [])
    # Concrete examples of a variable construction refer to the entire pattern.
    targets = {r["form"] for r in lessons if match(r["words"])}
    targets.update(form for form, _ in graph.values() if match(form.removesuffix(" at {P}")))
    if erase:
        targets.update(r["form"] for r in lessons if match(r["form"].removesuffix(" at {P}")))
    direct = {key for key, (form, _) in graph.items() if form in targets}
    if not erase and not direct:
        raise ValueError("No matching live spell. Use its taught name.")
    if not erase and len(direct) != 1:
        raise ValueError("Ambiguous spell name. Review the grammar first.")
    # A color slot could otherwise immediately recreate a withdrawn exact spell.
    families = {key for key, (form, _) in graph.items() if form.startswith("{C} ")
                and any(form.replace("{C}", color) in targets for color in LICHEN)}
    dependents = (families | {key for key, (_, uses) in graph.items() if uses & (direct | families)}) - direct
    retired = direct | dependents
    forms = {graph[key][0] for key in retired}
    counts["direct spells"] = len(direct)
    counts["dependent spells"] = len(dependents)
    if retired:
        data["grammar.json"] = [r for r in rows if r["id"] not in retired]

    removed = set()
    for r in lessons:
        if erase and r["form"] in targets:
            removed.add(r["revision"])
        elif r["form"] in forms:
            r["retired"] = True
    if removed:
        counts["erased lesson editions"] = len(removed)
        data["lessons.json"] = [r for r in lessons if r["revision"] not in removed]
        for r in data["lessons.json"]:
            if r.get("previous") in removed:
                r["previous"] = None
            r["woven_from"] = [key for key in r["woven_from"] if key not in removed]

    for turn in data.get("issues.json", []):
        phrases = [turn.get("phrase"), *turn.get("inside", []), *turn.get("alongside", [])]
        references = {p["form"] for p in phrases if p}
        sensitive = erase and (
            references & targets or any(match(f.removesuffix(" at {P}")) for f in references)
        )
        if sensitive or references & forms or retired.intersection(turn.get("used", [])):
            turn.update(retired=True, spoken=None)
            if sensitive:
                turn.update(phrase=None, inside=[], alongside=[], used=[])
            counts["historical turns detached"] += 1
    return {i: graph[r["id"]][0] for i, r in enumerate(rows, 1) if r["id"] in dependents}


def redact(data, match, counts):
    """Only rewrite player text and place references. Fail closed on structural matches."""
    replacements = {}
    marks = {}

    def alias(name):
        key = name.casefold()
        if key not in replacements:
            replacements[key] = "Grove " + uuid.uuid4().hex[:12]
        return replacements[key]

    places = [v for k, v in data.items() if k.startswith("clearings/")]
    destinations = {}
    for c in places:
        if "ref" not in c or "title" not in c:
            raise ValueError("Legacy clearing. Migrate it before erasing.")
        for name in names(c):
            if match(name):
                destinations[name.casefold()] = alias(c["title"]) if match(c["title"]) else c["title"]
        old = map_mark(c)
        if match(c["ref"]):
            c["ref"] = alias(c["ref"])
            marks[old] = map_mark(c)
        if "aliases" in c:
            c["aliases"] = [a for a in c["aliases"] if not match(a)]

    # Resolve directions against the original names, including snapshots that undo can restore.
    # Earlier forests may have unrelated settlements with the same names.
    def redirect(record):
        sign = record.get("sign") or {}
        if "to" in sign and (target := destinations.get(place_name(sign["to"]).casefold())):
            sign["to"] = target

    for c in places:
        redirect(c)
    for turn in reversed(data.get("issues.json", [])):
        if turn.get("regrown"):
            break
        for record in (turn.get("hearth_before", {}), turn.get("hearth_after", {}), *turn.get("steps", [])):
            redirect(record)

    def clean(value, key="", parent=None):
        if isinstance(value, list):
            return [clean(v, key, parent) for v in value]
        if isinstance(value, dict):
            return {k: clean(v, k, value) for k, v in value.items()}
        if not isinstance(value, str):
            return value
        if key == "mark" and value in marks:
            return marks[value]
        if not match(value):
            return value
        if key == "source" and not ("resource" in parent or parent.get("tool") == "supply"):
            return value
        if key == "place" and "tool" in parent:
            return value
        if key in ("title", "origin", "to", "teacher", "confirmed_by", "by", "place", "ref", "source"):
            return alias(value)
        if key in ("text", "said", "line", "performed", "spoken", "words", "owner"):
            return "[removed]"
        return value

    for key in data:
        data[key] = clean(data[key])
    for turn in data.get("issues.json", []):
        if contains(turn.get("segments"), match):
            turn.pop("segments")
        if turn.get("spoken") == "[removed]":
            turn["spoken"] = None
        if "[removed]" in (turn.get("performed") or []):
            turn["performed"] = []
            turn["retired"] = True
    counts["replacement place names"] = len(replacements)
    places = [v for k, v in data.items() if k.startswith("clearings/")]
    labels = [valid_title(n).casefold() for c in places for n in names(c)]
    if len(labels) != len(set(labels)) or len({c["ref"].casefold() for c in places}) != len(places):
        raise ValueError("Conflicting clearing names. No changes made.")
    remaining = [k for k, v in data.items() if contains(v, match)]
    if remaining:
        raise ValueError(
            "Match remains in a protected field. No changes made. Review " + ", ".join(remaining)
        )


def prepare(before, action, text, *, preview=None):
    needle = place_name(text)
    if not needle or len(needle) > 200 or action not in ("forget", "erase"):
        raise ValueError("Choose a spell name or specific wording of up to 200 characters.")
    erase = action == "erase"
    folded = needle.casefold()

    def match(value):
        normalized = place_name(value).casefold()
        return folded in normalized if erase else normalized == folded

    data = deepcopy(before)
    counts = Counter()
    dependents = retire(data, match, erase, counts)
    if erase:
        redact(data, match, counts)
    dependencies(data.get("grammar.json", []))
    for key, value in data.items():
        if value == before[key]:
            continue
        if isinstance(value, list):
            counts[key] = len(changed_rows(key, before[key], value))
        else:
            counts["clearing files"] += 1
    if preview is not None:
        for index, form in dependents.items():
            name = form.removesuffix(" at {P}")
            label = "[withheld]" if folded in place_name(name).casefold() else json.dumps(name)
            preview(f"Dependent spell in grammar.json row {index}: {label}")
    return data, counts, match


def changed_rows(key, before, after):
    # Report original one-based positions without printing private wording.
    field = {"grammar.json": "id", "lessons.json": "revision"}.get(key)
    if not field:
        return [i for i, (a, b) in enumerate(zip(before, after, strict=True), 1) if a != b]
    remaining = {row[field]: row for row in after}
    return [i for i, row in enumerate(before, 1) if remaining.get(row[field]) != row]


def other_copies(root, before, match, extra):
    """Flag additional files for private review. Never edit or follow links."""
    known = {root / k for k in before}
    paths = [root, *extra]
    if root.name == "local":
        state = root.parent
        if state.name == "open-v1":
            paths.append(state)
            state = state.parent
        paths.extend(p for p in (state / "moderation", state / "feedback", state / "backups") if p.exists())
    seen = set()
    while paths:
        p = paths.pop()
        if p in seen or p in known:
            continue
        seen.add(p)
        try:
            if p.is_symlink() or not p.exists():
                yield p, "manual review"
            elif p.is_dir():
                paths.extend(p.iterdir())
            elif p.is_file() and p.suffix.lower() in (
                ".json",
                ".jsonl",
                ".ndjson",
                ".md",
                ".txt",
                ".csv",
                ".log",
            ):
                with p.open(encoding="utf-8") as stream:
                    for line in stream:
                        if match(line):
                            yield p, "possible match"
                            break
                        if "\\" in line:
                            try:
                                if contains(json.loads(line), match, keys=True):
                                    yield p, "possible match"
                                    break
                            except ValueError:
                                yield p, "manual review"
                                break
            else:
                yield p, "manual review"
        except (OSError, UnicodeError, RecursionError):
            yield p, "manual review"


def commit(root, before, after):
    """Use the same recoverable multi-file journal as ordinary turns."""
    if snapshot(root) != before:
        raise ValueError("Save changed after review. Start again.")
    world = World(root)
    with world.batch():
        for key, value in after.items():
            if before[key] != value:
                world.put(root / key, value)
    if snapshot(root) != after:
        raise RuntimeError("Verification failed. Keep this forest offline.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("forget", "erase"))
    parser.add_argument("save", type=Path, help="Offline directory containing clearings/")
    parser.add_argument("--apply", action="store_true", help="Ask for confirmation after preview")
    parser.add_argument(
        "--check-copies",
        type=Path,
        action="append",
        default=[],
        help="Also inspect this file or directory during erase (repeatable, read-only)",
    )
    args = parser.parse_args()
    if args.check_copies and args.action != "erase":
        parser.error("--check-copies requires erase")
    if not sys.stdin.isatty() or not sys.stderr.isatty():
        parser.error("Use a private interactive terminal")
    root = args.save.resolve(strict=True)
    lock = claim_save(root)
    try:
        before = snapshot(root)
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            try:
                text = getpass(
                    "Exact spell name: "
                    if args.action == "forget"
                    else "Text to erase (including partial matches): "
                )
            except GetPassWarning:
                parser.error("Cannot hide input in this terminal")
        after, counts, match = prepare(before, args.action, text, preview=print)
        print("Save:", "[path withheld]" if match(str(root)) else json.dumps(str(root)))
        for label, count in counts.items():
            print(label, count)
            if label in before:
                print("  Original rows", *changed_rows(label, before[label], after[label]))
        if args.action == "erase":
            print("Only the selected save is covered. Review other copies separately.")
            for path, reason in other_copies(root, before, match, [p.absolute() for p in args.check_copies]):
                print(reason, "[path withheld]" if match(str(path)) else json.dumps(str(path)))
        if before == after:
            print("No changes.")
            return
        if (
            not args.apply
            or input("Type " + args.action.upper() + " to apply this preview: ") != args.action.upper()
        ):
            print("Preview only. Nothing changed.")
            return
        commit(root, before, after)
        print("Saved and verified.")
    finally:
        os.close(lock)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError) as error:
        raise SystemExit(str(error)) from None
