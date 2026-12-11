"""Fair-bit sampler with dense-window and sparse-range statistical checks."""

import collections
import math
import random

from test_framework import generic_test
from test_framework.random_sequence_checker import (
    check_frequencies,
    check_pairs_frequencies,
    check_triples_frequencies,
    run_func_with_retries,
)
from test_framework.test_utils import enable_executor_hook


def zero_one_random():
    return random.randrange(2)


def uniform_random(lower_bound: int, upper_bound: int) -> int:
    outcomes = upper_bound - lower_bound + 1
    if outcomes <= 0:
        raise ValueError("The lower bound must not exceed the upper bound.")
    bit_count = (outcomes - 1).bit_length()
    while True:
        offset = 0
        for _ in range(bit_count):
            offset = 2 * offset + zero_one_random()
        if offset < outcomes:
            return lower_bound + offset


def _count_repeated_windows(sequence, width):
    """Count duplicate-containing windows at the native checker's endpoints."""
    frequencies = {}
    repeated_occurrences = 0
    for value in sequence[:width]:
        old_count = frequencies.get(value, 0)
        repeated_occurrences += old_count > 0
        frequencies[value] = old_count + 1

    repeated_windows = 0
    # Compatibility: the original checker excludes the final possible start.
    for start in range(len(sequence) - width):
        repeated_windows += repeated_occurrences > 0
        outgoing = sequence[start]
        old_count = frequencies[outgoing]
        repeated_occurrences -= old_count > 1
        if old_count == 1:
            del frequencies[outgoing]
        else:
            frequencies[outgoing] = old_count - 1
        incoming = sequence[start + width]
        old_count = frequencies.get(incoming, 0)
        repeated_occurrences += old_count > 0
        frequencies[incoming] = old_count + 1
    return repeated_windows


def _check_birthday_spacings(sequence, outcomes):
    width = math.ceil(math.sqrt(math.log(2) * 2.0 * outcomes))
    window_count = len(sequence) - width + 1
    if window_count < 1000:
        return True
    # Keep the original denominator, threshold and minimum sample-window rule.
    return 0.4 * window_count <= _count_repeated_windows(sequence, width)


def _check_sparse_uniformity(offsets, outcomes):
    # For m independent uniform draws, let C count equal unordered pairs.
    # E[C] = choose(m, 2)/n and Var(C) = choose(m, 2)*(n-1)/n**2:
    # even pair indicators sharing one draw have zero covariance. Chebyshev's
    # inequality gives this exact 1% bound, without a normal/Poisson approximation.
    # Integer arithmetic avoids rounding at the full signed-32-bit range.
    frequencies = collections.Counter(offsets)
    collisions = sum(count * (count - 1) // 2 for count in frequencies.values())
    pairs = len(offsets) * (len(offsets) - 1) // 2
    if (collisions * outcomes - pairs) ** 2 > 100 * pairs * (outcomes - 1):
        return False

    # Condition on the largest prefix divisible by eight, then project onto
    # residues. Every bin has exactly the same number of possible values, even
    # for odd interval lengths. This retains marginal/pair/triple checks where
    # testing the enormous original alphabet has too little data per outcome.
    bins = min(8, outcomes)
    complete_prefix = outcomes - outcomes % bins
    retained = [offset for offset in offsets if offset < complete_prefix]
    if len(retained) < len(offsets) // 2:
        return False
    # Both projections are exactly uniform after conditioning. Residues expose
    # short deterministic cycles; equal-width regions expose a sampler that
    # returns random values from only one part of the requested interval.
    region_width = complete_prefix // bins
    for projected in (
        [offset % bins for offset in retained],
        [offset // region_width for offset in retained],
    ):
        if not (
            check_frequencies(projected, bins, 0.01)
            and check_pairs_frequencies(projected, bins, 0.01)
            and check_triples_frequencies(projected, bins, 0.01)
        ):
            return False
    return True


def _samples_are_uniform(samples, lower_bound, upper_bound):
    outcomes = upper_bound - lower_bound + 1
    offsets = []
    for value in samples:
        if type(value) is not int:
            return False
        offset = value - lower_bound
        if not 0 <= offset < outcomes:
            return False
        offsets.append(offset)
    width = math.ceil(math.sqrt(math.log(2) * 2.0 * outcomes))
    # Overlapping windows are strongly correlated. A 100,000-draw test over
    # 2**32 values has only one disjoint birthday window, so the old 40% window
    # threshold can reject five independent, correct samples in succession.
    spacing_check = (
        _check_birthday_spacings
        if len(offsets) // width >= 1000
        else _check_sparse_uniformity
    )
    return (
        check_frequencies(offsets, outcomes, 0.01)
        and check_pairs_frequencies(offsets, outcomes, 0.01)
        and check_triples_frequencies(offsets, outcomes, 0.01)
        and spacing_check(offsets, outcomes)
    )


@enable_executor_hook
def uniform_random_wrapper(executor, lower_bound, upper_bound):
    def check_once():
        samples = executor.run(
            lambda: [uniform_random(lower_bound, upper_bound) for _ in range(100000)]
        )
        return _samples_are_uniform(samples, lower_bound, upper_bound)

    # The unchanged framework helper allows exactly the original five attempts.
    run_func_with_retries(check_once)


if __name__ == "__main__":
    raise SystemExit(
        generic_test.generic_test_main(
            "uniform_random_number.py",
            "uniform_random_number.tsv",
            uniform_random_wrapper,
        )
    )
