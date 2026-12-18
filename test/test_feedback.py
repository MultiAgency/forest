"""Wishes use disposable private storage, independent of any forest."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import feedback


class Wishes(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        self.inbox = Path(root) / "feedback" / "wishes.sqlite3"
        self.note = {"receipt": "a" * 32, "text": "I lost my way.\n🌲"}

    def test_invalid_notes_never_touch_disk(self):
        for value in ("  ", 1, [], "a" * 501, "\ud800", "x\x00"):
            self.assertEqual(feedback.receive(self.note | {"text": value}, self.inbox), 400)
        for change in ({"at": "Fern"}, {"receipt": None}, {"receipt": "bad"}):
            self.assertEqual(feedback.receive(self.note | change, self.inbox), 400)
        self.assertEqual(feedback.review(self.inbox), (0, []))
        self.assertFalse(self.inbox.parent.exists())

    def test_retry_after_lost_reply_only_counts_once_even_when_full(self):
        with patch.object(feedback, "CAPACITY", 1):
            self.assertEqual(feedback.receive(self.note, self.inbox), 200)
            self.assertEqual(feedback.receive(self.note, self.inbox), 200)
            self.assertEqual(feedback.receive(self.note | {"text": "changed"}, self.inbox), 409)
            self.assertEqual(feedback.receive(self.note | {"receipt": "b" * 32}, self.inbox), 503)
        self.assertEqual(feedback.review(self.inbox), (1, [(1, self.note["text"])]))

    def test_group_repeats_and_keep_new_arrivals_during_review(self):
        feedback.receive(self.note, self.inbox)
        feedback.receive(self.note | {"receipt": "b" * 32}, self.inbox)
        cutoff, groups = feedback.review(self.inbox)
        self.assertEqual(groups, [(2, self.note["text"])])
        feedback.receive(self.note | {"receipt": "c" * 32}, self.inbox)
        self.assertEqual(feedback.clear_through(cutoff, self.inbox), 2)
        self.assertEqual(feedback.review(self.inbox), (3, [(1, self.note["text"])]))
