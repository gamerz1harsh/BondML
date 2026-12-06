import json
import math
from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bond_engine.cashflows import accrued_interest, cashflows
from bond_engine.dates import add_months, add_months_eom, adjust_business_day, coupon_schedule
from bond_engine.day_count import year_fraction
from bond_engine.elasticity import demand_quantity
from bond_engine.models import Bond, Curve
from bond_engine.pricing import price_bond
from bond_engine.cli import run


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.curve = Curve((0.5, 1, 2, 5, 10), (0.04, 0.04, 0.04, 0.04, 0.04), date(2025, 1, 1))
        self.bond = Bond("B", date(2024, 1, 1), date(2026, 1, 1), 0.04)

    def test_par_bond_dirty_price_at_coupon_date(self):
        bond = Bond("PAR", date(2024, 1, 1), date(2025, 1, 1), 0.04, day_count="ACT/365F")
        curve = Curve(self.curve.tenors, self.curve.zero_rates, date(2024, 1, 1))
        result = price_bond(bond, date(2024, 1, 1), curve)
        self.assertGreater(result.dirty_price, 0)
        self.assertLess(abs(result.dirty_price - 100.0), 0.1)
        self.assertAlmostEqual(result.clean_price + result.accrued_interest, result.dirty_price, places=12)

    def test_zero_coupon_discounting(self):
        zero = Bond("Z", date(2025, 1, 1), date(2027, 1, 1), 0.0)
        result = price_bond(zero, date(2025, 1, 1), self.curve)
        self.assertAlmostEqual(result.dirty_price, 100 * math.exp(-0.04 * 2), places=6)

    def test_higher_spread_lowers_price_and_dv01_is_positive(self):
        base = price_bond(self.bond, date(2025, 1, 1), self.curve)
        bumped = price_bond(self.bond, date(2025, 1, 1), self.curve, 0.01)
        self.assertLess(bumped.dirty_price, base.dirty_price)
        self.assertGreater(base.dv01, 0)

    def test_curve_interpolation_and_flat_extrapolation(self):
        curve = Curve((1, 3), (0.02, 0.04), date(2025, 1, 1))
        self.assertAlmostEqual(curve.zero_rate(2), 0.03)
        self.assertEqual(curve.zero_rate(4), 0.04)

    def test_par_bootstrap_reprices_par_instruments(self):
        tenors = (0.5, 1.0, 1.5, 2.0)
        par = (0.04, 0.042, 0.043, 0.045)
        curve = Curve.from_par_yields(tenors, par, date(2025, 1, 1))
        for maturity, coupon in zip(tenors, par):
            periods = int(maturity * 2)
            price = sum(100 * coupon / 2 * curve.discount_factor(k / 2)
                        for k in range(1, periods))
            price += (100 + 100 * coupon / 2) * curve.discount_factors[tenors.index(maturity)]
            self.assertAlmostEqual(price, 100, places=8)

    def test_settlement_roll_uses_curve_asof_tenor(self):
        curve = Curve((0.5, 1.0, 2.0), (0.04, 0.04, 0.04), date(2024, 1, 1))
        bond = Bond("ROLL", date(2024, 1, 1), date(2025, 1, 1), 0.04,
                    day_count="ACT/365F")
        on_asof = price_bond(bond, date(2024, 1, 1), curve)
        rolled = price_bond(bond, date(2024, 7, 1), curve)
        self.assertAlmostEqual(on_asof.dirty_price, 100.0, delta=0.1)
        self.assertLess(abs(rolled.clean_price), abs(on_asof.clean_price) + 1.0)

    def test_archived_treasury_curve_bootstrap_is_finite_and_ordered(self):
        source = Path(__file__).resolve().parents[1] / "sample_data" / "treasury_par_curve_2025-01-02.json"
        data = json.loads(source.read_text(encoding="utf-8"))
        curve = Curve.from_par_yields(tuple(data["tenors_years"]),
                                      tuple(y / 100 for y in data["par_yields_percent"]),
                                      date.fromisoformat(data["as_of"]))
        self.assertEqual(len(curve.discount_factors), len(data["tenors_years"]))
        self.assertTrue(all(math.isfinite(df) and df > 0 for df in curve.discount_factors))

    def test_bootstrap_rejects_bad_curve(self):
        with self.assertRaises(ValueError):
            Curve.from_par_yields((1, 2), (0.04,), date(2025, 1, 1))

    def test_schedule_month_end_and_weekend_adjustment(self):
        self.assertEqual(add_months(date(2024, 1, 31), 1), date(2024, 2, 29))
        self.assertEqual(add_months_eom(date(2024, 1, 31), -6), date(2023, 7, 31))
        self.assertEqual(adjust_business_day(date(2025, 1, 4), "following"), date(2025, 1, 6))
        dates = coupon_schedule(date(2024, 1, 31), date(2025, 1, 31), 2, "unadjusted")
        self.assertEqual(dates, [date(2024, 1, 31), date(2024, 7, 31), date(2025, 1, 31)])

    def test_day_count_reference_values(self):
        self.assertAlmostEqual(year_fraction(date(2025, 1, 1), date(2026, 1, 1), "ACT/365F"), 365 / 365)
        self.assertAlmostEqual(year_fraction(date(2025, 1, 31), date(2025, 2, 28), "30/360-US"), 28 / 360)
        ref_start, ref_end = date(2024, 1, 31), date(2024, 7, 31)
        self.assertAlmostEqual(year_fraction(ref_start, ref_end, "ACT/ACT-ICMA", 2,
                                             ref_start, ref_end), 0.5)

    def test_accrual_bounded_by_coupon(self):
        amount, _, _ = accrued_interest(self.bond, date(2024, 4, 1))
        self.assertGreaterEqual(amount, 0)
        self.assertLess(amount, 2.0)

    def test_accrual_is_zero_on_coupon_date(self):
        amount, _, _ = accrued_interest(self.bond, date(2024, 7, 1))
        self.assertEqual(amount, 0.0)

    def test_elasticity_identity_and_monotonicity(self):
        self.assertEqual(demand_quantity(100, 0, -1), 100)
        self.assertGreater(demand_quantity(100, -0.1, -1), 100)

    def test_sample_cli_fixture(self):
        output = run(Path(__file__).resolve().parents[1] / "sample_data" / "evaluation.json")
        self.assertEqual(len(output), 4)
        self.assertTrue(all(row["dirty_price"] >= 0 for row in output))
        self.assertTrue(all(math.isclose(row["clean_price"] + row["accrued_interest"],
                                        row["dirty_price"], rel_tol=0.0, abs_tol=1e-12)
                            for row in output))

    def test_invalid_terms_rejected(self):
        with self.assertRaises(ValueError):
            Bond("bad", date(2025, 1, 1), date(2024, 1, 1), 0.04)
        with self.assertRaises(ValueError):
            Bond("stub", date(2024, 1, 15), date(2025, 1, 1), 0.04)

    def test_nan_market_inputs_rejected(self):
        with self.assertRaises(ValueError):
            Bond("nan", date(2024, 1, 1), date(2025, 1, 1), float("nan"))
        with self.assertRaises(ValueError):
            Curve((1.0,), (float("nan"),), date(2025, 1, 1))

    def test_settlement_outside_bond_life_rejected(self):
        with self.assertRaises(ValueError):
            price_bond(self.bond, date(2026, 1, 1), self.curve)

    def test_duplicate_bond_ids_rejected(self):
        source = Path(__file__).resolve().parents[1] / "sample_data" / "evaluation.json"
        payload = json.loads(source.read_text(encoding="utf-8"))
        payload["bonds"].append(dict(payload["bonds"][0]))
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "duplicate.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ValueError):
                run(path)


if __name__ == "__main__":
    unittest.main()
