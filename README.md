# Predixion AI Tailored Projects: Index

Three analysis projects built for Harsh's application to Predixion AI
(AI collections for BFSI, Mumbai, Founder's Office-Finance intern).

## Simulated data disclaimer
Every project uses clearly simulated data generated in Python with a fixed
seed. No real borrower, lender, agent, or portfolio data is used anywhere.
The value of each project is the method and the interpretation, which are
designed to transfer directly to real collections analytics.

## Projects

1. Collections Roll-Rate and Cure-Rate Vintage Monitor
   Folder: collections-roll-rate-cure-rate-vintage-monitor/
   Roll rates, cure rates, and vintage analysis on a simulated
   18,000-loan BFSI portfolio. Headline: cure rate falls from 51.6% at
   1-30 DPD to 6.9% at 61-90 DPD, and H2 vintages reach 90+ DPD faster
   at equal age than H1 vintages.

2. Lender MIS Exception and Reconciliation Checker
   Folder: lender-mis-exception-reconciliation-checker/
   Account-level reconciliation of a simulated internal system against a
   lender MIS file. Headline: 93.0% of accounts reconcile clean, but one
   lender source carries a 12.4% exception rate against 5.1% for the best,
   pointing at a stale extract rather than random errors.

3. Recovery Agent Capacity and Promise-to-Pay Analyser
   Folder: recovery-agent-capacity-promise-to-pay-analyser/
   Agent capacity and promise-to-pay analysis on simulated collections
   activity. Headline: PTP kept rate holds at 61.1% up to 260 accounts per
   agent and falls to 34.7% above 340, so rebalancing load is a recovery
   gain that needs no hiring.

## Common design
- Python with pandas and numpy, fixed seeds, fully reproducible.
- SQL-style aggregation throughout (groupby and merge equivalents of
  GROUP BY, FULL OUTER JOIN, and LAG), so the logic ports to SQL on real
  warehouse tables.
- Flat CSV outputs structured as Power BI-ready tables.
- Each folder has its own README.md (simulated data note, method, key
  findings with numbers, interview explanation), a findings.md generated
  by the script with computed numbers, the script itself, and CSV outputs.
