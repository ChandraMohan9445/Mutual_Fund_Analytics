# Mutual Fund Analytics – Data Dictionary

## Project Overview

This document describes the cleaned datasets and SQLite database.

Database: `bluestock_mf.db`

Source directory: `data/raw/`

Processed directory: `data/processed/`

## 1. Cleaned CSV Datasets

### fund_master_clean.csv

**Original source:** `1788499983024-b042c300-01_fund_master.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `amfi_code` | string | Unique AMFI identifier for a mutual fund scheme. |
| `fund_house` | object | Asset management company managing the mutual fund. |
| `scheme_name` | object | Official name of the mutual fund scheme. |
| `category` | object | Broad investment category of the scheme. |
| `sub_category` | object | More specific classification within the fund category. |
| `plan` | object | Investment plan, such as Regular or Direct. |
| `launch_date` | object | Source attribute representing launch date. |
| `benchmark` | object | Source attribute representing benchmark. |
| `expense_ratio_pct` | float64 | Annual scheme expense ratio expressed as a percentage. |
| `exit_load_pct` | float64 | Source attribute representing exit load pct. |
| `min_sip_amount` | int64 | Source attribute representing min sip amount. |
| `min_lumpsum_amount` | int64 | Source attribute representing min lumpsum amount. |
| `fund_manager` | object | Source attribute representing fund manager. |
| `risk_category` | object | Source attribute representing risk category. |
| `sebi_category_code` | object | Source attribute representing sebi category code. |

### nav_history_clean.csv

**Original source:** `1788499983331-4389156d-02_nav_history.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `date` | datetime64[ns] | Date of the NAV observation or AUM reporting record. |
| `amfi_code` | object | Unique AMFI identifier for a mutual fund scheme. |
| `nav` | float64 | Net Asset Value per mutual fund unit. |
| `nav_was_missing` | bool | Indicates whether the NAV was imputed using forward filling. |

### investor_transactions_clean.csv

**Original source:** `1788499980509-304c1255-08_investor_transactions.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `investor_id` | object | Identifier associated with the investor. |
| `transaction_date` | datetime64[ns] | Date on which the investor transaction occurred. |
| `amfi_code` | string | Unique AMFI identifier for a mutual fund scheme. |
| `transaction_type` | object | Transaction classification: SIP, Lumpsum or Redemption. |
| `amount_inr` | int64 | Transaction amount in Indian Rupees. |
| `state` | object | Indian state associated with the investor transaction. |
| `city` | object | City associated with the investor transaction. |
| `city_tier` | object | Source attribute representing city tier. |
| `age_group` | object | Source attribute representing age group. |
| `gender` | object | Source attribute representing gender. |
| `annual_income_lakh` | float64 | Source attribute representing annual income lakh. |
| `payment_mode` | object | Source attribute representing payment mode. |
| `kyc_status` | string | Investor Know Your Customer verification status. |
| `valid_amount` | bool | Source attribute representing valid amount. |
| `valid_transaction_type` | bool | Source attribute representing valid transaction type. |
| `valid_kyc` | bool | Source attribute representing valid kyc. |

### portfolio_holdings_clean.csv

**Original source:** `1788499982117-e3d6ab98-09_portfolio_holdings.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `amfi_code` | int64 | Unique AMFI identifier for a mutual fund scheme. |
| `stock_symbol` | object | Source attribute representing stock symbol. |
| `stock_name` | object | Source attribute representing stock name. |
| `sector` | object | Source attribute representing sector. |
| `weight_pct` | float64 | Portfolio holding weight expressed as a percentage. |
| `market_value_cr` | float64 | Market value of the portfolio holding in crore INR. |
| `current_price_inr` | float64 | Current holding price in Indian Rupees. |
| `portfolio_date` | datetime64[ns] | Source attribute representing portfolio date. |

### benchmark_indices_clean.csv

**Original source:** `1788499982615-f9647ab2-10_benchmark_indices.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `date` | datetime64[ns] | Date of the NAV observation or AUM reporting record. |
| `index_name` | object | Name of the benchmark market index. |
| `close_value` | float64 | Closing value of the benchmark index. |

### aum_by_fund_house_clean.csv

**Original source:** `1788499984134-b0cbf625-03_aum_by_fund_house.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `date` | datetime64[ns] | Date of the NAV observation or AUM reporting record. |
| `fund_house` | object | Asset management company managing the mutual fund. |
| `aum_lakh_crore` | float64 | Assets under management in lakh crore INR. |
| `aum_crore` | int64 | Assets under management expressed in crore INR. |
| `num_schemes` | int64 | Number of schemes managed by the fund house. |

### monthly_sip_inflows_clean.csv

**Original source:** `1788499984405-d702a6c6-04_monthly_sip_inflows.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `month` | datetime64[ns] | Reporting month of the dataset. |
| `sip_inflow_crore` | int64 | Monthly SIP investment inflow in crore INR. |
| `active_sip_accounts_crore` | float64 | Number of active SIP accounts in crore. |
| `new_sip_accounts_lakh` | float64 | Number of new SIP accounts in lakh. |
| `sip_aum_lakh_crore` | float64 | SIP assets under management in lakh crore INR. |
| `yoy_growth_pct` | float64 | Year-on-year growth expressed as a percentage. |

### category_inflows_clean.csv

**Original source:** `1788499984721-4b860901-05_category_inflows.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `month` | datetime64[ns] | Reporting month of the dataset. |
| `category` | object | Broad investment category of the scheme. |
| `net_inflow_crore` | float64 | Net investment inflow in crore INR. |

### industry_folio_count_clean.csv

**Original source:** `1788499985036-da4a0c4a-06_industry_folio_count.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `month` | datetime64[ns] | Reporting month of the dataset. |
| `total_folios_crore` | float64 | Total mutual fund folios in crore. |
| `equity_folios_crore` | float64 | Equity mutual fund folios in crore. |
| `debt_folios_crore` | float64 | Debt mutual fund folios in crore. |
| `hybrid_folios_crore` | float64 | Hybrid mutual fund folios in crore. |
| `others_folios_crore` | float64 | Other mutual fund folios in crore. |

### scheme_performance_clean.csv

**Original source:** `1788499985420-bb134abf-07_scheme_performance.csv`

| Column | Data Type | Business Definition |
|---|---|---|
| `amfi_code` | string | Unique AMFI identifier for a mutual fund scheme. |
| `scheme_name` | object | Official name of the mutual fund scheme. |
| `fund_house` | object | Asset management company managing the mutual fund. |
| `category` | object | Broad investment category of the scheme. |
| `plan` | object | Investment plan, such as Regular or Direct. |
| `return_1yr_pct` | float64 | Scheme return over one year, expressed as a percentage. |
| `return_3yr_pct` | float64 | Scheme return over three years, expressed as a percentage. |
| `return_5yr_pct` | float64 | Scheme return over five years, expressed as a percentage. |
| `benchmark_3yr_pct` | float64 | Benchmark return over three years. |
| `alpha` | float64 | Risk-adjusted excess return relative to the benchmark. |
| `beta` | float64 | Measure of scheme sensitivity to market movements. |
| `sharpe_ratio` | float64 | Risk-adjusted return measured using total volatility. |
| `sortino_ratio` | float64 | Risk-adjusted return measured using downside volatility. |
| `std_dev_ann_pct` | float64 | Annualised standard deviation of scheme returns. |
| `max_drawdown_pct` | float64 | Maximum observed peak-to-trough decline. |
| `aum_crore` | int64 | Assets under management expressed in crore INR. |
| `expense_ratio_pct` | float64 | Annual scheme expense ratio expressed as a percentage. |
| `morningstar_rating` | int64 | Morningstar scheme rating. |
| `risk_grade` | object | Qualitative risk classification of the scheme. |
| `return_anomaly_flag` | bool | Source attribute representing return anomaly flag. |
| `expense_ratio_valid` | bool | Source attribute representing expense ratio valid. |

## 2. SQLite Database Tables

| Table | Description | Primary Key | Foreign Keys |
|---|---|---|---|
| dim_fund | Mutual fund scheme details | fund_id | None |
| dim_date | Calendar and date attributes | date_id | None |
| fact_nav | Historical NAV observations | nav_id | fund_id, date_id |
| fact_transactions | Investor transaction records | transaction_id | fund_id, date_id |
| fact_performance | Scheme performance metrics | performance_id | fund_id |
| fact_aum | Fund house AUM records | aum_id | date_id |

## 3. Business Rules

- NAV must be greater than zero.
- Transaction amounts must be greater than zero.
- Transaction types must be SIP, Lumpsum or Redemption.
- KYC values must be Verified or Pending.
- Expense ratio validation range is 0.1% to 2.5%.
- AUM is stored in crore INR.
- Transaction amounts are stored in INR.
- Dates use YYYY-MM-DD format.
- Date IDs use YYYYMMDD integer format.
- Imputed NAV records are identified using nav_was_missing.

## 4. Primary and Foreign Key Relationships

- dim_fund.fund_id connects schemes to NAV, transactions and performance.
- dim_date.date_id connects dates to NAV, transactions and AUM.
- fact_nav stores scheme NAV observations.
- fact_transactions stores investor transaction details.
- fact_performance stores scheme return and risk metrics.
- fact_aum stores fund house assets under management.

## 5. Data Validation Notes

- Invalid transaction records are retained separately for audit.
- Performance anomalies are flagged rather than silently removed.
- Weekend and holiday NAV values are derived using forward filling.
- Original source CSV files are preserved unchanged.
