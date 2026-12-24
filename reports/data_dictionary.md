# Mutual Fund Analytics - Data Dictionary

Database: `data/db/bluestock_mf.db`

## Cleaned CSV datasets

### `fund_master_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `amfi_code` | `string` | Unique AMFI identifier for a mutual fund scheme. |
| `fund_house` | `object` | Asset management company managing the mutual fund. |
| `scheme_name` | `object` | Official name of the mutual fund scheme. |
| `category` | `object` | Source field: category |
| `sub_category` | `object` | Source field: sub category |
| `plan` | `object` | Source field: plan |
| `launch_date` | `object` | Source field: launch date |
| `benchmark` | `object` | Source field: benchmark |
| `expense_ratio_pct` | `float64` | Annual scheme expense ratio expressed as a percentage. |
| `exit_load_pct` | `float64` | Source field: exit load pct |
| `min_sip_amount` | `int64` | Source field: min sip amount |
| `min_lumpsum_amount` | `int64` | Source field: min lumpsum amount |
| `fund_manager` | `object` | Source field: fund manager |
| `risk_category` | `object` | Source field: risk category |
| `sebi_category_code` | `object` | Source field: sebi category code |

### `nav_history_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `date` | `datetime64[ns]` | Source field: date |
| `amfi_code` | `object` | Unique AMFI identifier for a mutual fund scheme. |
| `nav` | `float64` | Net Asset Value per mutual fund unit. |
| `nav_was_missing` | `bool` | True when the NAV was filled or the calendar date was inserted. |

### `investor_transactions_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `investor_id` | `object` | Source field: investor id |
| `transaction_date` | `datetime64[ns]` | Source field: transaction date |
| `amfi_code` | `string` | Unique AMFI identifier for a mutual fund scheme. |
| `transaction_type` | `object` | SIP, Lumpsum or Redemption. |
| `amount_inr` | `int64` | Investor transaction amount in Indian Rupees. |
| `state` | `object` | Source field: state |
| `city` | `object` | Source field: city |
| `city_tier` | `object` | Source field: city tier |
| `age_group` | `object` | Source field: age group |
| `gender` | `object` | Source field: gender |
| `annual_income_lakh` | `float64` | Source field: annual income lakh |
| `payment_mode` | `object` | Source field: payment mode |
| `kyc_status` | `string` | Source field: kyc status |

### `scheme_performance_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `amfi_code` | `string` | Unique AMFI identifier for a mutual fund scheme. |
| `scheme_name` | `object` | Official name of the mutual fund scheme. |
| `fund_house` | `object` | Asset management company managing the mutual fund. |
| `category` | `object` | Source field: category |
| `plan` | `object` | Source field: plan |
| `return_1yr_pct` | `float64` | Source field: return 1yr pct |
| `return_3yr_pct` | `float64` | Source field: return 3yr pct |
| `return_5yr_pct` | `float64` | Source field: return 5yr pct |
| `benchmark_3yr_pct` | `float64` | Source field: benchmark 3yr pct |
| `alpha` | `float64` | Source field: alpha |
| `beta` | `float64` | Source field: beta |
| `sharpe_ratio` | `float64` | Source field: sharpe ratio |
| `sortino_ratio` | `float64` | Source field: sortino ratio |
| `std_dev_ann_pct` | `float64` | Source field: std dev ann pct |
| `max_drawdown_pct` | `float64` | Source field: max drawdown pct |
| `aum_crore` | `int64` | Assets under management expressed in crore INR. |
| `expense_ratio_pct` | `float64` | Annual scheme expense ratio expressed as a percentage. |
| `morningstar_rating` | `int64` | Source field: morningstar rating |
| `risk_grade` | `object` | Source field: risk grade |
| `return_anomaly_flag` | `bool` | Source field: return anomaly flag |
| `expense_ratio_valid` | `bool` | Source field: expense ratio valid |

### `portfolio_holdings_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `amfi_code` | `int64` | Unique AMFI identifier for a mutual fund scheme. |
| `stock_symbol` | `object` | Source field: stock symbol |
| `stock_name` | `object` | Source field: stock name |
| `sector` | `object` | Source field: sector |
| `weight_pct` | `float64` | Source field: weight pct |
| `market_value_cr` | `float64` | Source field: market value cr |
| `current_price_inr` | `float64` | Source field: current price inr |
| `portfolio_date` | `datetime64[ns]` | Source field: portfolio date |

### `benchmark_indices_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `date` | `datetime64[ns]` | Source field: date |
| `index_name` | `object` | Source field: index name |
| `close_value` | `float64` | Source field: close value |

### `aum_by_fund_house_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `date` | `datetime64[ns]` | Source field: date |
| `fund_house` | `object` | Asset management company managing the mutual fund. |
| `aum_lakh_crore` | `float64` | Source field: aum lakh crore |
| `aum_crore` | `int64` | Assets under management expressed in crore INR. |
| `num_schemes` | `int64` | Source field: num schemes |

### `monthly_sip_inflows_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `month` | `datetime64[ns]` | Source field: month |
| `sip_inflow_crore` | `int64` | Source field: sip inflow crore |
| `active_sip_accounts_crore` | `float64` | Source field: active sip accounts crore |
| `new_sip_accounts_lakh` | `float64` | Source field: new sip accounts lakh |
| `sip_aum_lakh_crore` | `float64` | Source field: sip aum lakh crore |
| `yoy_growth_pct` | `float64` | Source field: yoy growth pct |

### `category_inflows_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `month` | `datetime64[ns]` | Source field: month |
| `category` | `object` | Source field: category |
| `net_inflow_crore` | `float64` | Source field: net inflow crore |

### `industry_folio_count_clean.csv`

| Column | Data type | Description |
|---|---|---|
| `month` | `datetime64[ns]` | Source field: month |
| `total_folios_crore` | `float64` | Source field: total folios crore |
| `equity_folios_crore` | `float64` | Source field: equity folios crore |
| `debt_folios_crore` | `float64` | Source field: debt folios crore |
| `hybrid_folios_crore` | `float64` | Source field: hybrid folios crore |
| `others_folios_crore` | `float64` | Source field: others folios crore |

## Database tables

| Table | Purpose |
|---|---|
| `dim_fund` | Mutual fund scheme details |
| `dim_date` | Calendar/date attributes |
| `fact_nav` | Historical NAV observations |
| `fact_transactions` | Investor transactions |
| `fact_performance` | Scheme return and risk metrics |
| `fact_aum` | Fund-house AUM observations |

## Important validation rules

- NAV must be greater than zero.
- Transaction amount must be greater than zero.
- Transaction type must be SIP, Lumpsum or Redemption.
- KYC status must be Verified or Pending.
- NAV dates inserted or filled by forward-fill are marked by `nav_was_missing`.
- YoY SIP growth may legitimately be missing for the first 12 months.
