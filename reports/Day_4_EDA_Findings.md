# Day 4 – EDA Findings

1. NAV coverage: 40 schemes and 1,608 dates are present, spanning 2022-01-03 to 2026-05-29 (64,320 rows).
2. NAV quality: 18,320 rows (28.48%) are flagged `nav_was_missing=True`; analyses should distinguish these from originally observed values.
3. AUM snapshot: the latest supplied date is 2025-12-31, with combined AUM across the fund houses in this dataset of ₹62.74 lakh crore.
4. SIP peak in supplied period: the highest monthly SIP inflow is ₹31,002 crore in December 2025.
5. Category inflows: over Apr-2024 to Mar-2025, Liquid has the largest cumulative net inflow (₹451,275 crore) in the supplied category dataset.
6. Transaction age profile: 26-35 is the largest age group by transaction-record count (5,340 records); this is not a unique-investor count.
7. Transaction gender profile: Male accounts for 66.2% of transaction records.
8. Geography: T30 represents 66.6% of the transaction records, based on the supplied city-tier labels.
9. Folio growth: total folios move from 13.26 crore (Jan 2022) to 26.12 crore (Dec 2025) across the available observations.
10. Portfolio coverage: 322 holding rows across 34 schemes are available, all from the single snapshot date 2025-12-31; sector results are snapshot-based.

## Coverage limitations
- NAV has a substantial missing-origin/filled share; interpret flagged rows cautiously.
- Category inflows cover only Apr-2024 to Mar-2025.
- Investor metrics count transaction records, not necessarily unique investors.
- Folio data contains 21 observations, not a full monthly 48-point series.
- Portfolio holdings are one snapshot and pooled sector weights are not a representative industry allocation.
