# Findings: Collections Roll-Rate and Cure-Rate Vintage Monitor

Data note: every number below comes from simulated loan-level data generated
in this script with seed 42. It is not real portfolio data.

Portfolio simulated: 18,000 loans, Rs 241.2 crore principal,
12 origination vintages (Jan to Dec 2025), each tracked for 9 months
on book across five DPD buckets.

## What the numbers say

1. The cure window closes fast. An account in 1-30 DPD cures back to Current
   next month 51.6% of the time,
   but from 31-60 DPD that falls to 24.0%
   and from 61-90 DPD to just 6.9%.
   Collections effort spent in the first bucket buys roughly
   7.4x
   the cure probability of the same effort two buckets later, so early-bucket
   intensity is where agent hours should go first.

2. Self-employed borrowers are a different risk, not just a worse one. Their
   1-30 DPD cure rate is 44.3%
   against 57.9% for salaried,
   and 38.5% of their
   31-60 DPD accounts roll to 61+ DPD versus
   27.6% for salaried.
   A single collections playbook for both segments wastes the salaried cure
   advantage and under-serves the segment that actually drives forward roll.

3. Recent vintages are deteriorating at the same age, which points at
   origination quality rather than collections execution. By month 6 on book,
   H1 2025 vintages averaged 2.58% of loans ever reaching 90+ DPD, while
   H2 2025 vintages averaged 3.30%. The worst vintage is 2025-10
   at 3.94% by MOB 6 against 2025-01
   at 2.01%. Comparing vintages at equal MOB is
   what separates an underwriting problem from a collections problem.

4. 90+ DPD is close to absorbing: 83.4% of
   accounts in 90+ DPD are still there next month. Recovery strategy for that
   bucket should be settlement and legal-route economics, not reminder
   intensity, because the monthly cure probability is too small to staff
   against.

## Action scenario (simulated, at observed rates)
Front-loading agent hours into 1-30 DPD instead of 61-90 DPD is worth
516 expected cures per 1,000 accounts worked against
69 at the observed cure rates. A separate self-employed
playbook targets 223 excess forward rolls from 31-60 DPD
versus the salaried roll rate over the simulated panel. Tightening H2
origination review targets 64 excess loans reaching 90+ DPD
by MOB 6 versus the H1 rate, representing about
Rs 0.86 crore of principal. These are simulated
scenario benchmarks at observed rates, not causal uplift claims.

## Outputs (Power BI-ready flat files)
- roll_rate_matrix_pct.csv: full bucket-to-bucket transition matrix in percent.
- roll_cure_summary.csv: cure and roll-forward rates by segment.
- vintage_curve_90plus.csv: percent ever 90+ DPD by MOB 3, 6, 9 per vintage.
- product_90plus_summary.csv: product-level 90+ incidence by MOB 9.
- action_scenario_summary.csv: quantified action scenarios at observed rates.
- simulated_loan_panel_sample.csv: 2,000-row extract of the simulated loan-month panel (full 180,000-row panel regenerates when the script runs).
