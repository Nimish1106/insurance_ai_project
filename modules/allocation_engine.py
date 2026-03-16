"""
allocation_engine.py
--------------------
Determines the optimal split of insurance coverage across
Health, Term Life, and Critical Illness products based on
the user's risk factors.
"""

from utils.config import DEFAULT_ALLOCATION


def calculate_allocation(
    is_smoker: bool,
    diseases: str,
    age: int,
    dependents: int,
) -> dict:
    """
    Adjust the default 40/40/20 allocation based on the user's profile.

    Adjustment logic
    ----------------
    * Pre-existing diseases   → shift +10 % to Health, –5 % Term, –5 % Critical
    * Smoking                 → shift +5 % to Critical Illness, –5 % Term
    * Age > 50                → shift +5 % to Health, –5 % Term
    * Dependents > 2          → shift +5 % to Term Life, –5 % Critical

    All values are clamped so that no allocation goes below 10 %.

    Parameters
    ----------
    is_smoker : bool
    diseases  : str  – comma-separated or "None"
    age       : int
    dependents: int

    Returns
    -------
    dict – {"Health Insurance": int, "Term Life Insurance": int,
            "Critical Illness Insurance": int}
    """
    # Start with defaults (copy to avoid mutating config)
    alloc = dict(DEFAULT_ALLOCATION)

    has_disease = diseases and diseases.strip().lower() != "none"

    # --- Apply adjustments ---

    if has_disease:
        alloc["Health Insurance"] += 10
        alloc["Term Life Insurance"] -= 5
        alloc["Critical Illness Insurance"] -= 5

    if is_smoker:
        alloc["Critical Illness Insurance"] += 5
        alloc["Term Life Insurance"] -= 5

    if age > 50:
        alloc["Health Insurance"] += 5
        alloc["Term Life Insurance"] -= 5

    if dependents > 2:
        alloc["Term Life Insurance"] += 5
        alloc["Critical Illness Insurance"] -= 5

    # --- Clamp minimums ---
    for key in alloc:
        alloc[key] = max(alloc[key], 10)

    # --- Normalize to 100 % ---
    total = sum(alloc.values())
    if total != 100:
        alloc = {k: round(v / total * 100) for k, v in alloc.items()}
        # Fix rounding drift
        diff = 100 - sum(alloc.values())
        if diff != 0:
            # Add/subtract the rounding difference to the largest bucket
            largest = max(alloc, key=alloc.get)
            alloc[largest] += diff

    return alloc