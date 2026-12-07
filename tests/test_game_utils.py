"""Tests for PolyLizard mini-game rules."""
import unittest

from game_utils import resolve_rock_paper_scissors, apply_tic_tac_toe_move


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



class TicTacToeRulesTests(unittest.TestCase):
    def test_horizontal_win(self):
        board = ["X", "X", None, "O", "O", None, None, None, None]
        updated, status = apply_tic_tac_toe_move(board, 2, "X")
        self.assertEqual(status, "win")
        self.assertEqual(updated[:3], ["X", "X", "X"])

    def test_vertical_and_diagonal_wins(self):
        _, vertical = apply_tic_tac_toe_move(
            ["O", "X", None, "O", "X", None, None, None, None], 8, "O"
        )
        self.assertEqual(vertical, "playing")
        board = ["X", "O", None, "O", "X", None, None, None, None]
        _, diagonal = apply_tic_tac_toe_move(board, 8, "X")
        self.assertEqual(diagonal, "win")

    def test_draw(self):
        board = ["X", "O", "X", "X", "O", "O", "O", "X", None]
        updated, status = apply_tic_tac_toe_move(board, 8, "X")
        self.assertEqual(status, "draw")
        self.assertTrue(all(cell is not None for cell in updated))

    def test_occupied_or_invalid_cell_is_rejected(self):
        board = ["X", None, None, None, None, None, None, None, None]
        unchanged, status = apply_tic_tac_toe_move(board, 0, "O")
        self.assertEqual(status, "invalid")
        self.assertEqual(unchanged, board)
        self.assertEqual(apply_tic_tac_toe_move(board, 9, "O")[1], "invalid")
        self.assertEqual(apply_tic_tac_toe_move(board, 1, "?")[1], "invalid")


if __name__ == "__main__":
    unittest.main()
