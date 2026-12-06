"""Transparent constant-elasticity demand response model."""

import math


def demand_quantity(base_quantity: float, price_change_pct: float, elasticity: float) -> float:
    """Return q0*(p1/p0)^elasticity; price_change_pct is e.g. 0.02 for +2%."""
    if base_quantity < 0 or not math.isfinite(base_quantity):
        raise ValueError("base_quantity must be finite and non-negative")
    if not math.isfinite(price_change_pct) or price_change_pct <= -1:
        raise ValueError("price_change_pct must be finite and greater than -100%")
    if not math.isfinite(elasticity):
        raise ValueError("elasticity must be finite")
    return base_quantity * (1.0 + price_change_pct) ** elasticity

