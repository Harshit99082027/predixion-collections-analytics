"""
Recovery Agent Capacity and Promise-to-Pay Analyser
SIMULATED DATA ONLY. No real agent, borrower, or recovery data is used.
Fixed seed for reproducibility. Stdlib + pandas/numpy.

Simulates one month of collections activity: agents, assigned accounts,
contact attempts, promise-to-pay (PTP) creation and kept/broken outcomes.
Analyses where capacity is wasted and what actually predicts a kept PTP,
using SQL-style aggregation (groupby equivalents of GROUP BY in SQL).
Outputs are Power BI-ready flat CSVs.
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 21
rng = np.random.default_rng(SEED)
OUT = Path(__file__).parent

N_AGENTS = 60
N_ACCOUNTS = 12000

agents = pd.DataFrame({
    "agent_id": [f"AGT{101+i}" for i in range(N_AGENTS)],
    "experience_months": rng.integers(2, 49, N_AGENTS),
    "skill": rng.normal(0, 1, N_AGENTS),  # latent skill, drives kept rate
})
# Uneven allocation: some agents carry far more accounts than others
weights = rng.lognormal(0, 0.45, N_AGENTS)
weights = weights / weights.sum()

accounts = pd.DataFrame({
    "account_id": [f"ACC{200000+i}" for i in range(N_ACCOUNTS)],
    "agent_id": rng.choice(agents["agent_id"], N_ACCOUNTS, p=weights),
    "bucket": rng.choice(["1-30 DPD", "31-60 DPD", "61-90 DPD", "90+ DPD"],
                         N_ACCOUNTS, p=[0.42, 0.27, 0.18, 0.13]),
    "outstanding_inr": np.round(rng.lognormal(11.3, 0.7, N_ACCOUNTS), 0),
    "attempts": rng.choice([1, 2, 3, 4, 5, 6], N_ACCOUNTS,
                           p=[0.18, 0.24, 0.24, 0.17, 0.10, 0.07]),
    "contact_hour": rng.choice(range(9, 20), N_ACCOUNTS,
                               p=[.06, .10, .12, .11, .07, .06, .08, .10, .12, .11, .07]),
})
accounts = accounts.merge(agents, on="agent_id")
load = accounts.groupby("agent_id").size().rename("assigned_accounts")
accounts = accounts.join(load, on="agent_id")

# Contact probability falls as attempts rise (hard-to-reach residue)
p_contact = np.clip(0.78 - 0.09 * (accounts["attempts"] - 1), 0.15, 0.85)
accounts["contacted"] = rng.random(N_ACCOUNTS) < p_contact

# PTP given contact: easier in early buckets
bucket_ptp = {"1-30 DPD": 0.62, "31-60 DPD": 0.50, "61-90 DPD": 0.38, "90+ DPD": 0.26}
p_ptp = accounts["bucket"].map(bucket_ptp)
accounts["ptp_made"] = accounts["contacted"] & (rng.random(N_ACCOUNTS) < p_ptp)

# PTP kept: driven by bucket, agent skill, overload penalty above 260 accounts,
# and a prime contact window (10-12 and 17-19) when borrowers actually answer
# with intent. Overload is the capacity story.
prime = accounts["contact_hour"].isin([10, 11, 17, 18])
bucket_kept = {"1-30 DPD": 0.68, "31-60 DPD": 0.54, "61-90 DPD": 0.41, "90+ DPD": 0.28}
overload = np.clip((accounts["assigned_accounts"] - 260) / 220, 0, 0.30)
p_kept = (accounts["bucket"].map(bucket_kept)
          + 0.06 * accounts["skill"]
          + np.where(prime, 0.07, 0.0)
          - overload)
p_kept = np.clip(p_kept, 0.03, 0.95)
accounts["ptp_kept"] = accounts["ptp_made"] & (rng.random(N_ACCOUNTS) < p_kept)
accounts["recovered_inr"] = np.where(
    accounts["ptp_kept"],
    np.round(accounts["outstanding_inr"] * rng.uniform(0.25, 0.85, N_ACCOUNTS), 0), 0)
accounts["handle_minutes"] = np.round(
    accounts["attempts"] * rng.normal(4.2, 1.1, N_ACCOUNTS), 1)

accounts.drop(columns=["skill"]).to_csv(OUT / "simulated_collections_activity.csv", index=False)

# --- Agent scorecard (SQL-style GROUP BY agent) ---
scorecard = (accounts.groupby("agent_id")
             .agg(assigned=("account_id", "count"),
                  experience_months=("experience_months", "first"),
                  contact_rate_pct=("contacted", lambda x: round(100 * x.mean(), 1)),
                  ptps=("ptp_made", "sum"),
                  ptp_kept_rate_pct=("ptp_kept", lambda x: np.nan),
                  recovered_lakh=("recovered_inr", lambda x: round(x.sum() / 1e5, 2)),
                  handle_hours=("handle_minutes", lambda x: round(x.sum() / 60, 1)))
             .reset_index())
kept = (accounts[accounts["ptp_made"]].groupby("agent_id")["ptp_kept"]
        .mean().mul(100).round(1).rename("kept_rate"))
scorecard = scorecard.drop(columns=["ptp_kept_rate_pct"]).join(kept, on="agent_id")
scorecard["recovered_per_handle_hour_inr"] = (
    scorecard["recovered_lakh"] * 1e5 / scorecard["handle_hours"]).round(0)
scorecard = scorecard.sort_values("recovered_lakh", ascending=False)
scorecard.to_csv(OUT / "agent_scorecard.csv", index=False)

# --- Load band analysis: the capacity cliff ---
accounts["load_band"] = pd.cut(accounts["assigned_accounts"],
                               [0, 180, 260, 340, 10000],
                               labels=["<=180", "181-260", "261-340", "340+"])
load_band = (accounts[accounts["ptp_made"]].groupby("load_band", observed=True)
             .agg(ptps=("ptp_made", "sum"),
                  kept_rate_pct=("ptp_kept", lambda x: round(100 * x.mean(), 1)))
             .reset_index())
load_band.to_csv(OUT / "ptp_kept_by_agent_load.csv", index=False)

# --- Attempt and hour analysis ---
attempts = (accounts.groupby("attempts")
            .agg(accounts=("account_id", "count"),
                 contact_rate_pct=("contacted", lambda x: round(100 * x.mean(), 1)),
                 ptp_rate_pct=("ptp_made", lambda x: round(100 * x.mean(), 1)),
                 recovered_per_account_inr=("recovered_inr", lambda x: round(x.mean(), 0)))
            .reset_index())
attempts.to_csv(OUT / "attempt_economics.csv", index=False)

hours = (accounts[accounts["ptp_made"]].groupby("contact_hour")
         .agg(ptps=("ptp_made", "sum"),
              kept_rate_pct=("ptp_kept", lambda x: round(100 * x.mean(), 1)))
         .reset_index())
hours.to_csv(OUT / "ptp_kept_by_contact_hour.csv", index=False)

bucket_tbl = (accounts.groupby("bucket")
              .agg(accounts=("account_id", "count"),
                   ptp_rate_pct=("ptp_made", lambda x: round(100 * x.mean(), 1)),
                   recovered_lakh=("recovered_inr", lambda x: round(x.sum() / 1e5, 1)))
              .reindex(["1-30 DPD", "31-60 DPD", "61-90 DPD", "90+ DPD"]).reset_index())
bkept = (accounts[accounts["ptp_made"]].groupby("bucket")["ptp_kept"]
         .mean().mul(100).round(1).rename("kept_rate_pct"))
bucket_tbl = bucket_tbl.join(bkept, on="bucket")
bucket_tbl.to_csv(OUT / "bucket_ptp_summary.csv", index=False)

# --- Capacity forecast: agents needed if portfolio grows 30% at 260 cap ---
cap = 260
needed_now = int(np.ceil(N_ACCOUNTS / cap))
needed_growth = int(np.ceil(N_ACCOUNTS * 1.30 / cap))
overloaded_agents = int((load > cap).sum())
accounts_over_cap = int((load[load > cap] - cap).sum())

lb = load_band.set_index("load_band")["kept_rate_pct"]
overall_kept = 100 * accounts.loc[accounts["ptp_made"], "ptp_kept"].mean()
prime_kept = 100 * accounts.loc[accounts["ptp_made"] & prime, "ptp_kept"].mean()
offprime_kept = 100 * accounts.loc[accounts["ptp_made"] & ~prime, "ptp_kept"].mean()
att = attempts.set_index("attempts")
total_rec_cr = accounts["recovered_inr"].sum() / 1e7
top_decile_share = 100 * scorecard.head(6)["recovered_lakh"].sum() / scorecard["recovered_lakh"].sum()

# --- Action scenario (simulated): quantified impact at observed rates ---
avg_recovered_per_kept = accounts.loc[accounts["ptp_kept"], "recovered_inr"].mean()
overloaded_ptps = accounts[accounts["ptp_made"] & (accounts["assigned_accounts"] > cap)]
overloaded_kept_pct = 100 * overloaded_ptps["ptp_kept"].mean()
rebalance_extra_kept = round(len(overloaded_ptps)
                             * (lb.loc['181-260'] - overloaded_kept_pct) / 100)
rebalance_extra_lakh = rebalance_extra_kept * avg_recovered_per_kept / 1e5
offprime_ptps = accounts[accounts["ptp_made"] & ~prime]
prime_extra_kept = round(len(offprime_ptps) * (prime_kept - offprime_kept) / 100)
prime_extra_lakh = prime_extra_kept * avg_recovered_per_kept / 1e5
late_attempt_accounts = accounts[accounts["attempts"] >= 5]
extra_attempts_beyond_4 = int((late_attempt_accounts["attempts"] - 4).sum())
handle_hours_freed = (extra_attempts_beyond_4
                      * (accounts["handle_minutes"] / accounts["attempts"]).mean() / 60)
pd.DataFrame([
    {"scenario": "extra_kept_ptps_if_overloaded_at_181_260_kept_rate",
     "value": rebalance_extra_kept},
    {"scenario": "extra_recovery_lakh_rebalance_scenario",
     "value": round(rebalance_extra_lakh, 1)},
    {"scenario": "extra_kept_ptps_if_offprime_at_prime_kept_rate",
     "value": prime_extra_kept},
    {"scenario": "extra_recovery_lakh_prime_window_scenario",
     "value": round(prime_extra_lakh, 1)},
    {"scenario": "handle_hours_freed_capping_redials_at_4_attempts",
     "value": round(handle_hours_freed)},
]).to_csv(OUT / "action_scenario_summary.csv", index=False)

findings = f"""# Findings: Recovery Agent Capacity and Promise-to-Pay Analyser

Data note: every number below comes from simulated collections activity
generated in this script with seed {SEED}. No real agent or borrower data
is used.

Scope simulated: {N_AGENTS} agents, {N_ACCOUNTS:,} assigned accounts, one
month of attempts, contacts, and promise-to-pay outcomes. Total simulated
recovery is Rs {total_rec_cr:.2f} crore and the overall PTP kept rate is
{overall_kept:.1f}%.

## What the numbers say

1. Capacity, not effort, is the binding constraint. Agents carrying up to
   260 accounts keep {lb.loc['181-260']:.1f}% of their PTPs, but agents
   loaded above 340 accounts keep only {lb.loc['340+']:.1f}%.
   {overloaded_agents} of {N_AGENTS} agents sit above the 260-account level,
   holding {accounts_over_cap:,} accounts above that cap between them.
   Rebalancing those accounts to under-loaded agents is a recovery gain that
   costs no new hiring, which is the first thing a Founder's Office review
   should ask for.

2. Attempt economics turn against you quickly. First-attempt accounts
   recover Rs {att.loc[1,'recovered_per_account_inr']:,.0f} per assigned
   account on average, while accounts on their sixth attempt recover
   Rs {att.loc[6,'recovered_per_account_inr']:,.0f} and contact rates fall
   from {att.loc[1,'contact_rate_pct']:.1f}% to
   {att.loc[6,'contact_rate_pct']:.1f}%. Past roughly four attempts, dialling
   the same number again is burning handle time that early-bucket accounts
   would convert at a far higher rate. The fix is channel switching
   (WhatsApp, IVR, field visit) rather than more calls.

3. When you call matters almost as much as who calls. PTPs taken in the
   10 AM to 12 PM and 5 PM to 7 PM windows are kept {prime_kept:.1f}% of
   the time against {offprime_kept:.1f}% outside them. Shifting agent
   shifts and dialler queues into those windows is a scheduling decision,
   not a headcount decision.

4. Recovery is concentrated. The top 6 agents (10% of the team) deliver
   {top_decile_share:.1f}% of recovered value. Before hiring, it is worth
   checking whether that gap is skill, bucket mix, or simply lighter loads,
   because each cause has a different fix: coaching, allocation, or
   rebalancing.

5. Capacity planning follows directly. At a 260-account cap per agent, the
   current {N_ACCOUNTS:,}-account portfolio needs {needed_now} agents and a
   30% larger portfolio needs {needed_growth}. Hiring to the cap rather
   than to average load is what protects the kept rate as the book grows.

## Action scenario (simulated, at observed rates)
Rebalancing the {accounts_over_cap:,} accounts above the 260 cap so
overloaded agents' PTPs keep at the observed 181-260 load-band rate
({lb.loc['181-260']:.1f}% versus {overloaded_kept_pct:.1f}% actual) is
worth about {rebalance_extra_kept} extra kept PTPs and about
Rs {rebalance_extra_lakh:,.1f} lakh of recovery at the average recovery
per kept PTP, with no new hiring. Shifting off-prime PTPs into the prime
windows at the observed prime kept rate is worth about
{prime_extra_kept} extra kept PTPs (about Rs {prime_extra_lakh:,.1f} lakh).
Capping redials at four attempts and switching channel frees about
{handle_hours_freed:,.0f} handle hours in the simulated month. These are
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
"""
(OUT / "findings.md").write_text(findings)
print(load_band.to_string(index=False))
print(attempts.to_string(index=False))
print(bucket_tbl.to_string(index=False))
print(f"overall kept {overall_kept:.1f}% prime {prime_kept:.1f}% off {offprime_kept:.1f}%")
print("Done. Outputs in", OUT)
