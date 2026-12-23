"""
Lender MIS Exception and Reconciliation Checker
SIMULATED DATA ONLY. No real lender file or borrower data is used.
Fixed seed for reproducibility. Stdlib + pandas/numpy.

Simulates two snapshots of the same BFSI collections portfolio: the lender
MIS file and the internal collections system. Injects realistic break types,
then reconciles account by account using SQL-style joins and aggregation
(pandas merge/groupby equivalents of FULL OUTER JOIN and GROUP BY).
Outputs are Power BI-ready flat CSVs.
"""
import numpy as np
import pandas as pd
from pathlib import Path

SEED = 7
rng = np.random.default_rng(SEED)
OUT = Path(__file__).parent

N = 8500
LENDERS = ["Lender A (NBFC)", "Lender B (Bank)", "Lender C (Fintech)"]
PRODUCTS = ["Personal loan", "Credit card", "Consumer durable", "Two-wheeler loan"]

internal = pd.DataFrame({
    "account_id": [f"ACC{100000+i}" for i in range(N)],
    "lender": rng.choice(LENDERS, N, p=[0.45, 0.35, 0.20]),
    "product": rng.choice(PRODUCTS, N, p=[0.40, 0.30, 0.18, 0.12]),
    "outstanding_inr": np.round(rng.lognormal(11.4, 0.7, N), 0),
    "emi_due_inr": np.round(rng.lognormal(8.6, 0.55, N), 0),
    "dpd": rng.choice([0, 12, 27, 44, 58, 73, 95, 130], N,
                      p=[0.55, 0.13, 0.09, 0.07, 0.05, 0.04, 0.04, 0.03]),
    "status": "Active",
})
internal.loc[internal["dpd"] >= 90, "status"] = "NPA-watch"

# Build the lender MIS as a corrupted copy. Lender C file is simulated as a
# stale T+2 extract, so it carries systematically more breaks.
mis = internal.copy()
break_log = []

def pick(mask, frac):
    idx = np.where(mask)[0]
    return rng.choice(idx, size=int(len(idx) * frac), replace=False)

# 1. Amount mismatches (rounding / part-payment not reflected)
for lender, frac in [("Lender A (NBFC)", 0.012), ("Lender B (Bank)", 0.010),
                     ("Lender C (Fintech)", 0.045)]:
    idx = pick((mis["lender"] == lender).values, frac)
    mis.loc[idx, "outstanding_inr"] = np.round(
        mis.loc[idx, "outstanding_inr"] * rng.uniform(0.92, 1.08, len(idx)), 0)
    break_log += [(i, "amount_mismatch") for i in idx]

# 2. DPD mismatches (payment posted late in lender file)
for lender, frac in [("Lender A (NBFC)", 0.010), ("Lender B (Bank)", 0.008),
                     ("Lender C (Fintech)", 0.060)]:
    idx = pick((mis["lender"] == lender).values, frac)
    mis.loc[idx, "dpd"] = np.maximum(0, mis.loc[idx, "dpd"] + rng.choice([-30, -15, 15, 30], len(idx)))
    break_log += [(i, "dpd_mismatch") for i in idx]

# 3. Status mismatches
idx = pick(np.ones(N, bool), 0.008)
mis.loc[idx, "status"] = np.where(mis.loc[idx, "status"] == "Active", "Closed", "Active")
break_log += [(i, "status_mismatch") for i in idx]

# 4. Accounts missing from lender MIS (new disbursals / file truncation)
missing_idx = pick(np.ones(N, bool), 0.015)
mis = mis.drop(index=missing_idx)

# 5. Accounts in MIS but not internal (closed accounts still reported)
extra = internal.sample(90, random_state=SEED).copy()
extra["account_id"] = [f"ACC{900000+i}" for i in range(len(extra))]
mis = pd.concat([mis, extra], ignore_index=True)

# 6. Duplicate rows in MIS
dups = mis.sample(60, random_state=SEED + 1)
mis = pd.concat([mis, dups], ignore_index=True)

internal.to_csv(OUT / "simulated_internal_system.csv", index=False)
mis.to_csv(OUT / "simulated_lender_mis.csv", index=False)

# --- Reconciliation: FULL OUTER JOIN on account_id ---
dup_ids = mis[mis.duplicated("account_id", keep=False)]["account_id"].unique()
mis_dedup = mis.drop_duplicates("account_id", keep="first")
merged = internal.merge(mis_dedup, on="account_id", how="outer",
                        suffixes=("_internal", "_mis"), indicator=True)

def classify(row):
    if row["_merge"] == "left_only":
        return "missing_in_lender_mis"
    if row["_merge"] == "right_only":
        return "missing_in_internal"
    issues = []
    if abs(row["outstanding_inr_internal"] - row["outstanding_inr_mis"]) > 100:
        issues.append("amount_mismatch")
    if row["dpd_internal"] != row["dpd_mis"]:
        issues.append("dpd_mismatch")
    if row["status_internal"] != row["status_mis"]:
        issues.append("status_mismatch")
    if row["account_id"] in dup_ids:
        issues.append("duplicate_in_mis")
    return ";".join(issues) if issues else "clean"

merged["exception_type"] = merged.apply(classify, axis=1)
merged["amount_diff_inr"] = (merged["outstanding_inr_internal"]
                             - merged["outstanding_inr_mis"]).abs()
merged["lender"] = merged["lender_internal"].fillna(merged["lender_mis"])
merged["product"] = merged["product_internal"].fillna(merged["product_mis"])

exceptions = merged[merged["exception_type"] != "clean"].copy()
exceptions_out = exceptions[["account_id", "lender", "product", "exception_type",
                             "outstanding_inr_internal", "outstanding_inr_mis",
                             "amount_diff_inr", "dpd_internal", "dpd_mis",
                             "status_internal", "status_mis"]]
exceptions_out.to_csv(OUT / "exception_register.csv", index=False)

# --- Summaries (SQL-style GROUP BY) ---
total = len(merged)
clean = (merged["exception_type"] == "clean").sum()
by_type = (exceptions.assign(t=exceptions["exception_type"].str.split(";"))
           .explode("t").groupby("t")
           .agg(accounts=("account_id", "count"),
                amount_diff_lakh=("amount_diff_inr", lambda x: round(x.sum() / 1e5, 2)))
           .reset_index().rename(columns={"t": "exception_type"})
           .sort_values("accounts", ascending=False))
by_type["pct_of_portfolio"] = (100 * by_type["accounts"] / total).round(2)
by_type.to_csv(OUT / "exceptions_by_type.csv", index=False)

by_lender = (merged.groupby("lender")
             .agg(accounts=("account_id", "count"),
                  exceptions=("exception_type", lambda x: (x != "clean").sum()),
                  amount_diff_lakh=("amount_diff_inr", lambda x: round(x.sum() / 1e5, 2)))
             .reset_index())
by_lender["exception_rate_pct"] = (100 * by_lender["exceptions"] / by_lender["accounts"]).round(2)
by_lender = by_lender.sort_values("exception_rate_pct", ascending=False)
by_lender.to_csv(OUT / "exceptions_by_lender.csv", index=False)

# Bucket-crossing DPD breaks: the ones that change collections treatment
def bucket(d):
    return "Current" if d == 0 else "1-30" if d <= 30 else "31-60" if d <= 60 else "61-90" if d <= 90 else "90+"
both = merged[merged["_merge"] == "both"].copy()
both["bucket_internal"] = both["dpd_internal"].apply(bucket)
both["bucket_mis"] = both["dpd_mis"].apply(bucket)
crossing = both[both["bucket_internal"] != both["bucket_mis"]]
material_amount = exceptions[exceptions["amount_diff_inr"] > 5000]

clean_pct = 100 * clean / total
value_at_risk_lakh = exceptions["amount_diff_inr"].sum() / 1e5
worst = by_lender.iloc[0]
best = by_lender.iloc[-1]
top_type = by_type.iloc[0]

# --- Action scenario (simulated): quantified impact of the fixes ---
missing_breaks = int(exceptions["exception_type"].str.contains("missing").sum())
priority_queue = pd.concat([crossing, material_amount]).drop_duplicates("account_id")
priority_pct = 100 * len(priority_queue) / len(exceptions)
expected_worst_at_best = worst["accounts"] * best["exception_rate_pct"] / 100
avoided_exceptions = round(worst["exceptions"] - expected_worst_at_best)
avoided_pct = 100 * avoided_exceptions / len(exceptions)
pd.DataFrame([
    {"scenario": "missing_account_breaks_surfaced", "value": missing_breaks},
    {"scenario": "priority_queue_accounts_bucket_crossing_or_over_rs5000",
     "value": len(priority_queue)},
    {"scenario": "priority_queue_pct_of_exceptions", "value": round(priority_pct, 1)},
    {"scenario": "exceptions_avoided_if_worst_lender_at_best_rate",
     "value": avoided_exceptions},
    {"scenario": "avoided_pct_of_all_exceptions", "value": round(avoided_pct, 1)},
]).to_csv(OUT / "action_scenario_summary.csv", index=False)

findings = f"""# Findings: Lender MIS Exception and Reconciliation Checker

Data note: every number below comes from simulated files generated in this
script with seed {SEED}. No real lender MIS or borrower data is used.

Scope simulated: {total:,} accounts reconciled between an internal
collections system and a lender MIS file across three lenders.

## What the numbers say

1. The portfolio looks cleaner than it is. {clean_pct:.1f}% of accounts
   reconcile exactly, which sounds healthy, but the remaining
   {total - clean:,} exceptions carry Rs {value_at_risk_lakh:,.1f} lakh of
   absolute outstanding-amount difference. For a Founder's Office or lender
   reporting conversation, the exception value matters more than the clean
   percentage, because that is the number a lender partner will challenge.

2. One lender file drives the problem. {worst['lender']} has an exception
   rate of {worst['exception_rate_pct']:.1f}% against
   {best['exception_rate_pct']:.1f}% for {best['lender']}. In this simulation
   that lender's file is a stale T+2 extract, and the pattern in the data
   (DPD and amount breaks concentrated in one source) is exactly the
   signature of a cut-off timing issue rather than random keying errors.
   Fixing the extract schedule removes more exceptions than any amount of
   manual correction downstream.

3. The largest break type is {top_type['exception_type'].replace('_', ' ')}
   at {int(top_type['accounts']):,} accounts
   ({top_type['pct_of_portfolio']:.1f}% of the portfolio). But the breaks
   that change collections action are narrower: {len(crossing):,} accounts
   sit in a different DPD bucket in the MIS than internally, so agents would
   work them with the wrong intensity or script, and
   {len(material_amount):,} accounts have an amount difference above
   Rs 5,000, which is where a settlement quote built on the MIS figure
   becomes a customer dispute.

4. Missing-account breaks are small in count and large in consequence.
   Accounts present in one system only never appear in a simple totals
   comparison if the totals happen to net off, which is why the checker
   reconciles at account level with a full outer join instead of comparing
   portfolio totals.

## Action scenario (simulated)
Account-level reconciliation surfaces {missing_breaks} missing-account
breaks that a totals comparison can net off. Fixing the worst lender's
stale extract so it performs at the best lender's exception rate would
avoid about {avoided_exceptions} exceptions, {avoided_pct:.1f}% of all
exceptions, with no manual correction. Clearing the priority queue first
(bucket-crossing DPD breaks plus amount breaks above Rs 5,000) means
working {len(priority_queue)} accounts, {priority_pct:.1f}% of exceptions,
before agent allocation and settlement quotes are built on wrong figures.
These are simulated scenario benchmarks, not measured outcomes.

## Outputs (Power BI-ready flat files)
- exception_register.csv: one row per exception account with both values.
- exceptions_by_type.csv: break counts, portfolio share, amount difference.
- exceptions_by_lender.csv: exception rate by lender source.
- action_scenario_summary.csv: quantified action scenarios.
- simulated_internal_system.csv and simulated_lender_mis.csv: source files.
"""
(OUT / "findings.md").write_text(findings)
print(by_type.to_string(index=False))
print(by_lender.to_string(index=False))
print(f"clean {clean_pct:.2f}%  exceptions {total-clean}  crossing {len(crossing)}")
print("Done. Outputs in", OUT)
