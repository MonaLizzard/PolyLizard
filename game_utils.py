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
