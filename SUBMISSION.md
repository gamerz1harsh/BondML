# Problem 1: High-Precision Bond Pricing Engine

Candidate Name: [Full Name]
Institution & Roll Identifier: [College Name | Roll Number]
GitHub Repository Link: [URL]
Target Commit Hash: [Set after final commit]

## 1. Problem Definition
Build a deterministic, fast bond pricing engine that validates market inputs and bond conventions, generates cash flows, prices from a yield curve, reports sensitivities, and estimates a stated demand response.

## 2. Solution Approach with use case
1. The user supplies a JSON settlement date, curve, and bond terms.
2. The CLI validates terms, builds coupon schedules, computes accrual and cash flows, discounts future payments, then emits JSON prices and risk.
3. The sample also reports quantity after a 2% price move using a constant-elasticity assumption.
Trade-off: the implementation uses the Python standard library for portable, fast startup and deterministic execution instead of a heavyweight numerical stack. Continuous compounding and linear zero-rate interpolation are explicit and easy to audit.

## 3. User Interface Design
Command-line JSON input and JSON output. Sample: `python -m src.bond_engine.cli sample_data/evaluation.json`.

## 4. System Architecture & Technical Approach
Immutable slotted dataclasses represent bonds, curves, flows, and results. Modules separate date generation, day counts, cash flows, pricing, and elasticity. Curve nodes are discount factors; price is `sum(CF_i * DF(t_i) * exp(-s*t_i))`. Par curve input is bootstrapped under regular coupon assumptions. Dirty price less accrued interest gives clean price. Duration is present-value-weighted time; convexity and DV01 use symmetric one-basis-point spread bumps. Demand is `q=q0*(1+Δp)^ε`.

## 5. Invariants, Concurrency & Edge Conditions
No shared mutable state or concurrency is needed for independent bond pricing. Input models reject malformed dates, frequency, rates, face, curves, and unsupported conventions. Tests cover clean plus accrued equals dirty, par and zero coupon behavior, spread-price monotonicity, positive DV01, month-end schedule generation, weekend adjustment, day-count references, and invalid terms. Holiday calendars, stubs, ex-coupon dates, and amortization are out of scope.

## 6. Empirical Benchmarks & Performance Metrics
Functional verification: 15 unit and invariant tests pass. The four-bond sample CLI completed in about 112 ms wall-clock on Python 3.14.7 in the development workspace (single run, includes interpreter startup; not a throughput benchmark). The Docker image pins Python 3.12.8-slim. Market data is the Treasury par yield observation for 2025-01-02; sample bonds are synthetic. No production throughput claim is made from this small fixture.

## 7. Trade-Off Analysis & Scalability Limits
Readable per-flow Python loops keep convention logic auditable; at 10× volume, repeated schedule generation and scalar exponentials become likely bottlenecks. Cache schedules by immutable bond terms and batch shared payment-date discount factors before considering compiled kernels. Runtime is linear in total future cash flows; memory is linear in input/output records.

## 8. AI Assistance Audit Log (Mandatory)
OpenAI Codex (GPT-6) assisted with architecture and implementation. A generated first draft treated ACT/ACT-ICMA accrued fraction as elapsed days over the coupon period directly; this is only equivalent after normalizing by the full reference period fraction. The implementation was corrected to compute elapsed/reference-period year fractions, and the regular-period assumption is documented. Human review should validate all convention interpretations before production use.
