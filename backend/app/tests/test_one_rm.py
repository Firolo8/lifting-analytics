"""
Tests for the 1RM estimator service.
"""

from app.services.one_rm import estimate_all


def test_estimate_median_bench_press():
    """Bench press example: 255×3 should yield ~278 lbs median."""
    result = estimate_all(weight=255, reps=3)
    median_estimate = result['median']
    # Accept a tolerance of +/- 5 pounds around 278
    assert abs(median_estimate - 278) < 5