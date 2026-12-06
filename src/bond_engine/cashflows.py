"""Cash-flow schedule construction and accrued interest."""

from datetime import date

from .dates import coupon_schedule
from .day_count import year_fraction
from .models import Bond, CashFlow


def cashflows(bond: Bond) -> list[CashFlow]:
    dates = coupon_schedule(bond.issue_date, bond.maturity_date, bond.frequency, bond.business_day)
    amount = bond.face * bond.coupon_rate / bond.frequency
    result = [CashFlow(dates[i], amount + (bond.face if i == len(dates) - 1 else 0.0))
              for i in range(1, len(dates))]
    return result


def accrued_interest(bond: Bond, settlement: date,
                     reference_dates: list[date] | None = None) -> tuple[float, date, date]:
    dates = reference_dates or coupon_schedule(bond.issue_date, bond.maturity_date,
                                                bond.frequency, "unadjusted")
    if settlement < bond.issue_date or settlement >= bond.maturity_date:
        raise ValueError("settlement must be on or after issue and before maturity")
    previous = max(d for d in dates if d <= settlement)
    following = min(d for d in dates if d > settlement)
    elapsed = year_fraction(previous, settlement, bond.day_count, bond.frequency,
                            previous, following)
    period = year_fraction(previous, following, bond.day_count, bond.frequency,
                           previous, following)
    fraction = elapsed / period if period else 0.0
    fraction = min(max(fraction, 0.0), 1.0)
    return bond.face * bond.coupon_rate / bond.frequency * fraction, previous, following

