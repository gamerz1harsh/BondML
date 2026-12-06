# High-Precision Bond Pricing Engine

Deterministic fixed-rate bond pricing from an input zero curve, with coupon schedules, accrued interest, clean/dirty prices, duration, convexity, DV01, and a transparent constant-elasticity quantity response. Core code uses only the Python standard library.

## Run

From the repository root, run this single command (Python 3.13.x, pinned in `.python-version`):

```sh
python -m src.bond_engine.cli sample_data/evaluation.json
```

The command reads the checked-in JSON fixture and prints one JSON pricing result per bond. Docker alternative: `docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine`.

Run the invariant suite with `python -m unittest discover -s tests -v`. Reproduce the 10,000-bond CPU benchmark with `python benchmarks/benchmark_engine.py 10000 7` (one warmup and seven measured batches).

On Windows PowerShell, run the full verification sequence with `./verify.ps1`.

## Execution flow

`cli` loads and validates JSON → immutable `Bond` and `Curve` models → `dates` builds coupon dates → `cashflows` emits payments and accrual → `pricing` discounts future flows by `DF(payment from curve as-of) / DF(settlement from curve as-of)` and applies spread from settlement → risk measures use symmetric one-basis-point spread bumps → JSON results are emitted. Settlement must not precede the curve as-of date. `elasticity` provides a separate explicit constant-elasticity demand function.

The sample bonds are synthetic. `sample_data/treasury_par_curve_2025-01-02.json` stores actual U.S. Treasury daily par yields for 2025-01-02. The engine bootstraps approximate discount factors from those par yields using semiannual coupons, then derives continuous zero rates. This simple bootstrap assumes regular coupon periods and is not Treasury's official curve methodology. Treasury source and download endpoint are included in the data file.

## Conventions and limits

Supported coupons: annual, semiannual, quarterly, and monthly; day counts: ACT/ACT-ICMA for regular periods using coupon reference dates, ACT/365F, and 30/360-US; weekend adjustment: following, modified following, unadjusted. Schedule generation assumes regular periods; odd stubs are not supported. Holiday calendars, ex-coupon periods, amortization, floating rates, and callable features are not modeled. Weekend adjustment is not applied to accrual reference dates. Rates are decimals; prices are per 100 face. Zero-rate curves use continuous discounting; bootstrapped curves interpolate log discount factors and extrapolate with the final zero rate. This is an educational baseline, not production valuation advice.
