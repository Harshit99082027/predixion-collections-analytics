"""
Collections Roll-Rate and Cure-Rate Vintage Monitor
SIMULATED DATA ONLY. No real borrower, lender, or portfolio data is used.
Fixed seed for reproducibility. Stdlib + pandas/numpy.

Simulates loan-level monthly DPD bucket movement for a BFSI retail portfolio,
then computes roll rates, cure rates, and vintage curves using SQL-style
aggregation (groupby equivalents of GROUP BY / SUM / COUNT in SQL).
Outputs are Power BI-ready flat CSVs.
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 42
rng = np.random.default_rng(SEED)
OUT = Path(__file__).parent

BUCKETS = ["Current", "1-30 DPD", "31-60 DPD", "61-90 DPD", "90+ DPD"]

# Monthly transition probabilities by segment. Rows = from-bucket, cols = to-bucket.
# Self-employed borrowers roll forward faster and cure slower by design.
TRANS = {
    "Salaried": np.array([
        [0.965, 0.030, 0.004, 0.001, 0.000],
        [0.620, 0.240, 0.115, 0.020, 0.005],
        [0.340, 0.180, 0.250, 0.185, 0.045],
        [0.150, 0.090, 0.160, 0.320, 0.280],
        [0.040, 0.030, 0.050, 0.100, 0.780],
    ]),
    "Self-employed": np.array([
        [0.940, 0.050, 0.008, 0.002, 0.000],
        [0.480, 0.300, 0.170, 0.040, 0.010],
        [0.220, 0.150, 0.270, 0.280, 0.080],
        [0.080, 0.060, 0.120, 0.340, 0.400],
        [0.020, 0.020, 0.040, 0.080, 0.840],
    ]),
}

N_LOANS = 18000
VINTAGES = pd.period_range("2025-01", "2025-12", freq="M")  # origination months
MOB_MAX = 9  # months on book observed per loan

loans = pd.DataFrame({
    "loan_id": np.arange(1, N_LOANS + 1),
    "vintage": rng.choice(VINTAGES.astype(str), N_LOANS),
    "segment": rng.choice(["Salaried", "Self-employed"], N_LOANS, p=[0.62, 0.38]),
    "product": rng.choice(["Personal loan", "Credit card", "Consumer durable"],
                          N_LOANS, p=[0.45, 0.35, 0.20]),
    "principal_inr": np.round(rng.lognormal(mean=11.6, sigma=0.65, size=N_LOANS), -2),
})
# Later vintages are slightly weaker (simulated underwriting loosening in H2):
# a risk multiplier that shifts probability mass toward worse buckets.
loans["vintage_risk"] = loans["vintage"].map(
    {str(v): 1.0 + 0.035 * i for i, v in enumerate(VINTAGES)})

records = []
for _, loan in loans.iterrows():
    base = TRANS[loan["segment"]]
    state = 0
    for mob in range(MOB_MAX + 1):
        records.append((loan["loan_id"], loan["vintage"], loan["segment"],
                        loan["product"], loan["principal_inr"], mob, BUCKETS[state]))
        probs = base[state].copy()
        # Apply vintage risk: move mass from cure/stay to roll-forward
        shift = min(0.06, 0.02 * (loan["vintage_risk"] - 1.0) * 10)
        if state < 4 and shift > 0:
            take = min(shift, probs[0] * 0.5) if state > 0 else min(shift, probs[0] * 0.05)
            probs[0] -= take
            probs[min(state + 1, 4)] += take
        probs = probs / probs.sum()
        state = rng.choice(5, p=probs)

panel = pd.DataFrame(records, columns=["loan_id", "vintage", "segment", "product",
                                       "principal_inr", "mob", "bucket"])
panel = panel.sort_values(["loan_id", "mob"])
panel["next_bucket"] = panel.groupby("loan_id")["bucket"].shift(-1)
transitions = panel.dropna(subset=["next_bucket"]).copy()

# --- Roll-rate / cure-rate matrix (SQL-style: GROUP BY bucket, next_bucket) ---
matrix = (transitions.groupby(["bucket", "next_bucket"]).size().unstack(fill_value=0)
          .reindex(index=BUCKETS, columns=BUCKETS, fill_value=0))
matrix_pct = (matrix.div(matrix.sum(axis=1), axis=0) * 100).round(2)
matrix_pct.to_csv(OUT / "roll_rate_matrix_pct.csv")

def rate(df, from_b, to_list):
    sub = df[df["bucket"] == from_b]
    return 100 * sub["next_bucket"].isin(to_list).mean()

summary_rows = []
for seg in ["All", "Salaried", "Self-employed"]:
    d = transitions if seg == "All" else transitions[transitions["segment"] == seg]
    summary_rows.append({
        "segment": seg,
        "cure_rate_1_30_to_current_pct": round(rate(d, "1-30 DPD", ["Current"]), 2),
        "cure_rate_31_60_to_current_pct": round(rate(d, "31-60 DPD", ["Current"]), 2),
        "cure_rate_61_90_to_current_pct": round(rate(d, "61-90 DPD", ["Current"]), 2),
        "roll_forward_1_30_to_31plus_pct": round(rate(d, "1-30 DPD", BUCKETS[2:]), 2),
        "roll_forward_31_60_to_61plus_pct": round(rate(d, "31-60 DPD", BUCKETS[3:]), 2),
        "roll_to_90plus_from_61_90_pct": round(rate(d, "61-90 DPD", ["90+ DPD"]), 2),
        "stay_90plus_pct": round(rate(d, "90+ DPD", ["90+ DPD"]), 2),
    })
summary = pd.DataFrame(summary_rows)
summary.to_csv(OUT / "roll_cure_summary.csv", index=False)

# --- Vintage curves: cumulative share ever reaching 90+ DPD by MOB ---
first90 = (panel[panel["bucket"] == "90+ DPD"].groupby("loan_id")["mob"].min()
           .rename("first_90_mob"))
vint = loans.set_index("loan_id").join(first90)
curve_rows = []
for v, g in vint.groupby("vintage"):
    row = {"vintage": v, "loans": len(g),
           "principal_cr_inr": round(g["principal_inr"].sum() / 1e7, 2)}
    for mob in [3, 6, 9]:
        row[f"pct_90plus_by_mob{mob}"] = round(100 * (g["first_90_mob"] <= mob).mean(), 2)
    curve_rows.append(row)
vintage_curve = pd.DataFrame(curve_rows)
vintage_curve.to_csv(OUT / "vintage_curve_90plus.csv", index=False)

# --- Product cut at MOB 9 ---
prod = (vint.groupby("product")
        .apply(lambda g: pd.Series({
            "loans": len(g),
            "pct_ever_90plus_by_mob9": round(100 * (g["first_90_mob"] <= 9).mean(), 2),
            "principal_cr_inr": round(g["principal_inr"].sum() / 1e7, 2)}))
        .reset_index())
prod.to_csv(OUT / "product_90plus_summary.csv", index=False)

panel.head(2000).to_csv(OUT / "simulated_loan_panel_sample.csv", index=False)

# --- Findings with computed numbers ---
s = summary.set_index("segment")
h1 = vintage_curve.iloc[:6]["pct_90plus_by_mob6"].mean()
h2 = vintage_curve.iloc[6:]["pct_90plus_by_mob6"].mean()
worst_v = vintage_curve.loc[vintage_curve["pct_90plus_by_mob6"].idxmax()]
best_v = vintage_curve.loc[vintage_curve["pct_90plus_by_mob6"].idxmin()]
total_cr = loans["principal_inr"].sum() / 1e7

# --- Action scenario (simulated): quantified impact at observed rates ---
# Cures expected per 1,000 accounts worked in each bucket, at observed cure rates.
cures_per_1000_early = round(s.loc['All', 'cure_rate_1_30_to_current_pct'] * 10)
cures_per_1000_late = round(s.loc['All', 'cure_rate_61_90_to_current_pct'] * 10)
# Excess self-employed forward rolls from 31-60 DPD versus the salaried rate,
# over the simulated loan-months observed in that bucket.
se_31_60 = transitions[(transitions["segment"] == "Self-employed")
                       & (transitions["bucket"] == "31-60 DPD")]
excess_se_rolls = round(len(se_31_60) * (
    s.loc['Self-employed', 'roll_forward_31_60_to_61plus_pct']
    - s.loc['Salaried', 'roll_forward_31_60_to_61plus_pct']) / 100)
# Excess H2 loans reaching 90+ DPD by MOB 6 versus the H1 rate, and the
# principal they represent at the H2 average loan size.
h2_loans = int(vintage_curve.iloc[6:]["loans"].sum())
excess_90_loans = round(h2_loans * (h2 - h1) / 100)
excess_90_principal_cr = (excess_90_loans
                          * vintage_curve.iloc[6:]["principal_cr_inr"].sum() / h2_loans)
pd.DataFrame([
    {"scenario": "cures_per_1000_worked_1_30_dpd", "value": cures_per_1000_early},
    {"scenario": "cures_per_1000_worked_61_90_dpd", "value": cures_per_1000_late},
    {"scenario": "excess_self_employed_forward_rolls_vs_salaried_rate",
     "value": excess_se_rolls},
    {"scenario": "excess_h2_loans_90plus_by_mob6_vs_h1_rate", "value": excess_90_loans},
    {"scenario": "excess_h2_principal_cr_inr", "value": round(excess_90_principal_cr, 2)},
]).to_csv(OUT / "action_scenario_summary.csv", index=False)

findings = f"""# Findings: Collections Roll-Rate and Cure-Rate Vintage Monitor

Data note: every number below comes from simulated loan-level data generated
in this script with seed {SEED}. It is not real portfolio data.

Portfolio simulated: {N_LOANS:,} loans, Rs {total_cr:,.1f} crore principal,
12 origination vintages (Jan to Dec 2025), each tracked for {MOB_MAX} months
on book across five DPD buckets.

## What the numbers say

1. The cure window closes fast. An account in 1-30 DPD cures back to Current
   next month {s.loc['All','cure_rate_1_30_to_current_pct']:.1f}% of the time,
   but from 31-60 DPD that falls to {s.loc['All','cure_rate_31_60_to_current_pct']:.1f}%
   and from 61-90 DPD to just {s.loc['All','cure_rate_61_90_to_current_pct']:.1f}%.
   Collections effort spent in the first bucket buys roughly
   {s.loc['All','cure_rate_1_30_to_current_pct']/s.loc['All','cure_rate_61_90_to_current_pct']:.1f}x
   the cure probability of the same effort two buckets later, so early-bucket
   intensity is where agent hours should go first.

2. Self-employed borrowers are a different risk, not just a worse one. Their
   1-30 DPD cure rate is {s.loc['Self-employed','cure_rate_1_30_to_current_pct']:.1f}%
   against {s.loc['Salaried','cure_rate_1_30_to_current_pct']:.1f}% for salaried,
   and {s.loc['Self-employed','roll_forward_31_60_to_61plus_pct']:.1f}% of their
   31-60 DPD accounts roll to 61+ DPD versus
   {s.loc['Salaried','roll_forward_31_60_to_61plus_pct']:.1f}% for salaried.
   A single collections playbook for both segments wastes the salaried cure
   advantage and under-serves the segment that actually drives forward roll.

3. Recent vintages are deteriorating at the same age, which points at
   origination quality rather than collections execution. By month 6 on book,
   H1 2025 vintages averaged {h1:.2f}% of loans ever reaching 90+ DPD, while
   H2 2025 vintages averaged {h2:.2f}%. The worst vintage is {worst_v['vintage']}
   at {worst_v['pct_90plus_by_mob6']:.2f}% by MOB 6 against {best_v['vintage']}
   at {best_v['pct_90plus_by_mob6']:.2f}%. Comparing vintages at equal MOB is
   what separates an underwriting problem from a collections problem.

4. 90+ DPD is close to absorbing: {s.loc['All','stay_90plus_pct']:.1f}% of
   accounts in 90+ DPD are still there next month. Recovery strategy for that
   bucket should be settlement and legal-route economics, not reminder
   intensity, because the monthly cure probability is too small to staff
   against.

## Action scenario (simulated, at observed rates)
Front-loading agent hours into 1-30 DPD instead of 61-90 DPD is worth
{cures_per_1000_early} expected cures per 1,000 accounts worked against
{cures_per_1000_late} at the observed cure rates. A separate self-employed
playbook targets {excess_se_rolls} excess forward rolls from 31-60 DPD
versus the salaried roll rate over the simulated panel. Tightening H2
origination review targets {excess_90_loans} excess loans reaching 90+ DPD
by MOB 6 versus the H1 rate, representing about
Rs {excess_90_principal_cr:.2f} crore of principal. These are simulated
scenario benchmarks at observed rates, not causal uplift claims.

## Outputs (Power BI-ready flat files)
- roll_rate_matrix_pct.csv: full bucket-to-bucket transition matrix in percent.
- roll_cure_summary.csv: cure and roll-forward rates by segment.
- vintage_curve_90plus.csv: percent ever 90+ DPD by MOB 3, 6, 9 per vintage.
- product_90plus_summary.csv: product-level 90+ incidence by MOB 9.
- action_scenario_summary.csv: quantified action scenarios at observed rates.
- simulated_loan_panel_sample.csv: 2,000-row extract of the simulated loan-month panel (full 180,000-row panel regenerates when the script runs).
"""
(OUT / "findings.md").write_text(findings)
print(summary.to_string(index=False))
print(vintage_curve.to_string(index=False))
print(prod.to_string(index=False))
print("Done. Outputs in", OUT)
