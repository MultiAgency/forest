"""Historical dialogue rules for offline replay only."""
import runpy
import sys
from contextlib import contextmanager
from unittest.mock import patch

import game
from language import clarification, split


@contextmanager
def original_dialogue():
    with patch.object(game, "ordinary_action", return_value=None), \
            patch.object(game, "clarification", return_value=None):
        yield


def recorded_clarification(text, lost, preceding=0):
    # The improved 14 and 15 blocks clarified every explicit three-part list.
    if len(split(text.lower().strip(" .!?"))) > 2:
        return "I lost the thread. What shall we do first?"
    return clarification(text, lost)


if __name__ == "__main__":
    sys.argv.pop(0)
    if sys.argv[0] == "--improved":
        sys.argv.pop(0)
        rules = patch.object(game, "clarification", recorded_clarification)
    else:
        rules = original_dialogue()
    with rules:
        runpy.run_path(sys.argv[0], run_name="__main__")
