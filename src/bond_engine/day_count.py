"""Day-count fractions used by coupon accrual and discounting."""

from datetime import date


def year_fraction(start: date, end: date, convention: str, frequency: int = 2) -> float:
    if end < start:
        return -year_fraction(end, start, convention, frequency)
    days = (end - start).days
    if convention == "ACT/365F":
        return days / 365.0
    if convention == "30/360-US":
        d1 = min(start.day, 30)
        d2 = end.day
        if d1 == 30 and d2 == 31:
            d2 = 30
        d2 = min(d2, 31)
        return ((end.year - start.year) * 360 + (end.month - start.month) * 30 + d2 - d1) / 360.0
    if convention == "ACT/ACT-ICMA":
        return days / 365.0
    raise ValueError(f"unsupported day count: {convention}")

