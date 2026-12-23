# Recovery Agent Capacity and Promise-to-Pay Analyser

## Simulated data disclaimer
All data in this project is simulated in Python with a fixed seed (21). No
real agent, borrower, or recovery data is used. The simulation encodes
plausible collections mechanics (contact decay by attempt, bucket-wise
promise-to-pay behaviour, an overload penalty) so the analysis approach can
be judged on its logic.

## What this project does
It simulates one month of BFSI collections activity: 60 recovery agents,
12,000 assigned accounts across four DPD buckets, contact attempts,
promise-to-pay (PTP) creation, and kept versus broken outcomes. It then
asks the Founder's Office question: is recovery limited by effort, by
capacity allocation, or by when and how accounts are worked?

## Method
- Account-level activity table with agent load, attempt count, contact
  hour, bucket, PTP outcome, recovered amount, and handle time.
- SQL-style aggregation (groupby) builds an agent scorecard, PTP kept rate
  by agent load band, attempt economics, kept rate by contact hour, and a
  bucket summary.
- Capacity planning converts the load band where kept rate breaks into a
  per-agent account cap and a hiring number for portfolio growth.
- Outputs are flat, Power BI-ready CSVs suitable for an operations
  dashboard.

## Key findings (simulated numbers)
- Overall PTP kept rate is 52.8% on Rs 10.35 crore simulated recovery, but
  it is really two numbers: agents carrying up to 260 accounts keep 61.1%
  of PTPs, while agents above 340 accounts keep only 34.7%. Sixteen of 60
  agents sit above the 260 level, holding 1,021 accounts above that cap.
  Rebalancing is a recovery gain with no new hiring.
- Attempt economics decay fast: recovery per assigned account falls from
  Rs 10,990 on first attempt to Rs 3,975 on the sixth, and contact rate
  from 77.5% to 33.2%. Past about four attempts, channel switching beats
  redialling.
- PTPs taken in the 10 AM to 12 PM and 5 PM to 7 PM windows are kept 56.7%
  of the time versus 49.6% outside them, so shift and dialler scheduling is
  a recovery lever that costs nothing.
- At a 260-account cap, the 12,000-account book needs 47 agents and a 30%
  larger book needs 60, which turns a vague hiring ask into a number tied
  to protecting the kept rate.

- Action scenario (simulated, at observed rates): rebalancing accounts
  above the 260 cap so overloaded PTPs keep at the 181-260 band rate is
  worth about 295 extra kept PTPs and about Rs 164.4 lakh recovery with no
  new hiring; shifting off-prime PTPs into prime windows is worth about
  136 extra kept PTPs; capping redials at four attempts frees about 201
  handle hours in the simulated month.

## How I would explain it in an interview
"I wanted to test whether recovery is an effort problem or an allocation
problem, so I simulated agent-level activity with an overload effect and
then looked for where the kept rate breaks. It breaks at load, not at
effort: past roughly 260 accounts per agent the PTP kept rate falls away,
which means adding accounts to the same team destroys value quietly. The
two cheapest fixes are rebalancing load and moving contact attempts into
the windows where promises actually get kept. On real data I would be
careful about causality: good agents often get harder buckets, so I would
compare kept rates within bucket and control for account mix before
ranking agents, and I would validate the cap on a second month before
recommending it as policy."

## Files
- agent_capacity_ptp_analyser.py: simulation plus analysis, fixed seed.
- findings.md: full findings with computed numbers.
- agent_scorecard.csv, ptp_kept_by_agent_load.csv, attempt_economics.csv,
  ptp_kept_by_contact_hour.csv, bucket_ptp_summary.csv: summary outputs.
- action_scenario_summary.csv: quantified action scenarios at observed rates.
- simulated_collections_activity.csv: simulated account-level activity.
