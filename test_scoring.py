import unittest
from scoring import next_score


class ScoreTest(unittest.TestCase):
    def test_accumulation_and_recovery(self):
        self.assertEqual(next_score(19, True, True), 20)
        self.assertEqual(next_score(20, True, False), 19)
        self.assertEqual(next_score(0, False, True), 0)
