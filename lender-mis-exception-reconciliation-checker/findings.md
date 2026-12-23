# Findings: Lender MIS Exception and Reconciliation Checker

Data note: every number below comes from simulated files generated in this
script with seed 7. No real lender MIS or borrower data is used.

Scope simulated: 8,590 accounts reconciled between an internal
collections system and a lender MIS file across three lenders.

## What the numbers say

1. The portfolio looks cleaner than it is. 93.0% of accounts
   reconcile exactly, which sounds healthy, but the remaining
   601 exceptions carry Rs 6.2 lakh of
   absolute outstanding-amount difference. For a Founder's Office or lender
   reporting conversation, the exception value matters more than the clean
   percentage, because that is the number a lender partner will challenge.

2. One lender file drives the problem. Lender C (Fintech) has an exception
   rate of 12.4% against
   5.1% for Lender B (Bank). In this simulation
   that lender's file is a stale T+2 extract, and the pattern in the data
   (DPD and amount breaks concentrated in one source) is exactly the
   signature of a cut-off timing issue rather than random keying errors.
   Fixing the extract schedule removes more exceptions than any amount of
   manual correction downstream.

3. The largest break type is amount mismatch
   at 147 accounts
   (1.7% of the portfolio). But the breaks
   that change collections action are narrower: 97 accounts
   sit in a different DPD bucket in the MIS than internally, so agents would
   work them with the wrong intensity or script, and
   45 accounts have an amount difference above
   Rs 5,000, which is where a settlement quote built on the MIS figure
   becomes a customer dispute.

4. Missing-account breaks are small in count and large in consequence.
   Accounts present in one system only never appear in a simple totals
   comparison if the totals happen to net off, which is why the checker
   reconciles at account level with a full outer join instead of comparing
   portfolio totals.

## Action scenario (simulated)
Account-level reconciliation surfaces 217 missing-account
breaks that a totals comparison can net off. Fixing the worst lender's
stale extract so it performs at the best lender's exception rate would
avoid about 127 exceptions, 21.1% of all
exceptions, with no manual correction. Clearing the priority queue first
(bucket-crossing DPD breaks plus amount breaks above Rs 5,000) means
working 141 accounts, 23.5% of exceptions,
before agent allocation and settlement quotes are built on wrong figures.
These are simulated scenario benchmarks, not measured outcomes.

## Outputs (Power BI-ready flat files)
- exception_register.csv: one row per exception account with both values.
- exceptions_by_type.csv: break counts, portfolio share, amount difference.
- exceptions_by_lender.csv: exception rate by lender source.
- action_scenario_summary.csv: quantified action scenarios.
- simulated_internal_system.csv and simulated_lender_mis.csv: source files.
