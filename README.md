# High-Precision Bond Pricing Engine

Deterministic fixed-rate bond pricing from an input zero curve, with coupon schedules, accrued interest, clean/dirty prices, duration, convexity, DV01, and a transparent constant-elasticity quantity response. Core code uses only the Python standard library.

## Run

From the repository root, run this single command (Python 3.11+):

```sh
python -m src.bond_engine.cli sample_data/evaluation.json
```

The command reads the checked-in JSON fixture and prints one JSON pricing result per bond. Docker alternative: `docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine`.

Run the invariant suite with `python -m unittest discover -s tests -v`.

## Execution flow

`cli` loads and validates JSON → immutable `Bond` and `Curve` models → `dates` builds coupon dates → `cashflows` emits payments and accrual → `pricing` discounts future flows from interpolated discount factors → risk measures use symmetric one-basis-point spread bumps → JSON results are emitted. `elasticity` provides a separate explicit constant-elasticity demand function.

The sample bonds are synthetic. `sample_data/treasury_par_curve_2025-01-02.json` stores actual U.S. Treasury daily par yields for 2025-01-02. The engine bootstraps approximate discount factors from those par yields using semiannual coupons, then derives continuous zero rates. This simple bootstrap assumes regular coupon periods and is not Treasury's official curve methodology. Treasury source and download endpoint are included in the data file.

## Conventions and limits

Supported coupons: annual, semiannual, quarterly, and monthly; day counts: ACT/ACT-ICMA regular-period approximation, ACT/365F, and 30/360-US; weekend adjustment: following, modified following, unadjusted. Holiday calendars, stubs, ex-coupon periods, amortization, floating rates, and callable features are not modeled and should be rejected or added explicitly before production. Rates are decimals; prices are per 100 face. Zero-rate curves use continuous discounting; bootstrapped curves interpolate log discount factors and extrapolate with the final zero rate. This is an educational baseline, not production valuation advice.
