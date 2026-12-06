"""Deterministic curve pricing and yield-based risk measures."""

from datetime import date
import math

from .cashflows import accrued_interest
from .dates import coupon_schedule
from .day_count import year_fraction
from .models import Bond, Curve, PricingResult


def price_bond(bond: Bond, settlement: date, curve: Curve, spread: float = 0.0) -> PricingResult:
    if settlement < curve.as_of:
        raise ValueError("settlement cannot precede curve as_of date")
    if not math.isfinite(spread) or not -0.25 <= spread <= 1:
        raise ValueError("spread must be finite and between -25% and 100%")
    schedule = coupon_schedule(bond.issue_date, bond.maturity_date,
                               bond.frequency, bond.business_day)
    coupon_amount = bond.face * bond.coupon_rate / bond.frequency
    flows = [(flow_date, coupon_amount + (bond.face if i == len(schedule) - 1 else 0.0))
             for i, flow_date in enumerate(schedule[1:], start=1)]
    future = []
    for payment_date, amount in flows:
        if payment_date <= settlement:
            continue
        curve_t = year_fraction(curve.as_of, payment_date, "ACT/365F")
        risk_t = year_fraction(settlement, payment_date, "ACT/365F")
        if curve_t <= 0:
            raise ValueError("future cash flow must have positive tenor from curve as_of")
        settlement_t = year_fraction(curve.as_of, settlement, "ACT/365F")
        df_settlement = curve.discount_factor(settlement_t)
        discount_ratio = curve.discount_factor(curve_t) / df_settlement
        discounted = amount * discount_ratio * math.exp(-spread * risk_t)
        future.append((amount, risk_t, curve_t, discounted))
    dirty = math.fsum(item[3] for item in future)
    reference_dates = coupon_schedule(bond.issue_date, bond.maturity_date,
                                     bond.frequency, "unadjusted")
    accrued, _, _ = accrued_interest(bond, settlement, reference_dates)
    clean = dirty - accrued
    bump = 1e-4
    settlement_t = year_fraction(curve.as_of, settlement, "ACT/365F")
    df_settlement = curve.discount_factor(settlement_t)
    up = math.fsum(amount * (curve.discount_factor(curve_t) / df_settlement) * math.exp(-(spread + bump) * risk_t)
                   for amount, risk_t, curve_t, _ in future)
    down = math.fsum(amount * (curve.discount_factor(curve_t) / df_settlement) * math.exp(-(spread - bump) * risk_t)
                     for amount, risk_t, curve_t, _ in future)
    macaulay = math.fsum(risk_t * discounted for _, risk_t, _, discounted in future) / dirty if dirty else 0.0
    modified = macaulay
    convexity = (up + down - 2.0 * dirty) / (dirty * bump * bump) if dirty else 0.0
    dv01 = (down - up) / 2.0
    return PricingResult(bond.bond_id, settlement, clean, dirty, accrued,
                         macaulay, modified, convexity, dv01)

