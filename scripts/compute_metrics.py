"""
Bluestock Mutual Fund Analytics - Performance Metrics

Place this file in: bluestock_mf_capstone/scripts/compute_metrics.py

Reads the cleaned NAV and benchmark CSVs produced by etl_pipeline.py.
Writes fund scorecard, alpha/beta, tracking error, daily returns and chart
outputs into reports/.

Run from the project root:
    python scripts/compute_metrics.py

Methodology:
- Returns use actual NAV observations only. Rows flagged nav_was_missing=True
  are excluded so weekends/holidays do not create artificial zero returns.
- CAGR uses 252 trading observations per year.
- Risk-free annual rate is a 6.5% modelling assumption, converted to daily.
- Alpha and beta are estimated against NIFTY100 using daily OLS regression.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.stats import linregress


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_PATH = PROJECT_ROOT / "data" / "processed"
REPORTS_PATH = PROJECT_ROOT / "reports"

TRADING_DAYS = 252
RISK_FREE_ANNUAL = 0.065
MIN_REGRESSION_OBSERVATIONS = 30

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger("bluestock_metrics")


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    nav_path = PROCESSED_PATH / "nav_history_clean.csv"
    benchmark_path = PROCESSED_PATH / "benchmark_indices_clean.csv"
    scheme_path = PROCESSED_PATH / "scheme_performance_clean.csv"

    for path in [nav_path, benchmark_path, scheme_path]:
        if not path.exists():
            raise FileNotFoundError(
                f"Required input not found: {path}\n"
                "Run scripts/etl_pipeline.py first."
            )

    nav = pd.read_csv(nav_path, parse_dates=["date"])
    benchmarks = pd.read_csv(benchmark_path, parse_dates=["date"])
    scheme_info = pd.read_csv(scheme_path)

    required_nav = {"amfi_code", "date", "nav", "nav_was_missing"}
    missing_nav = required_nav - set(nav.columns)
    if missing_nav:
        raise ValueError(
            "nav_history_clean.csv is missing required fields "
            f"{sorted(missing_nav)}. Re-run the ETL pipeline so the "
            "nav_was_missing flag is generated."
        )

    nav["amfi_code"] = pd.to_numeric(nav["amfi_code"], errors="coerce")
    nav["nav"] = pd.to_numeric(nav["nav"], errors="coerce")
    nav["nav_was_missing"] = (
        nav["nav_was_missing"].astype(str).str.strip().str.lower()
        .isin(["true", "1", "yes"])
    )

    # Use only original NAV observation dates for return and risk calculations.
    # Filled weekends/holidays remain in the processed CSV and SQLite database.
    nav = nav[~nav["nav_was_missing"]].copy()
    nav = nav.dropna(subset=["amfi_code", "date", "nav"])
    nav = nav[nav["nav"] > 0].copy()
    nav["amfi_code"] = nav["amfi_code"].astype(int)
    nav = (
        nav.sort_values(["amfi_code", "date"])
        .drop_duplicates(["amfi_code", "date"], keep="last")
        .reset_index(drop=True)
    )

    benchmarks["close_value"] = pd.to_numeric(benchmarks["close_value"], errors="coerce")
    benchmarks = benchmarks.dropna(subset=["date", "index_name", "close_value"])
    benchmarks = benchmarks[benchmarks["close_value"] > 0].copy()
    benchmarks = (
        benchmarks.sort_values(["index_name", "date"])
        .drop_duplicates(["index_name", "date"], keep="last")
        .reset_index(drop=True)
    )

    scheme_info["amfi_code"] = pd.to_numeric(scheme_info["amfi_code"], errors="coerce")
    logger.info("Actual NAV schemes: %s | observations: %s",
                nav["amfi_code"].nunique(), len(nav))
    logger.info("Benchmark indices: %s", sorted(benchmarks["index_name"].astype(str).unique()))
    logger.info("Actual NAV date range: %s to %s", nav["date"].min(), nav["date"].max())
    return nav, benchmarks, scheme_info


def calculate_daily_returns(nav: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    nav = nav.copy()
    nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()
    daily_returns = nav.dropna(subset=["daily_return"]).copy()

    daily_summary = (
        daily_returns.groupby("amfi_code")["daily_return"]
        .agg(
            observations="count",
            mean="mean",
            std="std",
            minimum="min",
            median="median",
            maximum="max",
        )
        .reset_index()
    )
    daily_summary["extreme_daily_move_flag"] = (
        (daily_summary["minimum"] < -0.25) | (daily_summary["maximum"] > 0.25)
    )
    return daily_returns, daily_summary


def calculate_cagr(group: pd.DataFrame, years: int) -> float:
    """
    CAGR using a 252-trading-day annualisation convention.

    Find an actual observation at or before the target calendar anniversary,
    then count actual NAV observation intervals between start and end.
    If the history is shorter than the requested period, return NaN.
    """
    group = group.sort_values("date").reset_index(drop=True)
    if len(group) < 2:
        return np.nan

    end = group.iloc[-1]
    target_date = end["date"] - pd.DateOffset(years=years)
    eligible = group[group["date"] <= target_date]
    if eligible.empty:
        return np.nan

    start = eligible.iloc[-1]
    start_position = int(eligible.index[-1])
    end_position = len(group) - 1
    trading_intervals = end_position - start_position

    if trading_intervals <= 0 or start["nav"] <= 0:
        return np.nan

    return (end["nav"] / start["nav"]) ** (TRADING_DAYS / trading_intervals) - 1


def build_cagr_table(nav: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for code, group in nav.groupby("amfi_code"):
        rows.append({
            "amfi_code": code,
            "cagr_1yr": calculate_cagr(group, 1),
            "cagr_3yr": calculate_cagr(group, 3),
            "cagr_5yr": calculate_cagr(group, 5),
        })
    return pd.DataFrame(rows)


def calculate_risk_metrics(daily_returns: pd.DataFrame) -> pd.DataFrame:
    risk_free_daily = (1 + RISK_FREE_ANNUAL) ** (1 / TRADING_DAYS) - 1
    rows = []

    for code, group in daily_returns.groupby("amfi_code"):
        returns = group["daily_return"].dropna()
        downside = returns[returns < 0]
        daily_std = returns.std(ddof=1)
        downside_std = downside.std(ddof=1) if len(downside) > 1 else np.nan

        sharpe = (
            ((returns.mean() - risk_free_daily) / daily_std) * np.sqrt(TRADING_DAYS)
            if pd.notna(daily_std) and daily_std > 0 else np.nan
        )
        sortino = (
            ((returns.mean() - risk_free_daily) / downside_std) * np.sqrt(TRADING_DAYS)
            if pd.notna(downside_std) and downside_std > 0 else np.nan
        )

        rows.append({
            "amfi_code": code,
            "sharpe_ratio_calculated": sharpe,
            "sortino_ratio_calculated": sortino,
            "daily_volatility": daily_std,
            "negative_return_days": int(len(downside)),
        })

    return pd.DataFrame(rows)


def normalise_index_name(series: pd.Series) -> pd.Series:
    return (
        series.astype(str).str.upper()
        .str.replace(" ", "", regex=False)
        .str.replace("_", "", regex=False)
        .str.replace("-", "", regex=False)
    )


def calculate_alpha_beta(
    daily_returns: pd.DataFrame,
    benchmarks: pd.DataFrame
) -> pd.DataFrame:
    benchmark_data = benchmarks.copy()
    benchmark_data["index_key"] = normalise_index_name(benchmark_data["index_name"])
    nifty100 = benchmark_data[benchmark_data["index_key"] == "NIFTY100"].copy()

    if nifty100.empty:
        logger.warning("NIFTY100 benchmark was not found; alpha and beta will be NaN.")
        return pd.DataFrame({
            "amfi_code": sorted(daily_returns["amfi_code"].unique()),
            "alpha_annualized": np.nan,
            "beta": np.nan,
            "regression_r_squared": np.nan,
            "regression_observations": 0,
        })

    nifty100 = nifty100.sort_values("date")
    nifty100["benchmark_return"] = nifty100["close_value"].pct_change()
    nifty100_returns = nifty100[["date", "benchmark_return"]].dropna()

    rows = []
    for code, group in daily_returns.groupby("amfi_code"):
        joined = (
            group[["date", "daily_return"]]
            .merge(nifty100_returns, on="date", how="inner")
            .dropna()
        )
        if (
            len(joined) < MIN_REGRESSION_OBSERVATIONS
            or joined["benchmark_return"].nunique() < 2
        ):
            rows.append({
                "amfi_code": code,
                "alpha_annualized": np.nan,
                "beta": np.nan,
                "regression_r_squared": np.nan,
                "regression_observations": len(joined),
            })
            continue

        fit = linregress(joined["benchmark_return"], joined["daily_return"])
        rows.append({
            "amfi_code": code,
            "alpha_annualized": fit.intercept * TRADING_DAYS,
            "beta": fit.slope,
            "regression_r_squared": fit.rvalue ** 2,
            "regression_observations": len(joined),
        })

    return pd.DataFrame(rows)


def calculate_max_drawdown(nav: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for code, group in nav.groupby("amfi_code"):
        group = group.sort_values("date").copy().reset_index(drop=True)
        group["running_max"] = group["nav"].cummax()
        group["drawdown"] = group["nav"] / group["running_max"] - 1

        trough_position = int(group["drawdown"].idxmin())
        trough = group.iloc[trough_position]
        peak_candidates = group.iloc[:trough_position + 1]
        peak = peak_candidates.loc[peak_candidates["nav"].idxmax()]

        rows.append({
            "amfi_code": code,
            "max_drawdown": trough["drawdown"],
            "drawdown_peak_date": peak["date"],
            "drawdown_trough_date": trough["date"],
        })
    return pd.DataFrame(rows)


def rank_score(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    # pandas ascending=True gives the lowest value the lowest percentile score.
    return series.rank(pct=True, ascending=higher_is_better) * 100


def build_scorecard(
    cagr_table: pd.DataFrame,
    risk_table: pd.DataFrame,
    alpha_beta: pd.DataFrame,
    drawdown_table: pd.DataFrame,
    scheme_info: pd.DataFrame,
) -> pd.DataFrame:
    scorecard = (
        cagr_table.merge(risk_table, on="amfi_code", how="left")
        .merge(alpha_beta, on="amfi_code", how="left")
        .merge(drawdown_table, on="amfi_code", how="left")
    )

    if "expense_ratio_pct" in scheme_info.columns:
        expense = scheme_info[["amfi_code", "expense_ratio_pct"]].drop_duplicates("amfi_code")
        scorecard = scorecard.merge(expense, on="amfi_code", how="left")
    else:
        scorecard["expense_ratio_pct"] = np.nan

    scorecard["return_score"] = rank_score(scorecard["cagr_3yr"], True)
    scorecard["sharpe_score"] = rank_score(scorecard["sharpe_ratio_calculated"], True)
    scorecard["alpha_score"] = rank_score(scorecard["alpha_annualized"], True)
    scorecard["expense_score"] = rank_score(scorecard["expense_ratio_pct"], False)
    # Drawdowns are negative; a value closer to zero is better.
    scorecard["drawdown_score"] = rank_score(scorecard["max_drawdown"], True)

    scorecard["fund_score"] = (
        0.30 * scorecard["return_score"]
        + 0.25 * scorecard["sharpe_score"]
        + 0.20 * scorecard["alpha_score"]
        + 0.15 * scorecard["expense_score"]
        + 0.10 * scorecard["drawdown_score"]
    )
    scorecard["fund_rank"] = (
        scorecard["fund_score"].rank(ascending=False, method="min").astype("Int64")
    )

    metadata_columns = [
        col for col in ["amfi_code", "scheme_name", "fund_house", "category"]
        if col in scheme_info.columns
    ]
    if "scheme_name" in metadata_columns:
        metadata = scheme_info[metadata_columns].drop_duplicates("amfi_code")
        scorecard = metadata.merge(scorecard, on="amfi_code", how="right")

    return scorecard.sort_values("fund_rank", na_position="last").reset_index(drop=True)


def create_benchmark_chart_and_tracking_error(
    nav: pd.DataFrame,
    daily_returns: pd.DataFrame,
    benchmarks: pd.DataFrame,
    scorecard: pd.DataFrame,
) -> pd.DataFrame:
    if nav.empty or scorecard.empty:
        logger.warning("Skipping benchmark chart because NAV or scorecard is empty.")
        return pd.DataFrame()

    latest_date = nav["date"].max()
    start_date = latest_date - pd.DateOffset(years=3)
    benchmark_data = benchmarks.copy()
    benchmark_data["index_key"] = normalise_index_name(benchmark_data["index_name"])
    wanted = ["NIFTY50", "NIFTY100"]

    bench3 = benchmark_data[
        benchmark_data["index_key"].isin(wanted)
        & benchmark_data["date"].between(start_date, latest_date)
    ].copy()
    bench3["rebased"] = bench3.groupby("index_key")["close_value"].transform(
        lambda values: values / values.iloc[0] * 100
    )

    top5_codes = scorecard.sort_values("fund_rank")["amfi_code"].head(5).tolist()
    nav3 = nav[
        nav["amfi_code"].isin(top5_codes)
        & nav["date"].between(start_date, latest_date)
    ].copy()
    nav3["rebased"] = nav3.groupby("amfi_code")["nav"].transform(
        lambda values: values / values.iloc[0] * 100
    )

    plt.figure(figsize=(14, 7))
    for code in top5_codes:
        series = nav3[nav3["amfi_code"] == code]
        info = scorecard[scorecard["amfi_code"] == code]
        label = (
            str(info["scheme_name"].iloc[0])
            if "scheme_name" in info.columns and not info.empty
            else str(code)
        )
        if not series.empty:
            plt.plot(series["date"], series["rebased"], label=label)

    for key in wanted:
        series = bench3[bench3["index_key"] == key]
        if not series.empty:
            plt.plot(series["date"], series["rebased"], "--", label=key)

    plt.title("Top 5 Funds vs NIFTY 50 and NIFTY 100 - 3 Years")
    plt.xlabel("Date")
    plt.ylabel("Growth of 100 (rebased)")
    plt.grid(alpha=0.3)
    plt.legend()
    plt.tight_layout()
    chart_path = REPORTS_PATH / "benchmark_comparison_top5.png"
    plt.savefig(chart_path, dpi=300, bbox_inches="tight")
    plt.close()
    logger.info("Saved benchmark chart: %s", chart_path)

    tracking_rows = []
    for code in top5_codes:
        fund = daily_returns[
            (daily_returns["amfi_code"] == code)
            & (daily_returns["date"] >= start_date)
        ][["date", "daily_return"]]

        for key in wanted:
            benchmark_series = benchmark_data[
                benchmark_data["index_key"] == key
            ].sort_values("date")[["date", "close_value"]].copy()
            benchmark_series["benchmark_return"] = benchmark_series["close_value"].pct_change()
            joined = fund.merge(
                benchmark_series[["date", "benchmark_return"]],
                on="date",
                how="inner",
            ).dropna()

            tracking_error = (
                (joined["daily_return"] - joined["benchmark_return"]).std(ddof=1)
                * np.sqrt(TRADING_DAYS)
                if len(joined) > 1 else np.nan
            )
            tracking_rows.append({
                "amfi_code": code,
                "benchmark": key,
                "tracking_error_annualized": tracking_error,
                "overlap_observations": len(joined),
            })

    return pd.DataFrame(tracking_rows)


def run_analysis() -> None:
    REPORTS_PATH.mkdir(parents=True, exist_ok=True)
    nav, benchmarks, scheme_info = load_inputs()

    daily_returns, daily_summary = calculate_daily_returns(nav)
    cagr_table = build_cagr_table(nav)
    risk_table = calculate_risk_metrics(daily_returns)
    alpha_beta = calculate_alpha_beta(daily_returns, benchmarks)
    drawdown_table = calculate_max_drawdown(nav)

    scorecard = build_scorecard(
        cagr_table, risk_table, alpha_beta, drawdown_table, scheme_info
    )
    tracking_error = create_benchmark_chart_and_tracking_error(
        nav, daily_returns, benchmarks, scorecard
    )

    # Save detailed outputs.
    daily_returns.to_csv(REPORTS_PATH / "daily_returns.csv", index=False)
    daily_summary.to_csv(REPORTS_PATH / "daily_return_summary.csv", index=False)
    cagr_table.to_csv(REPORTS_PATH / "cagr_comparison.csv", index=False)
    risk_table.to_csv(REPORTS_PATH / "risk_metrics.csv", index=False)
    alpha_beta.to_csv(REPORTS_PATH / "alpha_beta.csv", index=False)
    drawdown_table.to_csv(REPORTS_PATH / "max_drawdown.csv", index=False)
    scorecard.to_csv(REPORTS_PATH / "fund_scorecard.csv", index=False)
    tracking_error.to_csv(REPORTS_PATH / "tracking_error.csv", index=False)

    logger.info("Performance analysis completed.")
    logger.info("Schemes in NAV: %s", nav["amfi_code"].nunique())
    logger.info("Schemes in scorecard: %s", scorecard["amfi_code"].nunique())
    logger.info("Daily return observations: %s", len(daily_returns))
    logger.info("Reports saved in: %s", REPORTS_PATH)


if __name__ == "__main__":
    run_analysis()
