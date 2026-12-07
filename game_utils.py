"""Small, deterministic helpers for PolyLizard mini-games."""

RPS_CHOICES = {"rock", "paper", "scissors"}
RPS_BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}


def resolve_rock_paper_scissors(first_choice, second_choice):
    """Return 'tie', 'first', 'second', or None for invalid input."""
    if first_choice not in RPS_CHOICES or second_choice not in RPS_CHOICES:
        return None
    if first_choice == second_choice:
        return "tie"
    if RPS_BEATS[first_choice] == second_choice:
        return "first"
    return "second"



TIC_TAC_TOE_WIN_LINES = (
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
)


def apply_tic_tac_toe_move(board, index, symbol):
    """Return (new_board, status); status is playing, win, draw, or invalid."""
    if symbol not in {"X", "O"} or not isinstance(index, int) or not 0 <= index < 9:
        return list(board), "invalid"
    if len(board) != 9 or board[index] is not None:
        return list(board), "invalid"
    updated = list(board)
    updated[index] = symbol
    if any(all(updated[cell] == symbol for cell in line) for line in TIC_TAC_TOE_WIN_LINES):
        return updated, "win"
    if all(cell is not None for cell in updated):
        return updated, "draw"
    return updated, "playing"
