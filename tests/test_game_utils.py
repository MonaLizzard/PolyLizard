"""Tests for PolyLizard mini-game rules."""
import unittest

from game_utils import resolve_rock_paper_scissors


class RockPaperScissorsTests(unittest.TestCase):
    def test_ties(self):
        for choice in ("rock", "paper", "scissors"):
            self.assertEqual(resolve_rock_paper_scissors(choice, choice), "tie")

    def test_each_choice_beats_expected_choice(self):
        self.assertEqual(resolve_rock_paper_scissors("rock", "scissors"), "first")
        self.assertEqual(resolve_rock_paper_scissors("paper", "rock"), "first")
        self.assertEqual(resolve_rock_paper_scissors("scissors", "paper"), "first")

    def test_second_player_can_win(self):
        self.assertEqual(resolve_rock_paper_scissors("scissors", "rock"), "second")

    def test_invalid_choices_are_rejected(self):
        self.assertIsNone(resolve_rock_paper_scissors("lizard", "rock"))
        self.assertIsNone(resolve_rock_paper_scissors("rock", None))


if __name__ == "__main__":
    unittest.main()
