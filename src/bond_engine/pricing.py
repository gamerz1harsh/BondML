"""Deterministic curve pricing and yield-based risk measures."""

from datetime import date
import math

from .cashflows import accrued_interest, cashflows
from .day_count import year_fraction
from .models import Bond, Curve, PricingResult


def _dirty_price(bond: Bond, settlement: date, curve: Curve, spread: float = 0.0) -> float:
    value = 0.0
    flows = cashflows(bond)
    for flow in flows:
        if flow.payment_date <= settlement:
            continue
        t = year_fraction(settlement, flow.payment_date, "ACT/365F")
        rate = curve.zero_rate(t) + spread
        value += flow.amount * math.exp(-rate * t)
    return value


def price_bond(bond: Bond, settlement: date, curve: Curve, spread: float = 0.0) -> PricingResult:
    if settlement < curve.as_of:
        raise ValueError("settlement cannot precede curve as_of date")
    if not math.isfinite(spread) or not -0.25 <= spread <= 1:
        raise ValueError("spread must be finite and between -25% and 100%")
    flows = cashflows(bond)
    future = []
    for flow in flows:
        if flow.payment_date <= settlement:
            continue
        t = year_fraction(settlement, flow.payment_date, "ACT/365F")
        base_rate = curve.zero_rate(t)
        discounted = flow.amount * curve.discount_factor(t) * math.exp(-spread * t)
        future.append((flow, t, base_rate, discounted))
    dirty = math.fsum(item[3] for item in future)
    accrued, _, _ = accrued_interest(bond, settlement)
    clean = dirty - accrued
    bump = 1e-4
    up = math.fsum(flow.amount * curve.discount_factor(t) * math.exp(-(spread + bump) * t)
                   for flow, t, _, _ in future)
    down = math.fsum(flow.amount * curve.discount_factor(t) * math.exp(-(spread - bump) * t)
                     for flow, t, _, _ in future)
    macaulay = math.fsum(t * discounted for _, t, _, discounted in future) / dirty if dirty else 0.0
    modified = macaulay
    convexity = (up + down - 2.0 * dirty) / (dirty * bump * bump) if dirty else 0.0
    dv01 = (down - up) / 2.0
    return PricingResult(bond.bond_id, settlement, clean, dirty, accrued,
                         macaulay, modified, convexity, dv01)

