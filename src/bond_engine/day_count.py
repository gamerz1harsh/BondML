"""Day-count fractions used by coupon accrual and discounting."""

from datetime import date

from .dates import add_months_eom


def year_fraction(start: date, end: date, convention: str, frequency: int = 2,
                  reference_start: date | None = None,
                  reference_end: date | None = None) -> float:
    if end < start:
        return -year_fraction(end, start, convention, frequency, reference_start, reference_end)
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
        if frequency not in (1, 2, 4, 12):
            raise ValueError("frequency must be 1, 2, 4, or 12")
        if reference_start is None or reference_end is None or reference_end <= reference_start:
            raise ValueError("ACT/ACT-ICMA requires a valid reference coupon period")
        return days / ((reference_end - reference_start).days * frequency)
    raise ValueError(f"unsupported day count: {convention}")

