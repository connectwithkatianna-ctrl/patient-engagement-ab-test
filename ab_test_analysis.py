"""
Patient Engagement A/B Test Design: SMS vs. Email Reminder Cadence
for Preventive Care Enrollment

Author: Katianna Koulakis, MPH, CPH
Purpose: portfolio project demonstrating experimentation program design
         for healthcare patient outreach (synthetic data, real statistics)

This script:
  1. Computes the required sample size / power for the experiment
     (methodology matches Evan Miller's sample size calculator:
     https://www.evanmiller.org/ab-testing/sample-size.html)
  2. Simulates a synthetic patient-level dataset for two outreach arms
  3. Runs a two-proportion z-test on the primary metric (enrollment)
  4. Checks a guardrail metric (opt-out rate) for regression
  5. Produces a bar chart of enrollment rate by arm with 95% CIs
  6. Writes a JSON summary consumed by the case study write-up
"""

import json
import numpy as np
import pandas as pd
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    proportions_ztest,
    proportion_confint,
)
import matplotlib.pyplot as plt

RNG_SEED = 42
rng = np.random.default_rng(RNG_SEED)

# ---------------------------------------------------------------------------
# 1. EXPERIMENT PARAMETERS
# ---------------------------------------------------------------------------
# Control = Email reminder (current default outreach channel)
# Variant = SMS reminder
# Primary metric: wellness-visit enrollment rate within 14 days of reminder
# Guardrail metric: opt-out / complaint rate within the same window

BASELINE_ENROLLMENT_RATE = 0.08     # Email (control) — informed by typical
                                     # healthcare reminder campaign benchmarks
MDE_ABSOLUTE = 0.02                 # Minimum detectable effect: +2pp
ALPHA = 0.05                        # Significance threshold
POWER = 0.80                        # Target statistical power

BASELINE_OPTOUT_RATE = 0.015        # Email opt-out/complaint rate (guardrail)
TRUE_OPTOUT_LIFT = 0.001            # Small, intentionally non-significant
                                     # bump simulated for SMS (guardrail check)

# ---------------------------------------------------------------------------
# 2. SAMPLE SIZE / POWER CALCULATION
# ---------------------------------------------------------------------------
# Effect size (Cohen's h) between two proportions, consistent with the
# normal-approximation method Evan Miller's calculator uses.

p1 = BASELINE_ENROLLMENT_RATE
p2 = BASELINE_ENROLLMENT_RATE + MDE_ABSOLUTE
effect_size_h = 2 * np.arcsin(np.sqrt(p2)) - 2 * np.arcsin(np.sqrt(p1))

power_analysis = NormalIndPower()
n_per_arm = power_analysis.solve_power(
    effect_size=abs(effect_size_h),
    alpha=ALPHA,
    power=POWER,
    ratio=1.0,
    alternative="two-sided",
)
n_per_arm = int(np.ceil(n_per_arm))

print(f"Required sample size per arm: {n_per_arm:,}")
print(f"Total required sample size:   {n_per_arm * 2:,}")

# ---------------------------------------------------------------------------
# 3. SIMULATE SYNTHETIC PATIENT-LEVEL DATA
# ---------------------------------------------------------------------------
# Enroll ~5% more patients per arm than the minimum required, mirroring how
# a real test would slightly overshoot the calculated minimum in practice.

N_PER_ARM = int(n_per_arm * 1.05)

TRUE_EMAIL_ENROLL_RATE = BASELINE_ENROLLMENT_RATE
TRUE_SMS_ENROLL_RATE = BASELINE_ENROLLMENT_RATE + 0.023  # true lift slightly
                                                            # above MDE so the
                                                            # simulated test
                                                            # reads as a win

records = []
for arm, true_enroll_rate, true_optout_rate in [
    ("email_control", TRUE_EMAIL_ENROLL_RATE, BASELINE_OPTOUT_RATE),
    ("sms_variant", TRUE_SMS_ENROLL_RATE, BASELINE_OPTOUT_RATE + TRUE_OPTOUT_LIFT),
]:
    enrolled = rng.binomial(1, true_enroll_rate, N_PER_ARM)
    opted_out = rng.binomial(1, true_optout_rate, N_PER_ARM)
    for i in range(N_PER_ARM):
        records.append(
            {
                "patient_id": f"{arm}_{i:05d}",
                "arm": arm,
                "enrolled": enrolled[i],
                "opted_out": opted_out[i],
            }
        )

df = pd.DataFrame(records)
df.to_csv("./synthetic_patient_outreach.csv", index=False)
print(f"\nSimulated dataset saved: {len(df):,} rows ({N_PER_ARM:,} per arm)")

# ---------------------------------------------------------------------------
# 4. PRIMARY METRIC: TWO-PROPORTION Z-TEST (enrollment rate)
# ---------------------------------------------------------------------------
control = df[df.arm == "email_control"]
variant = df[df.arm == "sms_variant"]

count = np.array([variant.enrolled.sum(), control.enrolled.sum()])
nobs = np.array([len(variant), len(control)])

z_stat, p_value = proportions_ztest(count, nobs, alternative="two-sided")

rate_control = control.enrolled.mean()
rate_variant = variant.enrolled.mean()
lift_abs = rate_variant - rate_control
lift_rel = lift_abs / rate_control

ci_control_low, ci_control_high = proportion_confint(
    control.enrolled.sum(), len(control), alpha=0.05, method="wilson"
)
ci_variant_low, ci_variant_high = proportion_confint(
    variant.enrolled.sum(), len(variant), alpha=0.05, method="wilson"
)

print("\n--- PRIMARY METRIC: Wellness-Visit Enrollment Rate ---")
print(f"Email (control):  {rate_control:.4f}  95% CI [{ci_control_low:.4f}, {ci_control_high:.4f}]")
print(f"SMS (variant):     {rate_variant:.4f}  95% CI [{ci_variant_low:.4f}, {ci_variant_high:.4f}]")
print(f"Absolute lift:     {lift_abs:+.4f} ({lift_rel:+.1%} relative)")
print(f"z-statistic:       {z_stat:.3f}")
print(f"p-value:           {p_value:.5f}")
print(f"Significant at α={ALPHA}: {p_value < ALPHA}")

# ---------------------------------------------------------------------------
# 5. GUARDRAIL METRIC: TWO-PROPORTION Z-TEST (opt-out rate)
# ---------------------------------------------------------------------------
g_count = np.array([variant.opted_out.sum(), control.opted_out.sum()])
g_nobs = np.array([len(variant), len(control)])
g_z_stat, g_p_value = proportions_ztest(g_count, g_nobs, alternative="two-sided")

optout_control = control.opted_out.mean()
optout_variant = variant.opted_out.mean()

print("\n--- GUARDRAIL METRIC: Opt-Out / Complaint Rate ---")
print(f"Email (control):  {optout_control:.4f}")
print(f"SMS (variant):     {optout_variant:.4f}")
print(f"p-value:           {g_p_value:.5f}")
print(f"Guardrail breached at α={ALPHA}: {g_p_value < ALPHA}")

# ---------------------------------------------------------------------------
# 6. CHART: Enrollment rate by arm with 95% CI error bars
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6, 5))

arms = ["Email\n(control)", "SMS\n(variant)"]
rates = [rate_control, rate_variant]
errors_low = [rate_control - ci_control_low, rate_variant - ci_variant_low]
errors_high = [ci_control_high - rate_control, ci_variant_high - rate_variant]

bars = ax.bar(arms, rates, yerr=[errors_low, errors_high], capsize=8,
              color=["#8A8F98", "#2F6FED"], width=0.5)

for bar, rate, err_high in zip(bars, rates, errors_high):
    ax.text(bar.get_x() + bar.get_width() / 2, rate + err_high + 0.008, f"{rate:.1%}",
            ha="center", fontsize=11, fontweight="bold")

ax.set_ylabel("Wellness-Visit Enrollment Rate", fontsize=11)
ax.set_title("Enrollment Rate by Outreach Arm (95% CI)", fontsize=13, fontweight="bold")
ax.set_ylim(0, max(np.array(rates) + np.array(errors_high)) * 1.35)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

plt.tight_layout()
plt.savefig("./enrollment_by_arm.png", dpi=200)
print("\nChart saved: charts/enrollment_by_arm.png")

# ---------------------------------------------------------------------------
# 7. SAVE SUMMARY FOR CASE STUDY
# ---------------------------------------------------------------------------
summary = {
    "n_per_arm_required": n_per_arm,
    "n_per_arm_simulated": N_PER_ARM,
    "baseline_enrollment_rate": BASELINE_ENROLLMENT_RATE,
    "mde_absolute": MDE_ABSOLUTE,
    "alpha": ALPHA,
    "power": POWER,
    "results": {
        "rate_control": round(rate_control, 4),
        "rate_variant": round(rate_variant, 4),
        "ci_control": [round(ci_control_low, 4), round(ci_control_high, 4)],
        "ci_variant": [round(ci_variant_low, 4), round(ci_variant_high, 4)],
        "lift_abs": round(lift_abs, 4),
        "lift_rel": round(lift_rel, 4),
        "z_stat": round(float(z_stat), 3),
        "p_value": round(float(p_value), 5),
        "significant": bool(p_value < ALPHA),
    },
    "guardrail": {
        "optout_control": round(optout_control, 4),
        "optout_variant": round(optout_variant, 4),
        "p_value": round(float(g_p_value), 5),
        "breached": bool(g_p_value < ALPHA),
    },
}

with open("./results_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

print("\nResults summary saved: data/results_summary.json")
