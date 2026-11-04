"""Unit checks for the round 2 bout finder."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from r2 import bout_flags, zigzag_upturns  # noqa: E402


def test_zigzag():
    z = np.array([0, 10, 5, 60, 55, 58, 20, 25, 0, 80], float)
    # dips of 5 and 3 are ignored; 60 -> 0 and 0 -> 80 are real
    assert zigzag_upturns(z, 15) == [0, 3, 8, 9]


def test_bouts():
    z = np.r_[np.linspace(0, 100, 11), np.linspace(100, 90, 3), np.linspace(90, 120, 4)]
    f = bout_flags(z, min_gain=50, min_dip=15)
    # 0 -> 120 with a 10 m dip in between is one bout covering every step
    assert f.all(), f
    z2 = np.r_[np.linspace(0, 40, 5), np.linspace(40, 0, 5)]
    assert not bout_flags(z2, min_gain=50).any()


if __name__ == "__main__":
    test_zigzag()
    test_bouts()
    print("bout tests pass")
