

PRAGMA foreign_keys = ON;

CREATE TABLE dim_fund (

    fund_id INTEGER PRIMARY KEY AUTOINCREMENT,

    amfi_code TEXT NOT NULL UNIQUE,

    scheme_name TEXT,

    fund_house TEXT,

    category TEXT,

    sub_category TEXT,

    plan TEXT,

    launch_date TEXT,

    benchmark TEXT,

    expense_ratio_pct REAL,

    exit_load_pct REAL,

    min_sip_amount REAL,

    min_lumpsum_amount REAL,

    fund_manager TEXT,

    risk_category TEXT,

    sebi_category_code TEXT

);


CREATE TABLE dim_date (

    date_id INTEGER PRIMARY KEY,

    full_date TEXT NOT NULL UNIQUE,

    year INTEGER NOT NULL,

    month INTEGER NOT NULL,

    month_name TEXT NOT NULL,

    quarter INTEGER NOT NULL,

    day INTEGER NOT NULL,

    day_name TEXT NOT NULL

);


CREATE TABLE fact_nav (

    nav_id INTEGER PRIMARY KEY AUTOINCREMENT,

    fund_id INTEGER NOT NULL,

    date_id INTEGER NOT NULL,

    nav REAL NOT NULL CHECK(nav > 0),

    nav_was_missing INTEGER DEFAULT 0,

    UNIQUE(fund_id, date_id),

    FOREIGN KEY(fund_id)
        REFERENCES dim_fund(fund_id),

    FOREIGN KEY(date_id)
        REFERENCES dim_date(date_id)

);


CREATE TABLE fact_transactions (

    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,

    fund_id INTEGER NOT NULL,

    date_id INTEGER NOT NULL,

    transaction_type TEXT NOT NULL
        CHECK(transaction_type IN
        ('SIP', 'Lumpsum', 'Redemption')),

    amount REAL NOT NULL CHECK(amount > 0),

    kyc_status TEXT
        CHECK(kyc_status IN ('Verified', 'Pending')),

    investor_id TEXT,

    state TEXT,

    city TEXT,

    city_tier TEXT,

    age_group TEXT,

    gender TEXT,

    annual_income_lakh REAL,

    payment_mode TEXT,

    FOREIGN KEY(fund_id)
        REFERENCES dim_fund(fund_id),

    FOREIGN KEY(date_id)
        REFERENCES dim_date(date_id)

);


CREATE TABLE fact_performance (

    performance_id INTEGER PRIMARY KEY AUTOINCREMENT,

    fund_id INTEGER NOT NULL UNIQUE,

    return_1yr_pct REAL,

    return_3yr_pct REAL,

    return_5yr_pct REAL,

    benchmark_3yr_pct REAL,

    alpha REAL,

    beta REAL,

    sharpe_ratio REAL,

    sortino_ratio REAL,

    std_dev_ann_pct REAL,

    max_drawdown_pct REAL,

    aum_crore REAL,

    expense_ratio_pct REAL,

    morningstar_rating INTEGER,

    risk_grade TEXT,

    expense_ratio_flag INTEGER,

    return_anomaly_flag INTEGER,

    FOREIGN KEY(fund_id)
        REFERENCES dim_fund(fund_id)

);


CREATE TABLE fact_aum (

    aum_id INTEGER PRIMARY KEY AUTOINCREMENT,

    fund_house TEXT NOT NULL,

    date_id INTEGER NOT NULL,

    aum REAL NOT NULL CHECK(aum >= 0),

    aum_lakh_crore REAL,

    num_schemes INTEGER,

    UNIQUE(fund_house, date_id),

    FOREIGN KEY(date_id)
        REFERENCES dim_date(date_id)

);

