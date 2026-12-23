# Collections Roll-Rate and Cure-Rate Vintage Monitor

## Simulated data disclaimer
All data in this project is simulated in Python with a fixed seed (42). No
real borrower, lender, or portfolio data is used. The simulation is built to
behave like a BFSI retail collections portfolio so the method and the
interpretation transfer to real data.

## What this project does
It simulates 18,000 loans (Rs 241.2 crore principal) across 12 origination
vintages in 2025, salaried and self-employed segments, and three products
(personal loan, credit card, consumer durable). Each loan moves monthly
between five DPD buckets (Current, 1-30, 31-60, 61-90, 90+) using
segment-specific transition probabilities, with later vintages carrying
slightly weaker origination quality. It then runs collections analytics on
that panel: roll rates, cure rates, and vintage analysis.

## Method
- Loan-month panel built in pandas, next-month bucket derived with a
  groupby shift, the equivalent of a SQL LAG window function.
- Roll-rate matrix and cure rates computed with SQL-style aggregation
  (groupby counts normalised by row), split by segment.
- Vintage curves track the cumulative share of each origination month ever
  reaching 90+ DPD at months on book (MOB) 3, 6, and 9, so vintages are
  compared at equal age.
- Outputs are flat CSVs designed as Power BI-ready tables: one row per
  bucket pair, segment, or vintage, with no merged cells or totals rows.

## Key findings (simulated numbers)
- Cure rates collapse as buckets deepen: 51.6% of 1-30 DPD accounts cure to
  Current next month, against 24.0% from 31-60 DPD and 6.9% from 61-90 DPD.
  Early-bucket effort buys about 7.4x the cure probability of late-bucket
  effort.
- Self-employed borrowers cure at 44.3% from 1-30 DPD versus 57.9% for
  salaried, and 38.5% of their 31-60 DPD accounts roll to 61+ DPD versus
  27.6% for salaried, so one playbook for both segments misallocates effort.
- H2 2025 vintages reach 90+ DPD faster at the same age: 3.30% ever 90+ by
  MOB 6 on average versus 2.58% for H1 vintages. Equal-age vintage
  comparison separates an underwriting problem from a collections problem.
- Action scenario (simulated, at observed rates): front-loading hours into
  1-30 DPD yields 516 expected cures per 1,000 accounts worked versus 69
  from 61-90 DPD; a separate self-employed playbook targets 223 excess
  forward rolls versus the salaried rate, and tightening
  H2 origination review targets 64 excess loans reaching 90+ DPD by MOB 6
  versus the H1 rate, about Rs 0.86 crore of principal.
- 90+ DPD is near-absorbing, with 83.4% of accounts still there next month,
  which argues for settlement economics over reminder intensity in that
  bucket.

## How I would explain it in an interview
"I built this to answer where collections effort actually pays. I simulated
a loan-level panel because I do not have access to a real lender book, and
I want to be upfront about that. The method is the real part: bucket
transition matrices for roll and cure rates, and vintage curves at equal
months on book. The insight I would defend is that cure probability falls
off a cliff after 30 DPD, so in a real portfolio I would check whether
agent capacity is weighted to the first bucket, and I would use the vintage
view to tell the founder whether rising delinquency is an origination issue
or a collections execution issue, because the fix and the owner are
different. On real data the first things I would validate are the bucket
definitions against the lender MIS, whether cure means full arrears cleared
or one EMI paid, and whether restructured accounts are excluded."

## Files
- roll_rate_vintage_monitor.py: simulation plus analysis, fixed seed.
- findings.md: full findings with computed numbers.
- roll_rate_matrix_pct.csv, roll_cure_summary.csv,
  vintage_curve_90plus.csv, product_90plus_summary.csv: summary outputs.
- action_scenario_summary.csv: quantified action scenarios at observed rates.
- simulated_loan_panel_sample.csv: 2,000-row extract of the simulated loan-month panel (full 180,000-row panel regenerates when the script runs).
