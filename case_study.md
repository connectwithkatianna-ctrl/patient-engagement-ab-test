---
title: "Patient Engagement A/B Test Design"
subtitle: "SMS vs. Email Reminder Cadence for Preventive Care Enrollment"
author: "Katianna Koulakis, MPH, CPH"
date: "July 2026"
geometry: margin=1in
fontsize: 11pt
colorlinks: true
---

*Portfolio project. All patient data below is synthetic and simulated for demonstration purposes; no real patient information was used. The methodology — hypothesis framing, power calculation, significance testing, guardrail metrics, and test prioritization — mirrors how I would design and run this experiment in a live patient outreach program.*

## 1. Business Problem & Hypothesis

Preventive care programs (e.g., Medicare annual wellness visits) depend on getting eligible patients to actually schedule and complete a visit. Email is the current default reminder channel for this outreach program, but open and response rates for email in an older, Medicare-eligible population are typically low relative to SMS, which has near-universal open rates within minutes of delivery.

**Hypothesis:** SMS reminders will drive a higher wellness-visit enrollment rate than email reminders among a Medicare-eligible population, without increasing patient opt-outs or complaints.

**Business rationale:** even a small absolute lift in enrollment rate compounds meaningfully across a large outreach population, and if SMS outperforms email, it directly informs channel investment for the broader outreach portfolio — including how agentic AI-driven text outreach should be prioritized going forward.

## 2. Experiment Design

**Control:** patients receive a single wellness-visit reminder via **email**, current default channel.

**Variant:** patients receive the equivalent reminder via **SMS**.

**Unit of randomization:** individual patient, randomized 1:1 at the point of outreach eligibility, stratified by nothing further for this initial test (a full program would stratify by age band and prior engagement history, but a simple randomization keeps this first test clean and fast to launch).

**Sample size / power calculation.** Using a baseline enrollment rate of 8% (informed by typical reminder-campaign benchmarks) and targeting a minimum detectable effect (MDE) of +2 percentage points at 80% power and a 5% significance threshold, the required sample size is calculated using the same normal-approximation method as [Evan Miller's A/B test sample size calculator](https://www.evanmiller.org/ab-testing/sample-size.html):

$$n = \frac{2 \cdot (z_{\alpha/2} + z_{\beta})^2 \cdot \bar{p}(1-\bar{p})}{(p_2 - p_1)^2}$$

Solved computationally via `statsmodels.stats.power.NormalIndPower` (see `ab_test_analysis.py`), this yields:

| Parameter | Value |
|---|---|
| Baseline enrollment rate (control) | 8.0% |
| Minimum detectable effect | +2.0 pp |
| Significance threshold ($\alpha$) | 0.05 |
| Power ($1-\beta$) | 0.80 |
| **Required sample size per arm** | **3,205** |
| **Required total sample size** | **6,410** |

The simulated dataset uses a 5% overshoot per arm (3,365/arm, 6,730 total) — consistent with how a real launch typically overshoots the calculated minimum slightly to buffer for early-stopping checks and data quality loss.

## 3. Metrics

**Primary metric:** wellness-visit enrollment rate within 14 days of the reminder being sent.

**Guardrail metric:** opt-out / complaint rate within the same 14-day window. A "winning" variant that increases enrollment but also increases opt-outs or complaints is not actually a win — the guardrail exists specifically to catch that failure mode before it scales.

## 4. Statistical Analysis Plan

- **Test type:** two-proportion z-test (`statsmodels.stats.proportion.proportions_ztest`), two-sided.
- **Significance threshold:** $\alpha$ = 0.05, no interim peeking / no early stopping on the primary metric — the test runs to its pre-calculated sample size before a ship decision is made, to avoid peeking-inflated false positives.
- **Guardrail rule:** if the opt-out rate in the variant arm is statistically significantly higher than control at any interim check, the test is paused for review regardless of primary-metric performance.
- **Confidence intervals:** Wilson score intervals (more reliable than the normal approximation at the proportions involved here) reported at 95% for both arms.

## 5. Results (Simulated)

![Enrollment rate by arm with 95% confidence intervals](enrollment_by_arm.png)

| Arm | Enrollment Rate | 95% CI | n |
|---|---|---|---|
| Email (control) | 8.47% | [7.58%, 9.46%] | 3,365 |
| SMS (variant) | 10.88% | [9.87%, 11.97%] | 3,365 |

**Lift:** +2.41 pp absolute (+28.4% relative)
**z-statistic:** 3.340 · **p-value:** 0.00084 → **statistically significant at $\alpha$ = 0.05**

**Guardrail check:** opt-out rate was 1.58% (control) vs. 1.66% (variant), p = 0.772 — **not statistically significant**. SMS does not carry a meaningful opt-out/complaint penalty relative to email in this simulation.

**Decision:** ship SMS as the default reminder channel for this outreach segment; the guardrail is clear and the lift is both statistically and practically significant.

*(Full analysis, reproducible via `ab_test_analysis.py`, seed=42, raw data in `synthetic_patient_outreach.csv`.)*

## 6. Prioritization Rubric for Concurrent Test Requests

A single test is easy to prioritize. The harder problem — and the one this role is explicitly built around — is sequencing **10+ concurrent test requests on a weekly launch cadence** without either starving high-value tests of runway or burning QA capacity on low-value ones. I use a simple **ICE score** (Impact × Confidence × Ease, each scored 1–5) to rank the queue:

- **Impact:** expected effect on enrollment/activation/retention if the hypothesis is correct
- **Confidence:** strength of prior evidence supporting the hypothesis (benchmark data, qualitative feedback, prior test results)
- **Ease:** operational/engineering lift to build, QA, and launch the variant — agentic AI-driven tests score lower here because they require additional human-QA feedback loop investment before launch

| # | Test | Impact | Confidence | Ease | ICE Score | Sequence |
|---|---|---|---|---|---|---|
| 1 | SMS vs. email reminder channel *(this test)* | 4 | 4 | 5 | 4.3 | Week 1 |
| 2 | Reminder send time-of-day (AM vs. PM) | 3 | 4 | 5 | 4.0 | Week 1 |
| 3 | Personalized vs. generic SMS copy | 3 | 4 | 5 | 4.0 | Week 1 |
| 4 | Shortened tracked link vs. full URL | 2 | 4 | 5 | 3.7 | Week 1 |
| 5 | Reminder frequency: 1x vs. 3x over 2 weeks | 4 | 3 | 4 | 3.7 | Week 2 |
| 6 | Incentive messaging (no-cost visit mention) | 3 | 3 | 5 | 3.7 | Week 2 |
| 7 | Spanish vs. English SMS for bilingual segment | 4 | 4 | 3 | 3.7 | Week 2 |
| 8 | Voice AI script tone: empathetic vs. direct | 5 | 3 | 3 | 3.7 | Week 3 |
| 9 | Multi-touch sequencing: SMS-then-call vs. SMS-only | 5 | 3 | 2 | 3.3 | Week 3 |
| 10 | Agentic AI escalation threshold tuning | 5 | 2 | 2 | 3.0 | Week 4 |
| 11 | Mail vs. digital-first for low-tech-literacy segment | 3 | 3 | 2 | 2.7 | Week 4 |
| 12 | Pre-call FAQ chatbot vs. no chatbot before handoff | 4 | 2 | 2 | 2.7 | Week 4 |

High-Ease, high-Confidence tests launch first because they de-risk quickly and free up analyst bandwidth; lower-Ease agentic AI tests are sequenced later, once their QA feedback loop is in place, rather than rushed to hit a launch-cadence quota.

## 7. From This Test to Scaled Agentic AI Outreach

This test is intentionally simple — one channel, one metric, one guardrail — because a test-and-learn program has to prove its measurement infrastructure works before it can be trusted to guide something higher-stakes, like tuning an agentic AI voice or SMS agent talking to Medicare patients about their care. The same infrastructure built here — pre-registered hypotheses, power-calculated sample sizes, a hard guardrail rule, and an ICE-ranked intake queue — is what lets a QA feedback loop for AI-outreach products actually function: every AI-generated variant (a new dialogue script, a new escalation threshold, a new tone) enters the same intake queue, is held to the same guardrail discipline, and is only scaled once it clears a real statistical bar, not a subjective "sounds fine" review. That's the difference between an experimentation program that's decorative and one that actually controls what gets shipped to patients.
