# Day 1 – Data Quality Summary

## 1. Objective

The purpose of this report is to document the initial inspection of the mutual fund datasets, NAV data retrieved from MFapi.in, and the AMFI scheme-code validation performed during Day 1 of the Mutual Fund Analytics project.

> **Important:** This is a report template. Enter the actual counts and observations printed by your Python notebook or `data_ingestion.py`. Do not use estimated values.

## 2. Source Datasets

The project starts with the following 10 source datasets:

| No. | Dataset | Main purpose |
|---:|---|---|
| 1 | `fund_master` | Scheme details such as AMFI code, fund house, category, plan, benchmark, expense ratio, and risk category |
| 2 | `nav_history` | Historical NAV observations by scheme and date |
| 3 | `aum_by_fund_house` | Assets under management by fund house |
| 4 | `monthly_sip_inflows` | Monthly SIP investment flows |
| 5 | `category_inflows` | Investment inflows grouped by mutual fund category |
| 6 | `industry_folio_count` | Folio-count information for the mutual fund industry |
| 7 | `scheme_performance` | Scheme-level performance and return measures |
| 8 | `investor_transactions` | Investor transaction records |
| 9 | `portfolio_holdings` | Portfolio or scheme holding details |
| 10 | `benchmark_indices` | Benchmark index observations |

The actual CSV filenames in `data/raw/` may contain timestamp prefixes. Keep those original filenames if your Python code refers to them.

## 3. Initial Dataset Inspection

For each CSV, inspect:
- Number of rows and columns using `.shape`
- Column names and data types using `.dtypes`
- Sample records using `.head()`
- Missing values and duplicate rows, where checked

### Inspection results

Complete this table using the output from your Python run:

| Dataset | Rows | Columns | Observations / anomalies |
|---|---:|---:|---|
| `fund_master` | [enter] | [enter] | [enter findings] |
| `nav_history` | [enter] | [enter] | [enter findings] |
| `aum_by_fund_house` | [enter] | [enter] | [enter findings] |
| `monthly_sip_inflows` | [enter] | [enter] | [enter findings] |
| `category_inflows` | [enter] | [enter] | [enter findings] |
| `industry_folio_count` | [enter] | [enter] | [enter findings] |
| `scheme_performance` | [enter] | [enter] | [enter findings] |
| `investor_transactions` | [enter] | [enter] | [enter findings] |
| `portfolio_holdings` | [enter] | [enter] | [enter findings] |
| `benchmark_indices` | [enter] | [enter] | [enter findings] |

## 4. Fund Master Exploration

The fund master was explored to understand the available scheme classifications and identifiers.

Known fields from the inspected fund master include:
- `amfi_code`
- `fund_house`
- `scheme_name`
- `category`
- `sub_category`
- `plan`
- `launch_date`
- `benchmark`
- `expense_ratio_pct`
- `exit_load_pct`
- `min_sip_amount`
- `min_lumpsum_amount`
- `fund_manager`
- `risk_category`
- `sebi_category_code`

### Values observed

The following distinct values were observed during the initial exploration:

**Fund houses (10):**
- SBI Mutual Fund
- HDFC Mutual Fund
- ICICI Prudential MF
- Nippon India MF
- Kotak Mahindra MF
- Axis Mutual Fund
- Aditya Birla Sun Life MF
- UTI Mutual Fund
- Mirae Asset MF
- DSP Mutual Fund

**Categories:** Equity, Debt

**Sub-categories (12):**
- Large Cap
- Small Cap
- Gilt
- Mid Cap
- Short Duration
- Value
- Liquid
- Index/ETF
- Flexi Cap
- Index
- Large & Mid Cap
- ELSS

**Risk classifications:** [paste the distinct values returned by `fund_master["risk_category"].unique()`]

## 5. NAV API Extraction

NAV data was retrieved from MFapi.in using the following scheme codes:

| Scheme | MFapi.in scheme code |
|---|---:|
| HDFC Top 100 Direct | `125497` |
| SBI Bluechip | `119551` |
| ICICI Bluechip | `120503` |
| Nippon Large Cap | `118632` |
| Axis Bluechip | `119092` |
| Kotak Bluechip | `120841` |

Record the extraction date, number of NAV observations returned, and saved CSV filename for each scheme if available.

**Extraction observations:** [enter actual API response details, date range, row counts, or any errors]

## 6. AMFI Scheme-Code Validation

The fund master and NAV history use `amfi_code` as their common scheme identifier.

Validation performed:
1. Standardise `amfi_code` values as text and remove surrounding whitespace.
2. Collect the unique non-null AMFI codes from `fund_master`.
3. Collect the unique non-null AMFI codes from `nav_history`.
4. Compare the two sets to identify matched and missing codes.

Fill in the actual results:

| Validation metric | Result |
|---|---:|
| Total rows in fund master | [enter] |
| Unique non-null AMFI codes in fund master | [enter] |
| Unique non-null AMFI codes in NAV history | [enter] |
| Codes matched | [enter] |
| Fund-master codes not found in NAV history | [enter] |
| Missing AMFI codes in fund master | [enter] |
| Match percentage | [enter]% |

**Formula:**

`Match percentage = (Matched unique fund-master codes / Unique non-null fund-master codes) × 100`

A code missing from NAV history is a validation finding. It does not automatically mean the fund-master record is incorrect; the scheme may not have NAV observations in the supplied NAV dataset.

## 7. Data-Quality Findings

Record only issues confirmed by the inspection:

| Check | Finding |
|---|---|
| Missing values | [enter datasets/columns and counts] |
| Duplicate rows | [enter datasets and counts] |
| Incorrect or unexpected data types | [enter columns] |
| Invalid date values | [enter findings, if checked] |
| Invalid or non-positive NAV | [enter findings, if checked] |
| AMFI-code mismatches | [enter count and details] |
| Other anomalies | [enter findings] |

## 8. Day 1 Conclusion

Day 1 established the project structure, loaded and inspected the 10 supplied datasets, retrieved NAV data for the selected schemes through MFapi.in, explored fund-master classifications, and checked the relationship between fund-master AMFI codes and NAV-history AMFI codes.

The findings documented above will guide the next stage: data cleaning, validation, and loading the prepared datasets into SQLite.

## 9. Next Steps

- Clean and standardise dates, numeric columns, and categorical values.
- Investigate missing values, duplicates, and invalid records.
- Preserve source data and save cleaned outputs under `data/processed/`.
- Design the SQLite schema and load the cleaned datasets.
