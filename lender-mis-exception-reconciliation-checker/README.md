# Lender MIS Exception and Reconciliation Checker

## Simulated data disclaimer
All data in this project is simulated in Python with a fixed seed (7). No
real lender MIS file or borrower data is used. The break types injected
(amount mismatch, DPD mismatch, status mismatch, missing accounts,
duplicates) are the standard failure modes of lender MIS reconciliation in
BFSI collections partnerships.

## What this project does
It simulates two snapshots of the same 8,500-account collections portfolio:
an internal collections system and a lender MIS file covering three lenders
(an NBFC, a bank, and a fintech). One lender file is simulated as a stale
T+2 extract. The checker reconciles the two files account by account and
produces an exception register a Founder's Office or lender-management team
could act on before a partner review.

## Method
- Full outer join on account ID (pandas merge with indicator, the SQL FULL
  OUTER JOIN equivalent), so accounts present in only one system surface
  instead of netting off in portfolio totals.
- Each matched account is classified on outstanding amount (tolerance
  Rs 100), DPD, and status, with duplicate MIS rows flagged separately.
- SQL-style aggregation summarises exceptions by type and by lender source,
  and a bucket-crossing test isolates DPD breaks that change which
  collections treatment an account receives.
- Outputs are flat, Power BI-ready CSVs plus the two simulated source files
  so every exception can be traced back.

## Key findings (simulated numbers)
- 93.0% of 8,590 reconciled accounts match exactly, but the 601 exceptions
  carry Rs 6.2 lakh of absolute outstanding difference. The clean percentage
  flatters the portfolio; the exception value is what a lender partner will
  challenge.
- Lender C (Fintech) has a 12.4% exception rate against 5.1% for Lender B
  (Bank). Breaks concentrated in one source are the signature of a cut-off
  timing issue in that lender's extract, not random errors, so fixing the
  extract schedule beats manual correction.
- Amount mismatch is the largest break type at 147 accounts, but the
  operationally dangerous subset is narrower: 97 accounts sit in a
  different DPD bucket in the MIS than internally, so agents would work
  them with the wrong intensity, and 45 accounts differ by more than
  Rs 5,000, where a settlement quote built on the MIS figure becomes a
  customer dispute.

- Action scenario (simulated): fixing the stale Lender C extract to the
  best lender's exception rate would avoid about 127 exceptions, 21.1% of
  all exceptions; account-level reconciliation surfaces 217 missing-account
  breaks a totals comparison can net off; and the bucket-crossing plus
  over-Rs 5,000 priority queue is 141 accounts, 23.5% of exceptions, to
  clear before agent allocation.

## How I would explain it in an interview
"In an AI collections business the lender MIS is the contract: billing,
performance reporting, and settlement quotes all read off it. I simulated
both sides of the reconciliation because real lender files are
confidential. The design choice I would defend is reconciling at account
level with a full outer join instead of comparing totals, because missing
accounts net off in totals and stay invisible. The second choice is
splitting exceptions into cosmetic breaks and treatment-changing breaks:
a DPD difference that crosses a bucket boundary changes what an agent or
a bot does next, and that subset is what I would escalate first. On real
data I would agree tolerances and materiality with the lender partner,
add exception ageing so repeat breaks are visible, and track exception
rate by lender file vintage to catch stale extracts early."

## Files
- mis_reconciliation_checker.py: simulation plus reconciliation, fixed seed.
- findings.md: full findings with computed numbers.
- exception_register.csv: one row per exception with both values shown.
- exceptions_by_type.csv, exceptions_by_lender.csv: summary outputs.
- action_scenario_summary.csv: quantified action scenarios.
- simulated_internal_system.csv, simulated_lender_mis.csv: source files.
