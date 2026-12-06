"""Coupon date generation and basic business-day adjustment."""

from calendar import monthrange
from datetime import date, timedelta


def add_months(day: date, months: int) -> date:
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    last = monthrange(year, month)[1]
    return date(year, month, min(day.day, last))


def add_months_eom(day: date, months: int) -> date:
    """Add months while keeping an end-of-month anchor at month-end."""
    result = add_months(day, months)
    if day.day == monthrange(day.year, day.month)[1]:
        return result.replace(day=monthrange(result.year, result.month)[1])
    return result


def adjust_business_day(day: date, convention: str) -> date:
    if convention == "unadjusted" or day.weekday() < 5:
        return day
    if convention not in ("following", "modified_following"):
        raise ValueError(f"unsupported business-day convention: {convention}")
    adjusted = day
    while adjusted.weekday() >= 5:
        adjusted += timedelta(days=1)
    if convention == "modified_following" and adjusted.month != day.month:
        adjusted = day
        while adjusted.weekday() >= 5:
            adjusted -= timedelta(days=1)
    return adjusted


def coupon_schedule(issue: date, maturity: date, frequency: int, convention: str) -> list[date]:
    if maturity <= issue:
        raise ValueError("maturity must be after issue")
    if frequency not in (1, 2, 4, 12):
        raise ValueError("frequency must be 1, 2, 4, or 12")
    if convention not in ("following", "modified_following", "unadjusted"):
        raise ValueError(f"unsupported business-day convention: {convention}")
    step = 12 // frequency
    dates = [maturity]
    current = maturity
    while True:
        prior = add_months_eom(current, -step)
        if prior <= issue:
            break
        dates.append(prior)
        current = prior
    dates.append(issue)
    dates.reverse()
    return [adjust_business_day(d, convention) for d in dates]

