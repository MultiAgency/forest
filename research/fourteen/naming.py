"""Audit both blocks from cached moves. Only publish decision numbers, never private text."""
import json
from collections import defaultdict
from pathlib import Path

from language import bare_name, command
from research.fourteen.replay import replay
from research.twelve.run import allowed


def classify(obs, answer):
    tags = []
    if obs["look"].get("sequence") and "invent" in allowed(obs):
        tags.append("sequence_available")
    if obs["response"].get("reply") in (
        "I lost the thread. What shall we do first?",
        "I’m not sure how to do that. Can you say it another way?",
    ):
        tags.append("after_clarification")
    if obs["response"].get("ask"):
        tags.append("asked_to_teach")
    if not answer:
        return tags
    op = answer["move"]
    if op == "invent":
        tags.append("name_sequence" if answer.get("sequence") else "invent")
    if op == "say":
        text = answer["text"]
        intent = command(text)
        if intent and intent.kind in ("spell", "define"):
            tags.append("name_recent" if intent.kind == "spell" else "define")
        elif bare_name(text):
            tags.append("single_word")
    return tags


def audit(block):
    directory = Path("state/fourteen-" + block)
    flags = defaultdict(lambda: defaultdict(list))

    def observe(item, answer):
        key, number = item["id"].rsplit("-", 1)
        for tag in classify(item["obs"], answer):
            flags[key][tag].append(int(number))

    replay(directory, revised=block == "revised", improved=block == "improved", observe=observe)
    return flags


if __name__ == "__main__":
    observed = {block: audit(block) for block in ("revised", "improved")}
    print(json.dumps(observed, sort_keys=True))
