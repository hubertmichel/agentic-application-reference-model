"""Analytical S4 read costs. No distributed measurements or changes to D1."""
import csv
from fractions import Fraction as F
from itertools import product
import sys

RATES = (F(0), F(1, 4), F(1, 2), F(2, 3), F(3, 4), F(33, 40), F(1))
PROB_CLEAR = F(4, 7)
TRANSFER_COST = 10


def scenario(target, rate, c1, c2):
    """One imperfect source. The other always answers. Costs stay within E01's budget."""
    if (target not in ("q1", "q2") or rate not in RATES
            or c1 not in (1, 2, 3) or c2 not in (1, 2, 3)):
        raise ValueError("outside the sensitivity grid")
    costs = {"q1": c1, "q2": c2}
    rates = {q: rate if q == target else F(1) for q in costs}
    # With both initial facts expired, a single usable S4 answer avoids
    # transfer. An S3 answer alone cannot authorize renewal. The calibrated
    # variant changes only the first-step score, never the deployed chooser.
    gain = {q: PROB_CLEAR * TRANSFER_COST * rates[q] - costs[q] for q in costs}
    cheap = min(costs, key=lambda q: (costs[q], q))
    calibrated = min(costs, key=lambda q: (-gain[q], costs[q], q))
    assert gain[calibrated] > 0
    # Conditional on S4, a rejected first observation always requires the
    # other, reliable source. Any valid first observation rules out scale-out.
    expected = {q: costs[q] + (1 - rates[q]) * costs[other]
                for q, other in (("q1", "q2"), ("q2", "q1"))}
    return dict(target=target, usable=rate, c1=c1, c2=c2,
                nominal_D1_and_Ce_first=cheap, calibrated_first=calibrated,
                gain_q1=gain["q1"], gain_q2=gain["q2"],
                C=expected["q1"], nominal_D1_and_Ce=expected[cheap],
                calibrated=expected[calibrated],
                calibrated_minus_Ce=expected[calibrated] - expected[cheap])


def grid():
    for target, rate, c1, c2 in product(("q1", "q2"), RATES, (1, 2, 3), (1, 2, 3)):
        yield scenario(target, rate, c1, c2)


if __name__ == "__main__":
    writer = csv.DictWriter(sys.stdout, fieldnames=next(grid()).keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(grid())
