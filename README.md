# Patient Engagement A/B Test Design

**SMS vs. Email Reminder Cadence for Preventive Care Enrollment**

A self-directed portfolio project demonstrating experimentation program design for healthcare patient outreach: hypothesis framing, power/sample-size calculation, a two-proportion significance test, a guardrail metric, and a prioritization framework for sequencing concurrent test requests.

📄 **[Read the full case study (PDF)](case_study.pdf)**

## What's in this repo

| File | Contents |
|---|---|
| `case_study.md` / `case_study.pdf` | Full write-up: business problem, experiment design, stats plan, results, ICE prioritization rubric, and how this scales to QA for agentic AI outreach |
| `ab_test_analysis.py` | Reproducible analysis: power calculation, synthetic data simulation, two-proportion z-test, guardrail check, chart generation |
| `synthetic_patient_outreach.csv` | Simulated patient-level outcomes (no real patient data) |
| `results_summary.json` | Machine-readable results summary |
| `enrollment_by_arm.png` | Enrollment rate by arm with 95% confidence intervals |

## Note on data

All patient data in this project is **synthetic**, generated with a fixed random seed (42) for reproducibility. No real patient information was used at any point. The statistical methodology mirrors how I would design and run this experiment in a live outreach program — sample size and power calculated using the same normal-approximation method as [Evan Miller's A/B test sample size calculator](https://www.evanmiller.org/ab-testing/sample-size.html), significance testing via `statsmodels`, and a hard guardrail rule on opt-out/complaint rate.

## Reproduce it

```bash
pip install pandas numpy scipy statsmodels matplotlib
python3 ab_test_analysis.py
```

## Author

Katianna Koulakis, MPH, CPH — [LinkedIn](https://www.linkedin.com/in/katianna-parisis)
