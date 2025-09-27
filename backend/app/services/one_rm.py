"""
One‑rep max (1RM) estimator service.

Provides several common formulas for estimating a one‑rep max based on a
submaximal set.  Optionally, an RPE adjustment can be applied using a
fatigue table.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import median
from typing import Dict, Iterable, List, Optional


# Default fatigue table mapping RPE values to a fraction of the estimated 1RM
# that should be subtracted.  The numbers are percentages (e.g. 0.02 = 2%).
DEFAULT_RPE_TABLE: Dict[float, float] = {
    10.0: 0.0,
    9.5: 0.02,
    9.0: 0.04,
    8.5: 0.06,
    8.0: 0.08,
}


def epley(weight: float, reps: float) -> float:
    """Epley 1RM estimate: weight * (1 + reps/30)."""
    return float(weight) * (1.0 + float(reps) / 30.0)


def brzycki(weight: float, reps: float) -> float:
    """Brzycki 1RM estimate: weight * 36 / (37 - reps).  Guard reps < 37."""
    r = float(reps)
    if r >= 37:
        # degenerate case: return weight as 1RM
        return float(weight)
    return float(weight) * 36.0 / (37.0 - r)


def lombardi(weight: float, reps: float) -> float:
    """Lombardi 1RM estimate: weight * reps^0.10."""
    return float(weight) * (float(reps) ** 0.10)


FORMULA_FUNCTIONS = {
    'epley': epley,
    'brzycki': brzycki,
    'lombardi': lombardi,
}


def apply_rpe_adjustment(value: float, rpe: Optional[float], rpe_table: Dict[float, float]) -> float:
    """Apply RPE fatigue adjustment to a 1RM estimate.

    The ``rpe_table`` maps RPE scores to the fraction of the estimate to
    subtract.  If an RPE falls between keys, the next lowest key is used.
    """
    if rpe is None:
        return value
    # Find the closest RPE key less than or equal to the given RPE
    applicable_rpes = [k for k in rpe_table.keys() if k <= rpe]
    if not applicable_rpes:
        return value
    closest = max(applicable_rpes)
    adjustment = rpe_table[closest]
    return value * (1.0 - adjustment)


def estimate_all(
    weight: float,
    reps: float,
    rpe: Optional[float] = None,
    formulas: Optional[Iterable[str]] = None,
    rpe_table: Dict[float, float] = DEFAULT_RPE_TABLE,
) -> Dict[str, float | Dict[str, float] | None]:
    """Compute one‑rep max estimates using multiple formulas.

    Args:
        weight: The weight lifted.
        reps: Number of repetitions performed.
        rpe: Optional RPE score for fatigue adjustment.
        formulas: Iterable of formula names to use (default: all).
        rpe_table: Mapping of RPE to fatigue fraction.

    Returns:
        Dictionary containing individual estimates keyed by formula name,
        the median of the estimates under ``'median'``, and an echo of the
        inputs.
    """
    if formulas is None:
        formula_names = list(FORMULA_FUNCTIONS.keys())
    else:
        formula_names = [f for f in formulas if f in FORMULA_FUNCTIONS]
        if not formula_names:
            raise ValueError("No valid formulas specified")

    estimates: List[float] = []
    formula_values: Dict[str, float] = {}
    for name in formula_names:
        func = FORMULA_FUNCTIONS[name]
        value = func(weight, reps)
        value = apply_rpe_adjustment(value, rpe, rpe_table)
        formula_values[name] = value
        estimates.append(value)

    med = float(median(estimates)) if estimates else None

    return {
        'weight': weight,
        'reps': reps,
        'rpe': rpe,
        'formulas': formula_values,
        'median': med,
    }