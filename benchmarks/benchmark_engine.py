"""Repeatable CPU benchmark for deterministic bond pricing."""

from __future__ import annotations

from datetime import date
import json
import platform
import statistics
import sys
from time import perf_counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bond_engine.models import Bond, Curve
from bond_engine.pricing import price_bond
from bond_engine.dates import coupon_schedule


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    weight = position - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def main() -> None:
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 10_000
    repeats = int(sys.argv[2]) if len(sys.argv) > 2 else 7
    if count <= 0 or repeats < 3:
        raise SystemExit("usage: benchmark_engine.py [bond_count>0] [repeats>=3]")
    curve = Curve((0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30),
                  (0.043, 0.042, 0.041, 0.040, 0.0405, 0.041, 0.0415, 0.042, 0.044, 0.0445),
                  date(2025, 1, 2))
    settlement = date(2025, 1, 3)
    bonds = [Bond(f"B{i:06d}", date(2015 + i % 8, 1, 15),
                  date(2027 + i % 20, 1, 15), 0.02 + (i % 31) / 1000,
                  frequency=(1, 2, 4)[i % 3], day_count=("ACT/365F", "30/360-US", "ACT/ACT-ICMA")[i % 3])
             for i in range(count)]

    def batch() -> None:
        for bond in bonds:
            price_bond(bond, settlement, curve, spread=(bond.coupon_rate - 0.04) / 10)

    batch()  # warmup
    samples = []
    for _ in range(repeats):
        start = perf_counter()
        batch()
        samples.append(perf_counter() - start)
    report = {
        "runtime": platform.python_version(),
        "platform": platform.platform(),
        "bond_count": count,
        "repeats": repeats,
        "warmups": 1,
        "cashflows": sum(len(coupon_schedule(bond.issue_date, bond.maturity_date,
                                               bond.frequency, bond.business_day)) - 1
                          for bond in bonds),
        "seconds_median": statistics.median(samples),
        "seconds_p10": percentile(samples, 0.10),
        "seconds_p90": percentile(samples, 0.90),
        "bonds_per_second_median": count / statistics.median(samples),
        "all_batch_seconds": samples,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
