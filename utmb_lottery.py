"""
UTMB Lottery Probability Calculator

Computes the probability of being drawn in the UTMB lottery given:
- A fixed number of applicants
- A fixed number of available bibs
- An average number of stones per applicant
- The applicant's number of stones

The lottery mechanism:
- Each applicant puts N stones in a bag (N = their stone count)
- A stone is drawn randomly, and the corresponding applicant gets a bib
- All remaining stones of that applicant are removed from the bag
- Repeat until all bibs are distributed
"""

import random
from typing import Callable

# Constants
N_APPLICANTS = 8900
N_BIBS = 2300
AVG_STONES_PER_APPLICANT = 6.4


def compute_probability_analytical(
    n_stones: int,
    n_applicants: int = N_APPLICANTS,
    n_bibs: int = N_BIBS,
    avg_stones: float = AVG_STONES_PER_APPLICANT,
) -> float:
    """
    Compute the probability of being drawn using an analytical approximation.

    This assumes that on average, each drawn applicant removes avg_stones from the bag.
    The probability of NOT being drawn at step k is approximately:
        (total_stones_remaining - n_stones) / total_stones_remaining

    Where total_stones_remaining ≈ (n_applicants - k) * avg_stones

    Args:
        n_stones: Number of stones the applicant has
        n_applicants: Total number of applicants
        n_bibs: Number of bibs to distribute
        avg_stones: Average stones per applicant

    Returns:
        Probability of being drawn (between 0 and 1)
    """
    prob_not_drawn = 1.0

    for k in range(n_bibs):
        remaining_applicants = n_applicants - k
        total_stones_remaining = remaining_applicants * avg_stones

        if total_stones_remaining <= n_stones:
            # Edge case: we'd be guaranteed to be drawn
            return 1.0

        prob_not_drawn_this_round = (total_stones_remaining - n_stones) / total_stones_remaining
        prob_not_drawn *= prob_not_drawn_this_round

    return 1.0 - prob_not_drawn


def compute_probability_simulation(
    n_stones: int,
    n_applicants: int = N_APPLICANTS,
    n_bibs: int = N_BIBS,
    avg_stones: float = AVG_STONES_PER_APPLICANT,
    n_simulations: int = 10,
    stone_distribution: Callable[[int, float], list[int]] | None = None,
    verbose: bool = False,
) -> float:
    """
    Compute the probability of being drawn using Monte Carlo simulation.

    Args:
        n_stones: Number of stones the applicant has
        n_applicants: Total number of applicants
        n_bibs: Number of bibs to distribute
        avg_stones: Average stones per applicant
        n_simulations: Number of simulations to run
        stone_distribution: Optional function to generate stone counts for other applicants.
                           Takes (n_applicants, avg_stones) and returns list of stone counts.
                           Defaults to uniform distribution adjusted to match average.
        verbose: If True, print progress logs

    Returns:
        Probability of being drawn (between 0 and 1)
    """
    if stone_distribution is None:
        stone_distribution = _default_stone_distribution

    drawn_count = 0

    for sim_idx in range(n_simulations):
        if verbose:
            print(f"    [Sim {sim_idx + 1}/{n_simulations}] Starting...")
        if _simulate_single_lottery(n_stones, n_applicants, n_bibs, avg_stones, stone_distribution, verbose):
            drawn_count += 1
            if verbose:
                print(f"    [Sim {sim_idx + 1}/{n_simulations}] DRAWN!")
        elif verbose:
            print(f"    [Sim {sim_idx + 1}/{n_simulations}] Not drawn")

    return drawn_count / n_simulations


def _default_stone_distribution(n_applicants: int, avg_stones: float) -> list[int]:
    """
    Generate a distribution of stones for applicants.

    Uses a simple approach: stones range from 1 to 2*avg-1, uniformly distributed.
    This gives an average of avg stones.
    """
    min_stones = 1
    max_stones = int(2 * avg_stones - 1)
    return [random.randint(min_stones, max_stones) for _ in range(n_applicants)]


def _simulate_single_lottery(
    my_stones: int,
    n_applicants: int,
    n_bibs: int,
    avg_stones: float,
    stone_distribution: Callable[[int, float], list[int]],
    verbose: bool = False,
) -> bool:
    """
    Simulate a single lottery and return whether we were drawn.

    Uses weighted random selection instead of building a full bag for efficiency.

    Args:
        my_stones: Our number of stones
        n_applicants: Total number of applicants
        n_bibs: Number of bibs to distribute
        avg_stones: Average stones per applicant
        stone_distribution: Function to generate stone counts
        verbose: If True, print debug logs

    Returns:
        True if we were drawn, False otherwise
    """
    # Generate stones for all OTHER applicants (we are applicant 0)
    other_stones = stone_distribution(n_applicants - 1, avg_stones)

    # All applicants' stones: us first, then others
    # Use a dict for O(1) removal: {applicant_idx: stone_count}
    applicant_stones: dict[int, int] = {0: my_stones}
    for idx, stones in enumerate(other_stones, start=1):
        applicant_stones[idx] = stones

    total_stones = sum(applicant_stones.values())

    if verbose:
        print(f"      Total stones in bag: {total_stones}")

    for draw_num in range(n_bibs):
        if not applicant_stones:
            break

        # Weighted random selection
        pick = random.randint(1, total_stones)
        cumulative = 0
        drawn_applicant = -1

        for applicant_idx, stones in applicant_stones.items():
            cumulative += stones
            if pick <= cumulative:
                drawn_applicant = applicant_idx
                break

        # Check if it's us
        if drawn_applicant == 0:
            return True

        # Remove the drawn applicant and update total
        removed_stones = applicant_stones.pop(drawn_applicant)
        total_stones -= removed_stones

    return False


def print_probability_table(
    max_stones: int = 15,
    n_applicants: int = N_APPLICANTS,
    n_bibs: int = N_BIBS,
    avg_stones: float = AVG_STONES_PER_APPLICANT,
    run_simulation: bool = False,
    n_simulations: int = 5000,
) -> None:
    """Print a table of probabilities for different stone counts."""
    print(f"\nUTMB Lottery Probability Calculator")
    print(f"=" * 50)
    print(f"Parameters:")
    print(f"  - Applicants: {n_applicants:,}")
    print(f"  - Bibs available: {n_bibs:,}")
    print(f"  - Average stones per applicant: {avg_stones}")
    print(f"  - Total stones in bag: ~{int(n_applicants * avg_stones):,}")
    print(f"=" * 50)

    if run_simulation:
        print(f"\n{'Stones':<10} {'Analytical':<15} {'Simulation':<15}")
        print(f"{'-' * 40}")
    else:
        print(f"\n{'Stones':<10} {'Probability':<15} {'Percentage':<15}")
        print(f"{'-' * 40}")

    for n_stones in range(1, max_stones + 1):
        prob_analytical = compute_probability_analytical(
            n_stones, n_applicants, n_bibs, avg_stones
        )

        if run_simulation:
            prob_simulation = compute_probability_simulation(
                n_stones, n_applicants, n_bibs, avg_stones, n_simulations, verbose=False
            )
            print(f"{n_stones:<10} {prob_analytical:<15.4f} {prob_simulation:<15.4f}")
        else:
            print(f"{n_stones:<10} {prob_analytical:<15.4f} {prob_analytical * 100:<14.2f}%")


if __name__ == "__main__":
    # Quick test with verbose logging to debug
    print("Quick test with 10 simulations (verbose):")
    print_probability_table(max_stones=20, run_simulation=True, n_simulations=100)

    # Print probability table with analytical method
    print("\n\n" + "=" * 60)
    print("ANALYTICAL RESULTS:")
    print_probability_table(max_stones=25)

    # # Optionally run with simulation to validate (slower)
    # print("\n\nValidation with Monte Carlo simulation (this may take a moment)...")
    # print_probability_table(max_stones=10, run_simulation=True, n_simulations=5000)

