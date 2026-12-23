
-- Query 1 - Top 5 Funds by AUM
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    p.aum_crore

FROM fact_performance p

JOIN dim_fund f
    ON p.fund_id = f.fund_id

WHERE p.aum_crore IS NOT NULL

ORDER BY p.aum_crore DESC

LIMIT 5;


-- Query 2 - Average NAV Per Month
SELECT
    d.year,
    d.month,
    d.month_name,
    ROUND(AVG(n.nav), 4) AS average_nav

FROM fact_nav n

JOIN dim_date d
    ON n.date_id = d.date_id

GROUP BY
    d.year,
    d.month,
    d.month_name

ORDER BY
    d.year,
    d.month;


-- Query 3 - SIP Year-on-Year Growth
WITH yearly_sip AS (

    SELECT
        d.year,
        SUM(t.amount) AS total_sip_amount

    FROM fact_transactions t

    JOIN dim_date d
        ON t.date_id = d.date_id

    WHERE t.transaction_type = 'SIP'

    GROUP BY d.year
),

sip_comparison AS (

    SELECT
        year,
        total_sip_amount,

        LAG(total_sip_amount)
        OVER (ORDER BY year) AS previous_year_sip

    FROM yearly_sip
)

SELECT
    year,
    total_sip_amount,
    previous_year_sip,

    ROUND(
        (
            total_sip_amount - previous_year_sip
        ) * 100.0 /
        NULLIF(previous_year_sip, 0),
        2
    ) AS yoy_growth_pct

FROM sip_comparison

ORDER BY year;


-- Query 4 - Transactions by State
SELECT
    state,
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_amount_inr

FROM fact_transactions

GROUP BY state

ORDER BY total_amount_inr DESC;


-- Query 5 - Funds with Expense Ratio Below 1%
SELECT
    f.amfi_code,
    f.scheme_name,
    f.fund_house,
    p.expense_ratio_pct

FROM fact_performance p

JOIN dim_fund f
    ON p.fund_id = f.fund_id

WHERE p.expense_ratio_pct < 1

ORDER BY p.expense_ratio_pct ASC;


-- Query 6 - Top 10 Funds by One-Year Return
SELECT
    f.scheme_name,
    f.fund_house,
    f.category,
    p.return_1yr_pct,
    p.return_3yr_pct,
    p.return_5yr_pct

FROM fact_performance p

JOIN dim_fund f
    ON p.fund_id = f.fund_id

WHERE p.return_1yr_pct IS NOT NULL

ORDER BY p.return_1yr_pct DESC

LIMIT 10;


-- Query 7 - Scheme Distribution by Category
SELECT
    category,
    sub_category,
    COUNT(*) AS total_schemes

FROM dim_fund

GROUP BY
    category,
    sub_category

ORDER BY total_schemes DESC;


-- Query 8 - Transactions by Transaction Type
SELECT
    transaction_type,
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_amount_inr,
    ROUND(AVG(amount), 2) AS average_transaction_amount

FROM fact_transactions

GROUP BY transaction_type

ORDER BY total_amount_inr DESC;


-- Query 9 - Latest AUM by Fund House
WITH latest_aum AS (

    SELECT
        fund_house,
        MAX(date_id) AS latest_date_id

    FROM fact_aum

    GROUP BY fund_house
)

SELECT
    a.fund_house,
    a.aum AS latest_aum_crore,
    d.full_date AS reporting_date

FROM fact_aum a

JOIN latest_aum l
    ON a.fund_house = l.fund_house
    AND a.date_id = l.latest_date_id

JOIN dim_date d
    ON a.date_id = d.date_id

ORDER BY a.aum DESC;


-- Query 10 - AUM Growth by Fund House
WITH aum_comparison AS (

    SELECT
        fund_house,
        date_id,
        aum,

        LAG(aum) OVER (
            PARTITION BY fund_house
            ORDER BY date_id
        ) AS previous_aum

    FROM fact_aum
)

SELECT
    a.fund_house,
    d.full_date AS reporting_date,
    a.aum AS current_aum_crore,
    a.previous_aum,

    ROUND(
        a.aum - a.previous_aum,
        2
    ) AS aum_change_crore,

    ROUND(
        (a.aum - a.previous_aum) * 100.0 /
        NULLIF(a.previous_aum, 0),
        2
    ) AS aum_growth_pct

FROM aum_comparison a

JOIN dim_date d
    ON a.date_id = d.date_id

WHERE a.previous_aum IS NOT NULL

ORDER BY
    a.fund_house,
    a.date_id;

