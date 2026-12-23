# Findings: Recovery Agent Capacity and Promise-to-Pay Analyser

Data note: every number below comes from simulated collections activity
generated in this script with seed 21. No real agent or borrower data
is used.

Scope simulated: 60 agents, 12,000 assigned accounts, one
month of attempts, contacts, and promise-to-pay outcomes. Total simulated
recovery is Rs 10.35 crore and the overall PTP kept rate is
52.8%.

## What the numbers say

1. Capacity, not effort, is the binding constraint. Agents carrying up to
   260 accounts keep 61.1% of their PTPs, but agents
   loaded above 340 accounts keep only 34.7%.
   16 of 60 agents sit above the 260-account level,
   holding 1,021 accounts above that cap between them.
   Rebalancing those accounts to under-loaded agents is a recovery gain that
   costs no new hiring, which is the first thing a Founder's Office review
   should ask for.

2. Attempt economics turn against you quickly. First-attempt accounts
   recover Rs 10,990 per assigned
   account on average, while accounts on their sixth attempt recover
   Rs 3,975 and contact rates fall
   from 77.5% to
   33.2%. Past roughly four attempts, dialling
   the same number again is burning handle time that early-bucket accounts
   would convert at a far higher rate. The fix is channel switching
   (WhatsApp, IVR, field visit) rather than more calls.

3. When you call matters almost as much as who calls. PTPs taken in the
   10 AM to 12 PM and 5 PM to 7 PM windows are kept 56.7% of
   the time against 49.6% outside them. Shifting agent
   shifts and dialler queues into those windows is a scheduling decision,
   not a headcount decision.

4. Recovery is concentrated. The top 6 agents (10% of the team) deliver
   15.7% of recovered value. Before hiring, it is worth
   checking whether that gap is skill, bucket mix, or simply lighter loads,
   because each cause has a different fix: coaching, allocation, or
   rebalancing.

5. Capacity planning follows directly. At a 260-account cap per agent, the
   current 12,000-account portfolio needs 47 agents and a
   30% larger portfolio needs 60. Hiring to the cap rather
   than to average load is what protects the kept rate as the book grows.

## Action scenario (simulated, at observed rates)
Rebalancing the 1,021 accounts above the 260 cap so
overloaded agents' PTPs keep at the observed 181-260 load-band rate
(61.1% versus 41.5% actual) is
worth about 295 extra kept PTPs and about
Rs 164.4 lakh of recovery at the average recovery
per kept PTP, with no new hiring. Shifting off-prime PTPs into the prime
windows at the observed prime kept rate is worth about
136 extra kept PTPs (about Rs 75.8 lakh).
Capping redials at four attempts and switching channel frees about
201 handle hours in the simulated month. These are
simulated scenario benchmarks at observed rates, not causal uplift claims.

## Outputs (Power BI-ready flat files)
- agent_scorecard.csv: assigned load, contact rate, PTP kept rate, recovery
  per handle hour by agent.
- ptp_kept_by_agent_load.csv: kept rate by agent load band.
- attempt_economics.csv: contact, PTP, and recovery per account by attempt.
- ptp_kept_by_contact_hour.csv: kept rate by hour of contact.
- bucket_ptp_summary.csv: PTP and kept rates by DPD bucket.
- action_scenario_summary.csv: quantified action scenarios at observed rates.
- simulated_collections_activity.csv: the simulated account-level activity.
