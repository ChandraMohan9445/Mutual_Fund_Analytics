"""
Bluestock Mutual Fund Analytics - ETL Pipeline

Place this file in: bluestock_mf_capstone/scripts/etl_pipeline.py

Expected input files are in data/raw/. Cleaned CSVs are written to
data/processed/, SQLite is written to data/db/bluestock_mf.db, and
SQL/documentation outputs are written to sql/ and reports/.

Run from the project root:
    python scripts/etl_pipeline.py

The pipeline rebuilds the SQLite database on each run to avoid duplicate
fact rows. Use --no-rebuild only when you intentionally want to retain the
existing database (the script will then stop if target tables already exist).
"""

from __future__ import annotations

import argparse
import logging
import sqlite3
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, event, text


# ---------------------------------------------------------------------
# 1. PROJECT PATHS AND SETTINGS
# ---------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = PROJECT_ROOT / "data" / "raw"
PROCESSED_PATH = PROJECT_ROOT / "data" / "processed"
DB_PATH = PROJECT_ROOT / "data" / "db" / "bluestock_mf.db"
SQL_PATH = PROJECT_ROOT / "sql"
REPORTS_PATH = PROJECT_ROOT / "reports"

SOURCE_FILES = {
    "fund_master": "1788499983024-b042c300-01_fund_master.csv",
    "nav_history": "1788499983331-4389156d-02_nav_history.csv",
    "investor_transactions": "1788499980509-304c1255-08_investor_transactions.csv",
    "scheme_performance": "1788499985420-bb134abf-07_scheme_performance.csv",
    "portfolio_holdings": "1788499982117-e3d6ab98-09_portfolio_holdings.csv",
    "benchmark_indices": "1788499982615-f9647ab2-10_benchmark_indices.csv",
    "aum_by_fund_house": "1788499984134-b0cbf625-03_aum_by_fund_house.csv",
    "monthly_sip_inflows": "1788499984405-d702a6c6-04_monthly_sip_inflows.csv",
    "category_inflows": "1788499984721-4b860901-05_category_inflows.csv",
    "industry_folio_count": "1788499985036-da4a0c4a-06_industry_folio_count.csv",
}

TABLE_NAMES = [
    "dim_fund", "dim_date", "fact_nav", "fact_transactions",
    "fact_performance", "fact_aum"
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger("bluestock_etl")


def create_project_directories() -> None:
    for folder in [RAW_PATH, PROCESSED_PATH, DB_PATH.parent, SQL_PATH, REPORTS_PATH]:
        folder.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------
# 2. LOAD THE TEN RAW DATASETS
# ---------------------------------------------------------------------

def load_raw_datasets() -> Dict[str, pd.DataFrame]:
    datasets = {}
    for name, filename in SOURCE_FILES.items():
        file_path = RAW_PATH / filename
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required raw dataset is missing: {file_path}\n"
                "Check the filename in SOURCE_FILES and place the CSV in data/raw/."
            )
        datasets[name] = pd.read_csv(file_path)
        logger.info("Loaded %-24s %s", name, datasets[name].shape)
    return datasets


def require_columns(df: pd.DataFrame, required: list[str], dataset_name: str) -> None:
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(f"{dataset_name} is missing required columns: {missing}")


def clean_amfi_code(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip()


# ---------------------------------------------------------------------
# 3. CLEANING FUNCTIONS - BASED ON THE NOTEBOOK CELLS
# ---------------------------------------------------------------------

def clean_nav_history(df: pd.DataFrame) -> pd.DataFrame:
    require_columns(df, ["amfi_code", "date", "nav"], "nav_history")
    data = df.copy()
    data["amfi_code"] = clean_amfi_code(data["amfi_code"])
    data["date"] = pd.to_datetime(data["date"], errors="coerce", dayfirst=True).dt.normalize()
    data["nav"] = pd.to_numeric(data["nav"], errors="coerce")
    data = data.dropna(subset=["amfi_code", "date"])
    data = data[data["amfi_code"].ne("")].copy()
    data = data.sort_values(["amfi_code", "date"])
    data = data.drop_duplicates(["amfi_code", "date"], keep="last")

    nav_parts = []
    for code, group in data.groupby("amfi_code"):
        group = group.set_index("date").sort_index()
        calendar = pd.date_range(group.index.min(), group.index.max(), freq="D")
        expanded = group.reindex(calendar)
        expanded.index.name = "date"
        expanded["amfi_code"] = code
        # True means the NAV value was absent in the original source row
        # or the date itself had to be inserted into the daily calendar.
        expanded["nav_was_missing"] = expanded["nav"].isna()
        expanded["nav"] = expanded["nav"].ffill()
        nav_parts.append(expanded.reset_index())

    if not nav_parts:
        raise ValueError("No valid NAV observations remain after date/code validation.")

    result = pd.concat(nav_parts, ignore_index=True)
    result = result[result["nav"].notna() & (result["nav"] > 0)].copy()
    result = (
        result.sort_values(["amfi_code", "date"])
        .drop_duplicates(["amfi_code", "date"], keep="last")
        .reset_index(drop=True)
    )
    result["nav_was_missing"] = result["nav_was_missing"].astype(bool)
    return result


def clean_transactions(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    required = [
        "amfi_code", "transaction_date", "transaction_type",
        "amount_inr", "kyc_status"
    ]
    require_columns(df, required, "investor_transactions")
    data = df.copy()
    data["amfi_code"] = clean_amfi_code(data["amfi_code"])
    data["transaction_date"] = pd.to_datetime(
        data["transaction_date"], errors="coerce", dayfirst=True
    )
    type_mapping = {
        "SIP": "SIP",
        "LUMPSUM": "Lumpsum",
        "LUMP SUM": "Lumpsum",
        "LUMP-SUM": "Lumpsum",
        "REDEMPTION": "Redemption",
    }
    data["transaction_type"] = (
        data["transaction_type"].astype("string").str.strip().str.upper().map(type_mapping)
    )
    data["amount_inr"] = pd.to_numeric(data["amount_inr"], errors="coerce")
    data["kyc_status"] = data["kyc_status"].astype("string").str.strip().str.title()

    allowed_kyc = ["Verified", "Pending"]
    valid_amount = data["amount_inr"] > 0
    valid_type = data["transaction_type"].isin(["SIP", "Lumpsum", "Redemption"])
    valid_kyc = data["kyc_status"].isin(allowed_kyc)
    valid_date = data["transaction_date"].notna()
    valid_code = data["amfi_code"].notna() & data["amfi_code"].ne("")

    rejects = data[~(valid_amount & valid_type & valid_kyc & valid_date & valid_code)].copy()
    clean = data[valid_amount & valid_type & valid_kyc & valid_date & valid_code].copy()
    clean = clean.drop_duplicates().sort_values("transaction_date").reset_index(drop=True)
    return clean, rejects


def clean_scheme_performance(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    require_columns(df, ["amfi_code"], "scheme_performance")
    data = df.copy()
    data["amfi_code"] = clean_amfi_code(data["amfi_code"])
    numeric_columns = [
        "return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
        "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio",
        "sortino_ratio", "std_dev_ann_pct", "max_drawdown_pct",
        "aum_crore", "expense_ratio_pct", "morningstar_rating",
    ]
    for col in numeric_columns:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    return_columns = [
        c for c in ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct"]
        if c in data.columns
    ]
    data["return_anomaly_flag"] = False
    for col in return_columns:
        data["return_anomaly_flag"] |= data[col].abs() > 200

    if "expense_ratio_pct" in data.columns:
        data["expense_ratio_valid"] = data["expense_ratio_pct"].between(0.1, 2.5)
    else:
        data["expense_ratio_valid"] = False

    anomalies = data[
        data["return_anomaly_flag"] | ~data["expense_ratio_valid"]
    ].copy()

    clean = (
        data.dropna(subset=["amfi_code"])
        .drop_duplicates(subset=["amfi_code"], keep="last")
        .reset_index(drop=True)
    )
    return clean, anomalies


def clean_portfolio_holdings(df: pd.DataFrame) -> pd.DataFrame:
    required = ["amfi_code", "portfolio_date", "weight_pct", "market_value_cr", "current_price_inr"]
    require_columns(df, required, "portfolio_holdings")
    data = df.copy()
    data["amfi_code"] = pd.to_numeric(data["amfi_code"], errors="coerce")
    data["portfolio_date"] = pd.to_datetime(data["portfolio_date"], errors="coerce", dayfirst=True)
    for col in ["weight_pct", "market_value_cr", "current_price_inr"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=required)
    data = data[
        (data["amfi_code"] > 0)
        & (data["weight_pct"] >= 0)
        & (data["market_value_cr"] >= 0)
        & (data["current_price_inr"] > 0)
    ]
    return data.drop_duplicates().sort_values(
        ["amfi_code", "portfolio_date"]
    ).reset_index(drop=True)


def clean_benchmark_indices(df: pd.DataFrame) -> pd.DataFrame:
    require_columns(df, ["date", "index_name", "close_value"], "benchmark_indices")
    data = df.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce", dayfirst=True)
    data["close_value"] = pd.to_numeric(data["close_value"], errors="coerce")
    data = data.dropna(subset=["date", "index_name", "close_value"])
    data = data[data["close_value"] > 0]
    return data.drop_duplicates().sort_values(
        ["index_name", "date"]
    ).reset_index(drop=True)


def clean_monthly_sip_inflows(df: pd.DataFrame) -> pd.DataFrame:
    required = [
        "month", "sip_inflow_crore", "active_sip_accounts_crore",
        "new_sip_accounts_lakh", "sip_aum_lakh_crore"
    ]
    require_columns(df, required, "monthly_sip_inflows")
    data = df.copy()
    data["month"] = pd.to_datetime(data["month"], format="%Y-%m", errors="coerce")
    numeric = [
        "sip_inflow_crore", "active_sip_accounts_crore",
        "new_sip_accounts_lakh", "sip_aum_lakh_crore", "yoy_growth_pct"
    ]
    for col in numeric:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    # YoY growth is allowed to be null in the first 12 months.
    data = data.dropna(subset=required)
    nonnegative_cols = [
        "sip_inflow_crore", "active_sip_accounts_crore",
        "new_sip_accounts_lakh", "sip_aum_lakh_crore"
    ]
    data = data[(data[nonnegative_cols] >= 0).all(axis=1)]
    return data.drop_duplicates().sort_values("month").reset_index(drop=True)


def clean_category_inflows(df: pd.DataFrame) -> pd.DataFrame:
    required = ["month", "category", "net_inflow_crore"]
    require_columns(df, required, "category_inflows")
    data = df.copy()
    data["month"] = pd.to_datetime(data["month"], format="%Y-%m", errors="coerce")
    data["net_inflow_crore"] = pd.to_numeric(data["net_inflow_crore"], errors="coerce")
    data = data.dropna(subset=required)
    return data.drop_duplicates().sort_values(
        ["month", "category"]
    ).reset_index(drop=True)


def clean_industry_folio_count(df: pd.DataFrame) -> pd.DataFrame:
    required = [
        "month", "total_folios_crore", "equity_folios_crore",
        "debt_folios_crore", "hybrid_folios_crore", "others_folios_crore"
    ]
    require_columns(df, required, "industry_folio_count")
    data = df.copy()
    data["month"] = pd.to_datetime(data["month"], format="%Y-%m", errors="coerce")
    numeric = required[1:]
    for col in numeric:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=required)
    data = data[(data[numeric] >= 0).all(axis=1)]
    return data.drop_duplicates().sort_values("month").reset_index(drop=True)


def clean_fund_master(df: pd.DataFrame) -> pd.DataFrame:
    require_columns(df, ["amfi_code"], "fund_master")
    data = df.copy()
    data["amfi_code"] = clean_amfi_code(data["amfi_code"])
    data = data.dropna(subset=["amfi_code"])
    data = data[data["amfi_code"].ne("")]
    for col in ["expense_ratio_pct", "exit_load_pct", "min_sip_amount", "min_lumpsum_amount"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    return data.drop_duplicates(
        subset=["amfi_code"], keep="last"
    ).reset_index(drop=True)


def clean_aum_by_fund_house(df: pd.DataFrame) -> pd.DataFrame:
    required = ["date", "fund_house", "aum_crore", "num_schemes"]
    require_columns(df, required, "aum_by_fund_house")
    data = df.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce", dayfirst=True)
    for col in ["aum_lakh_crore", "aum_crore", "num_schemes"]:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=required)
    data = data[(data["aum_crore"] >= 0) & (data["num_schemes"] >= 0)]
    # The fact table has one row per fund house and date.
    return data.drop_duplicates(
        subset=["fund_house", "date"], keep="last"
    ).sort_values(["fund_house", "date"]).reset_index(drop=True)


def clean_all_datasets(datasets: Dict[str, pd.DataFrame]) -> tuple[dict, dict]:
    cleaned = {}
    rejects = {}

    cleaned["fund_master"] = clean_fund_master(datasets["fund_master"])
    cleaned["nav_history"] = clean_nav_history(datasets["nav_history"])

    cleaned["investor_transactions"], rejects["transaction_rejects"] = clean_transactions(
        datasets["investor_transactions"]
    )
    cleaned["scheme_performance"], rejects["performance_anomalies"] = clean_scheme_performance(
        datasets["scheme_performance"]
    )
    cleaned["portfolio_holdings"] = clean_portfolio_holdings(datasets["portfolio_holdings"])
    cleaned["benchmark_indices"] = clean_benchmark_indices(datasets["benchmark_indices"])
    cleaned["aum_by_fund_house"] = clean_aum_by_fund_house(datasets["aum_by_fund_house"])
    cleaned["monthly_sip_inflows"] = clean_monthly_sip_inflows(datasets["monthly_sip_inflows"])
    cleaned["category_inflows"] = clean_category_inflows(datasets["category_inflows"])
    cleaned["industry_folio_count"] = clean_industry_folio_count(datasets["industry_folio_count"])
    return cleaned, rejects


# ---------------------------------------------------------------------
# 4. SAVE CLEANED DATASETS AND QUALITY REPORTS
# ---------------------------------------------------------------------

def save_cleaned_datasets(cleaned: dict, rejects: dict) -> None:
    for name, df in cleaned.items():
        output = PROCESSED_PATH / f"{name}_clean.csv"
        df.to_csv(output, index=False)
        logger.info("Saved %s (%s rows)", output.name, len(df))

    for name, df in rejects.items():
        output = REPORTS_PATH / f"{name}.csv"
        df.to_csv(output, index=False)
        logger.info("Saved audit file %s (%s rows)", output.name, len(df))

    quality = pd.DataFrame([
        {
            "dataset": name,
            "rows": len(df),
            "columns": len(df.columns),
            "duplicate_rows": int(df.duplicated().sum()),
            "missing_values": int(df.isna().sum().sum()),
        }
        for name, df in cleaned.items()
    ])
    quality.to_csv(REPORTS_PATH / "data_quality_summary.csv", index=False)


# ---------------------------------------------------------------------
# 5. STAR-SCHEMA DATABASE
# ---------------------------------------------------------------------

SCHEMA_SQL = """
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
    FOREIGN KEY(fund_id) REFERENCES dim_fund(fund_id),
    FOREIGN KEY(date_id) REFERENCES dim_date(date_id)
);

CREATE TABLE fact_transactions (
    transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    fund_id INTEGER NOT NULL,
    date_id INTEGER NOT NULL,
    transaction_type TEXT NOT NULL CHECK(transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount REAL NOT NULL CHECK(amount > 0),
    kyc_status TEXT CHECK(kyc_status IN ('Verified', 'Pending')),
    investor_id TEXT,
    state TEXT,
    city TEXT,
    city_tier TEXT,
    age_group TEXT,
    gender TEXT,
    annual_income_lakh REAL,
    payment_mode TEXT,
    FOREIGN KEY(fund_id) REFERENCES dim_fund(fund_id),
    FOREIGN KEY(date_id) REFERENCES dim_date(date_id)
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
    morningstar_rating REAL,
    risk_grade TEXT,
    expense_ratio_flag INTEGER,
    return_anomaly_flag INTEGER,
    FOREIGN KEY(fund_id) REFERENCES dim_fund(fund_id)
);

CREATE TABLE fact_aum (
    aum_id INTEGER PRIMARY KEY AUTOINCREMENT,
    fund_house TEXT NOT NULL,
    date_id INTEGER NOT NULL,
    aum REAL NOT NULL CHECK(aum >= 0),
    aum_lakh_crore REAL,
    num_schemes INTEGER,
    UNIQUE(fund_house, date_id),
    FOREIGN KEY(date_id) REFERENCES dim_date(date_id)
);
"""


def build_database(cleaned: dict, rebuild: bool = True) -> None:
    if DB_PATH.exists():
        if rebuild:
            DB_PATH.unlink()
            logger.info("Removed previous database for a clean rebuild: %s", DB_PATH)
        else:
            raise FileExistsError(
                f"{DB_PATH} already exists. Run with the default rebuild option "
                "or remove/rename the old database."
            )

    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA_SQL)

    engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    try:
        fund = cleaned["fund_master"].copy()
        fund_columns = [
            "amfi_code", "scheme_name", "fund_house", "category", "sub_category",
            "plan", "launch_date", "benchmark", "expense_ratio_pct", "exit_load_pct",
            "min_sip_amount", "min_lumpsum_amount", "fund_manager", "risk_category",
            "sebi_category_code",
        ]
        fund = fund.reindex(columns=fund_columns)
        fund["amfi_code"] = fund["amfi_code"].astype(str).str.strip()
        fund = fund.drop_duplicates("amfi_code")
        fund.to_sql("dim_fund", engine, if_exists="append", index=False)

        # Build a shared date dimension from NAV, transactions and AUM dates.
        all_dates = pd.concat([
            pd.to_datetime(cleaned["nav_history"]["date"]),
            pd.to_datetime(cleaned["investor_transactions"]["transaction_date"]),
            pd.to_datetime(cleaned["aum_by_fund_house"]["date"]),
        ], ignore_index=True).dropna().dt.normalize().drop_duplicates().sort_values()

        date_values = pd.Series(all_dates).reset_index(drop=True)
        date_df = pd.DataFrame({"full_date": date_values.dt.strftime("%Y-%m-%d")})
        parsed = pd.to_datetime(date_df["full_date"])
        date_df["date_id"] = parsed.dt.strftime("%Y%m%d").astype(int)
        date_df["year"] = parsed.dt.year
        date_df["month"] = parsed.dt.month
        date_df["month_name"] = parsed.dt.month_name()
        date_df["quarter"] = parsed.dt.quarter
        date_df["day"] = parsed.dt.day
        date_df["day_name"] = parsed.dt.day_name()
        date_df = date_df[
            ["date_id", "full_date", "year", "month", "month_name", "quarter", "day", "day_name"]
        ]
        date_df.to_sql("dim_date", engine, if_exists="append", index=False)

        fund_map = pd.read_sql("SELECT fund_id, amfi_code FROM dim_fund", engine)
        date_map = pd.read_sql("SELECT date_id, full_date FROM dim_date", engine)
        fund_map["amfi_code"] = fund_map["amfi_code"].astype(str).str.strip()
        date_map["full_date"] = pd.to_datetime(date_map["full_date"]).dt.strftime("%Y-%m-%d")

        # NAV fact
        nav = cleaned["nav_history"].copy()
        nav["amfi_code"] = nav["amfi_code"].astype(str).str.strip()
        nav["full_date"] = pd.to_datetime(nav["date"]).dt.strftime("%Y-%m-%d")
        nav = nav.merge(fund_map, on="amfi_code", how="left").merge(date_map, on="full_date", how="left")
        if nav[["fund_id", "date_id"]].isna().any().any():
            raise ValueError("Some NAV rows do not match a fund or date dimension key.")
        nav["nav_was_missing"] = nav["nav_was_missing"].astype(int)
        nav = nav[["fund_id", "date_id", "nav", "nav_was_missing"]]
        nav = nav.drop_duplicates(["fund_id", "date_id"], keep="last")
        nav.to_sql("fact_nav", engine, if_exists="append", index=False)

        # Investor transaction fact
        tx = cleaned["investor_transactions"].copy()
        tx["amfi_code"] = tx["amfi_code"].astype(str).str.strip()
        tx["full_date"] = pd.to_datetime(tx["transaction_date"]).dt.strftime("%Y-%m-%d")
        tx = tx.merge(fund_map, on="amfi_code", how="left").merge(date_map, on="full_date", how="left")
        if tx[["fund_id", "date_id"]].isna().any().any():
            raise ValueError("Some transaction rows do not match a fund or date dimension key.")
        tx = tx.rename(columns={"amount_inr": "amount"})
        tx_columns = [
            "fund_id", "date_id", "transaction_type", "amount", "kyc_status",
            "investor_id", "state", "city", "city_tier", "age_group", "gender",
            "annual_income_lakh", "payment_mode",
        ]
        tx.reindex(columns=tx_columns).to_sql(
            "fact_transactions", engine, if_exists="append", index=False
        )

        # Scheme performance fact
        perf = cleaned["scheme_performance"].copy()
        perf["amfi_code"] = perf["amfi_code"].astype(str).str.strip()
        perf = perf.merge(fund_map, on="amfi_code", how="left")
        if perf["fund_id"].isna().any():
            raise ValueError("Some performance rows do not match dim_fund.")
        perf["expense_ratio_flag"] = (
            pd.to_numeric(perf.get("expense_ratio_pct"), errors="coerce") < 1
        ).fillna(False).astype(int)
        perf["return_anomaly_flag"] = perf["return_anomaly_flag"].fillna(False).astype(int)
        perf_columns = [
            "fund_id", "return_1yr_pct", "return_3yr_pct", "return_5yr_pct",
            "benchmark_3yr_pct", "alpha", "beta", "sharpe_ratio", "sortino_ratio",
            "std_dev_ann_pct", "max_drawdown_pct", "aum_crore", "expense_ratio_pct",
            "morningstar_rating", "risk_grade", "expense_ratio_flag", "return_anomaly_flag",
        ]
        perf.reindex(columns=perf_columns).to_sql(
            "fact_performance", engine, if_exists="append", index=False
        )

        # Fund-house AUM fact
        aum = cleaned["aum_by_fund_house"].copy()
        aum["full_date"] = pd.to_datetime(aum["date"]).dt.strftime("%Y-%m-%d")
        aum = aum.merge(date_map, on="full_date", how="left")
        if aum["date_id"].isna().any():
            raise ValueError("Some AUM rows do not match dim_date.")
        aum = aum.rename(columns={"aum_crore": "aum"})
        aum = aum[
            ["fund_house", "date_id", "aum", "aum_lakh_crore", "num_schemes"]
        ].drop_duplicates(["fund_house", "date_id"], keep="last")
        aum.to_sql("fact_aum", engine, if_exists="append", index=False)

        verify_database(engine, {
            "dim_fund": len(fund),
            "dim_date": len(date_df),
            "fact_nav": len(nav),
            "fact_transactions": len(tx),
            "fact_performance": len(perf),
            "fact_aum": len(aum),
        })
    finally:
        engine.dispose()


def verify_database(engine, expected_counts: dict) -> None:
    with engine.connect() as conn:
        for table in TABLE_NAMES:
            actual = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
            expected = expected_counts[table]
            logger.info("%-22s expected=%s actual=%s", table, expected, actual)
            if actual != expected:
                raise AssertionError(f"Row count mismatch in {table}: {actual} != {expected}")

        fk_errors = conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise AssertionError(f"Foreign-key integrity errors: {fk_errors[:10]}")

        invalid_nav = conn.execute(
            text("SELECT COUNT(*) FROM fact_nav WHERE nav <= 0")
        ).scalar_one()
        invalid_tx = conn.execute(
            text("SELECT COUNT(*) FROM fact_transactions WHERE amount <= 0")
        ).scalar_one()
        duplicate_nav = conn.execute(text("""
            SELECT COUNT(*) FROM (
                SELECT fund_id, date_id FROM fact_nav
                GROUP BY fund_id, date_id HAVING COUNT(*) > 1
            )
        """)).scalar_one()

        if invalid_nav or invalid_tx or duplicate_nav:
            raise AssertionError(
                f"Database validation failed: invalid_nav={invalid_nav}, "
                f"invalid_transactions={invalid_tx}, duplicate_nav={duplicate_nav}"
            )
    logger.info("Database row counts, foreign keys and data checks passed.")


# ---------------------------------------------------------------------
# 6. SQL FILES AND DATA DICTIONARY
# ---------------------------------------------------------------------

QUERIES = {
    "Top 5 Funds by AUM": """
SELECT f.amfi_code, f.scheme_name, f.fund_house, p.aum_crore
FROM fact_performance p
JOIN dim_fund f ON p.fund_id = f.fund_id
WHERE p.aum_crore IS NOT NULL
ORDER BY p.aum_crore DESC
LIMIT 5;
""",
    "Average NAV Per Month": """
SELECT d.year, d.month, d.month_name, ROUND(AVG(n.nav), 4) AS average_nav
FROM fact_nav n JOIN dim_date d ON n.date_id = d.date_id
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;
""",
    "SIP Year-on-Year Growth": """
WITH yearly_sip AS (
    SELECT d.year, SUM(t.amount) AS total_sip_amount
    FROM fact_transactions t JOIN dim_date d ON t.date_id = d.date_id
    WHERE t.transaction_type = 'SIP' GROUP BY d.year
),
sip_comparison AS (
    SELECT year, total_sip_amount,
           LAG(total_sip_amount) OVER (ORDER BY year) AS previous_year_sip
    FROM yearly_sip
)
SELECT year, total_sip_amount, previous_year_sip,
       ROUND((total_sip_amount - previous_year_sip) * 100.0 /
       NULLIF(previous_year_sip, 0), 2) AS yoy_growth_pct
FROM sip_comparison ORDER BY year;
""",
    "Transactions by State": """
SELECT state, COUNT(*) AS total_transactions,
       ROUND(SUM(amount), 2) AS total_amount_inr
FROM fact_transactions GROUP BY state ORDER BY total_amount_inr DESC;
""",
    "Funds with Expense Ratio Below 1 Percent": """
SELECT f.amfi_code, f.scheme_name, f.fund_house, p.expense_ratio_pct
FROM fact_performance p JOIN dim_fund f ON p.fund_id = f.fund_id
WHERE p.expense_ratio_pct < 1 ORDER BY p.expense_ratio_pct ASC;
""",
    "Top 10 Funds by One-Year Return": """
SELECT f.scheme_name, f.fund_house, f.category,
       p.return_1yr_pct, p.return_3yr_pct, p.return_5yr_pct
FROM fact_performance p JOIN dim_fund f ON p.fund_id = f.fund_id
WHERE p.return_1yr_pct IS NOT NULL
ORDER BY p.return_1yr_pct DESC LIMIT 10;
""",
    "Scheme Distribution by Category": """
SELECT category, sub_category, COUNT(*) AS total_schemes
FROM dim_fund GROUP BY category, sub_category ORDER BY total_schemes DESC;
""",
    "Transactions by Transaction Type": """
SELECT transaction_type, COUNT(*) AS total_transactions,
       ROUND(SUM(amount), 2) AS total_amount_inr,
       ROUND(AVG(amount), 2) AS average_transaction_amount
FROM fact_transactions GROUP BY transaction_type ORDER BY total_amount_inr DESC;
""",
    "Latest AUM by Fund House": """
WITH latest_aum AS (
    SELECT fund_house, MAX(date_id) AS latest_date_id
    FROM fact_aum GROUP BY fund_house
)
SELECT a.fund_house, a.aum AS latest_aum_crore, d.full_date AS reporting_date
FROM fact_aum a JOIN latest_aum l
ON a.fund_house = l.fund_house AND a.date_id = l.latest_date_id
JOIN dim_date d ON a.date_id = d.date_id ORDER BY a.aum DESC;
""",
    "AUM Growth by Fund House": """
WITH aum_comparison AS (
    SELECT fund_house, date_id, aum,
           LAG(aum) OVER (PARTITION BY fund_house ORDER BY date_id) AS previous_aum
    FROM fact_aum
)
SELECT a.fund_house, d.full_date AS reporting_date, a.aum AS current_aum_crore,
       a.previous_aum, ROUND(a.aum - a.previous_aum, 2) AS aum_change_crore,
       ROUND((a.aum - a.previous_aum) * 100.0 / NULLIF(a.previous_aum, 0), 2) AS aum_growth_pct
FROM aum_comparison a JOIN dim_date d ON a.date_id = d.date_id
WHERE a.previous_aum IS NOT NULL ORDER BY a.fund_house, a.date_id;
""",
}


def write_project_documentation(cleaned: dict) -> None:
    (SQL_PATH / "schema.sql").write_text(SCHEMA_SQL.strip() + "\n", encoding="utf-8")
    query_text = "\n\n".join(
        f"-- {name}\n{sql.strip()}" for name, sql in QUERIES.items()
    )
    (SQL_PATH / "queries.sql").write_text(query_text + "\n", encoding="utf-8")

    definitions = {
        "amfi_code": "Unique AMFI identifier for a mutual fund scheme.",
        "scheme_name": "Official name of the mutual fund scheme.",
        "fund_house": "Asset management company managing the mutual fund.",
        "nav": "Net Asset Value per mutual fund unit.",
        "nav_was_missing": "True when the NAV was filled or the calendar date was inserted.",
        "transaction_type": "SIP, Lumpsum or Redemption.",
        "amount_inr": "Investor transaction amount in Indian Rupees.",
        "expense_ratio_pct": "Annual scheme expense ratio expressed as a percentage.",
        "aum_crore": "Assets under management expressed in crore INR.",
    }
    lines = [
        "# Mutual Fund Analytics - Data Dictionary", "",
        "Database: `data/db/bluestock_mf.db`", "",
        "## Cleaned CSV datasets", ""
    ]
    for name, df in cleaned.items():
        lines += [f"### `{name}_clean.csv`", "", "| Column | Data type | Description |",
                  "|---|---|---|"]
        for col in df.columns:
            lines.append(
                f"| `{col}` | `{df[col].dtype}` | "
                f"{definitions.get(col, 'Source field: ' + col.replace('_', ' '))} |"
            )
        lines.append("")
    lines += [
        "## Database tables", "",
        "| Table | Purpose |", "|---|---|",
        "| `dim_fund` | Mutual fund scheme details |",
        "| `dim_date` | Calendar/date attributes |",
        "| `fact_nav` | Historical NAV observations |",
        "| `fact_transactions` | Investor transactions |",
        "| `fact_performance` | Scheme return and risk metrics |",
        "| `fact_aum` | Fund-house AUM observations |", "",
        "## Important validation rules", "",
        "- NAV must be greater than zero.",
        "- Transaction amount must be greater than zero.",
        "- Transaction type must be SIP, Lumpsum or Redemption.",
        "- KYC status must be Verified or Pending.",
        "- NAV dates inserted or filled by forward-fill are marked by `nav_was_missing`.",
        "- YoY SIP growth may legitimately be missing for the first 12 months.",
    ]
    (REPORTS_PATH / "data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------
# 7. MAIN PIPELINE
# ---------------------------------------------------------------------

def run_pipeline(rebuild_database: bool = True) -> None:
    create_project_directories()
    logger.info("Project root: %s", PROJECT_ROOT)

    raw = load_raw_datasets()
    cleaned, rejects = clean_all_datasets(raw)
    save_cleaned_datasets(cleaned, rejects)
    build_database(cleaned, rebuild=rebuild_database)
    write_project_documentation(cleaned)

    logger.info("ETL pipeline completed successfully.")
    logger.info("Cleaned CSVs: %s", PROCESSED_PATH)
    logger.info("SQLite database: %s", DB_PATH)
    logger.info("SQL files: %s", SQL_PATH)
    logger.info("Reports: %s", REPORTS_PATH)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the Bluestock mutual fund ETL pipeline.")
    parser.add_argument(
        "--no-rebuild",
        action="store_true",
        help="Do not delete/recreate an existing database; the script will stop if it exists.",
    )
    args = parser.parse_args()
    run_pipeline(rebuild_database=not args.no_rebuild)
