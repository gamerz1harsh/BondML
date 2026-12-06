"""Validated immutable domain models."""

from dataclasses import dataclass
from datetime import date
import math

from .dates import add_months_eom


@dataclass(frozen=True, slots=True)
class Bond:
    bond_id: str
    issue_date: date
    maturity_date: date
    coupon_rate: float
    frequency: int = 2
    face: float = 100.0
    day_count: str = "ACT/ACT-ICMA"
    business_day: str = "following"

    def __post_init__(self) -> None:
        if not self.bond_id.strip():
            raise ValueError("bond_id must not be empty")
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity_date must be after issue_date")
        if not 0 <= self.coupon_rate <= 1:
            raise ValueError("coupon_rate must be a decimal between 0 and 1")
        if self.frequency not in (1, 2, 4, 12):
            raise ValueError("frequency must be 1, 2, 4, or 12")
        if self.face <= 0:
            raise ValueError("face must be positive")
        if not math.isfinite(self.coupon_rate) or not math.isfinite(self.face):
            raise ValueError("coupon_rate and face must be finite")
        if self.day_count not in ("ACT/ACT-ICMA", "ACT/365F", "30/360-US"):
            raise ValueError(f"unsupported day_count: {self.day_count}")
        if self.business_day not in ("following", "modified_following", "unadjusted"):
            raise ValueError(f"unsupported business_day: {self.business_day}")
        step = 12 // self.frequency
        expected = self.maturity_date
        while expected > self.issue_date:
            expected = add_months_eom(expected, -step)
        if expected != self.issue_date:
            raise ValueError("irregular first/last coupon stubs are unsupported")


@dataclass(frozen=True, slots=True)
class Curve:
    """Annualized continuously compounded zero rates keyed by tenor in years."""

    tenors: tuple[float, ...]
    zero_rates: tuple[float, ...]
    as_of: date
    discount_factors: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        if not self.tenors or len(self.tenors) != len(self.zero_rates):
            raise ValueError("curve tenors and rates must be nonempty and equal length")
        if any(t <= 0 for t in self.tenors):
            raise ValueError("curve tenors must be positive")
        if any(not math.isfinite(t) for t in self.tenors + self.zero_rates):
            raise ValueError("curve values must be finite")
        if tuple(sorted(self.tenors)) != self.tenors or len(set(self.tenors)) != len(self.tenors):
            raise ValueError("curve tenors must be strictly increasing")
        if any(not -0.25 <= r <= 1 for r in self.zero_rates):
            raise ValueError("zero rates must be between -25% and 100%")
        if self.discount_factors and (len(self.discount_factors) != len(self.tenors)
                                      or any(df <= 0 for df in self.discount_factors)):
            raise ValueError("discount factors must be positive and match curve tenors")

    @classmethod
    def from_par_yields(cls, tenors: tuple[float, ...], par_yields: tuple[float, ...],
                        as_of: date, frequency: int = 2) -> "Curve":
        """Bootstrap approximate discount factors from regular par coupon yields."""
        if not tenors or len(tenors) != len(par_yields) or frequency not in (1, 2, 4, 12):
            raise ValueError("tenors/yields must be nonempty and equal length; frequency supported: 1,2,4,12")
        if tuple(sorted(tenors)) != tenors or any(t <= 0 for t in tenors):
            raise ValueError("par tenors must be strictly increasing and positive")
        if any(not math.isfinite(y) or not -0.25 <= y <= 1 for y in par_yields):
            raise ValueError("par yields must be decimals between -25% and 100%")
        period = 1.0 / frequency
        dfs: list[float] = []
        zeros: list[float] = []

        def df_at(t: float) -> float:
            if t <= 0:
                return 1.0
            known = [(0.0, 1.0)] + list(zip(tenors[:len(dfs)], dfs))
            if abs(t - known[-1][0]) < 1e-12:
                return known[-1][1]
            if t > known[-1][0]:
                if not zeros:
                    return math.exp(-par_yields[0] * t)
                return known[-1][1] * math.exp(-zeros[-1] * (t - known[-1][0]))
            for (left_t, left_df), (right_t, right_df) in zip(known, known[1:]):
                if left_t <= t <= right_t:
                    w = (t - left_t) / (right_t - left_t)
                    return math.exp(math.log(left_df) + w * (math.log(right_df) - math.log(left_df)))
            raise AssertionError("unreachable discount-factor interpolation")

        for maturity, coupon in zip(tenors, par_yields):
            full_periods = int(maturity / period + 1e-12)
            payment_times = [period * k for k in range(1, full_periods + 1)]
            if not payment_times or payment_times[-1] < maturity - 1e-12:
                payment_times.append(maturity)
            payment_times[-1] = maturity
            coupon_amount = coupon * period
            known_coupon_pv = math.fsum(coupon_amount * df_at(t) for t in payment_times[:-1])
            final_fraction = maturity - (payment_times[-2] if len(payment_times) > 1 else 0.0)
            final_coupon = coupon * final_fraction
            final_df = (1.0 - known_coupon_pv) / (1.0 + final_coupon)
            if final_df <= 0:
                raise ValueError("par yields imply a non-positive discount factor")
            dfs.append(final_df)
            zeros.append(-math.log(final_df) / maturity)
        return cls(tenors, tuple(zeros), as_of, tuple(dfs))

    def zero_rate(self, tenor: float) -> float:
        if tenor <= self.tenors[0]:
            return self.zero_rates[0]
        if tenor >= self.tenors[-1]:
            return self.zero_rates[-1]
        for i in range(1, len(self.tenors)):
            if tenor <= self.tenors[i]:
                left_t, right_t = self.tenors[i - 1], self.tenors[i]
                weight = (tenor - left_t) / (right_t - left_t)
                return self.zero_rates[i - 1] + weight * (self.zero_rates[i] - self.zero_rates[i - 1])
        raise AssertionError("unreachable interpolation interval")

    def discount_factor(self, tenor: float) -> float:
        """Discount factor using log-linear interpolation in time."""
        if self.discount_factors:
            if tenor <= 0:
                return 1.0
            if tenor <= self.tenors[0]:
                return math.exp(-self.zero_rates[0] * tenor)
            if tenor >= self.tenors[-1]:
                return self.discount_factors[-1] * math.exp(-self.zero_rates[-1] * (tenor - self.tenors[-1]))
            for i in range(1, len(self.tenors)):
                if tenor <= self.tenors[i]:
                    if abs(tenor - self.tenors[i]) < 1e-12:
                        return self.discount_factors[i]
                    left_log = math.log(self.discount_factors[i - 1])
                    right_log = math.log(self.discount_factors[i])
                    weight = (tenor - self.tenors[i - 1]) / (self.tenors[i] - self.tenors[i - 1])
                    return math.exp(left_log + weight * (right_log - left_log))
        if tenor <= self.tenors[0]:
            return math.exp(-self.zero_rates[0] * tenor)
        if tenor >= self.tenors[-1]:
            return math.exp(-self.zero_rates[-1] * tenor)
        for i in range(1, len(self.tenors)):
            if tenor <= self.tenors[i]:
                left_t, right_t = self.tenors[i - 1], self.tenors[i]
                left_log_df = -self.zero_rates[i - 1] * left_t
                right_log_df = -self.zero_rates[i] * right_t
                weight = (tenor - left_t) / (right_t - left_t)
                return math.exp(left_log_df + weight * (right_log_df - left_log_df))
        raise AssertionError("unreachable discount-factor interval")

    def _bootstrap_discount_factor(self, tenor: float) -> float:
        """Log-linear curve discount used for par-curve bootstrap validation."""
        return self.discount_factor(tenor)


@dataclass(frozen=True, slots=True)
class CashFlow:
    payment_date: date
    amount: float


@dataclass(frozen=True, slots=True)
class PricingResult:
    bond_id: str
    settlement_date: date
    clean_price: float
    dirty_price: float
    accrued_interest: float
    macaulay_duration: float
    modified_duration: float
    convexity: float
    dv01: float

