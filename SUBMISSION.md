# Problem 1: High-Precision Bond Pricing Engine

Candidate Name: Harsh Pathak
Institution & Roll Identifier: VIT-AP|23BCE8033
GitHub Repository Link: https://github.com/gamerz1harsh/BondML/
Target Commit Hash: 7f368e7b820f3da038522ad8c65e93bbd2e268ed

## 1. Problem Definition
Price fixed-rate bullet bonds deterministically from market curves and explicit conventions. Generate coupon cash flows, accrue interest, report clean/dirty prices and rate sensitivities, and model a separately parameterized demand response.

## 2. Solution Approach with use case
1. User provides settlement date, curve nodes, and bond terms in JSON.
2. The CLI validates inputs, builds a regular coupon schedule, calculates accrual and future cash flows, discounts them, and emits JSON results.
3. Demand response uses the stated constant-elasticity equation for a 2% price move.
Trade-off: Python standard library keeps deployment small and arithmetic auditable. Unsupported stubs and instruments are rejected or explicitly outside scope.

## 3. User Interface Design
Command-line JSON input/output. Run: `python -m src.bond_engine.cli sample_data/evaluation.json`.

## 4. System Architecture & Technical Approach
Immutable slotted dataclasses model bonds, curves, cash flows, and results. Modules separate schedules, day counts, cash flows, pricing, and elasticity. Pricing is `dirty = sum(CF_i * DF(t_i) * exp(-spread*t_i))`. Clean price is dirty less accrued interest. Par yields bootstrap approximate discount factors under regular semiannual coupon assumptions. ACT/ACT-ICMA accrual uses the reference coupon period; ACT/365F and 30/360-US are also implemented. Duration is PV-weighted time; convexity and DV01 use symmetric one-basis-point spread bumps. Demand is `q=q0*(1+dp)^elasticity`.

## 5. Invariants, Concurrency & Edge Conditions
Tests assert clean + accrued = dirty, zero-coupon discounting, par curve repricing at quoted nodes, lower prices for higher spreads, positive DV01, reference day counts, end-of-month schedule behavior, and rejection of invalid, duplicate, non-finite, expired, and stub bond inputs. The core has no shared mutable state; independent bonds can be processed separately. Holiday calendars, ex-coupon treatment, stubs, amortization, and optionality are not supported.

## 6. Empirical Benchmarks & Performance Metrics
18 unit/invariant tests pass on Python 3.13.14. Benchmark command: `python benchmarks/benchmark_engine.py 10000 7`. Environment: Python 3.13.14, Windows 11, 10,000 synthetic bonds, 419,972 scheduled coupon dates, one warmup and seven timed batches. Latest median was 2.91 s (3,434 bonds/s), p10 2.65 s, p90 3.04 s. Timing varies by run; this is a baseline, not a cross-platform guarantee. Curve observations are U.S. Treasury par yields dated 2025-01-02; bond terms are synthetic. Docker build was not verified because the Docker daemon was unavailable.

## 7. Trade-Off Analysis & Scalability Limits
Scalar Python loops favor clarity and modest memory use. Runtime is linear in scheduled cash flows. At 10x input, repeated schedule generation and scalar exponentials are likely bottlenecks; profile first, then cache schedules by bond terms and batch common discount-date calculations. Cross-run measurements vary enough that no optimization speedup is claimed.

## 8. AI Assistance Audit Log (Mandatory)
OpenAI Codex (GPT-6) assisted implementation. An early draft misrepresented ACT/ACT-ICMA accrual. Review led to reference coupon dates being used in the accrual calculation. Schedule generation assumes regular periods; irregular stubs remain outside the supported scope. The Treasury par-curve bootstrap is an approximation, not the official Treasury methodology.
