import requests
import pandas as pd
import time
from pathlib import Path

print("Libraries imported successfully!")


# 1. Define the dataset folder
DATA_PATH = Path(
    r"M:\Bluestock Fintech\Mutual_Fund_Analytics\data\raw"
)

DATA_PATH.mkdir(parents=True, exist_ok=True)

# 2. Define the five mutual fund schemes
schemes = {
    "SBI_Bluechip": 119551,
    "ICICI_Bluechip": 120503,
    "Nippon_Large_Cap": 118632,
    "Axis_Bluechip": 119092,
    "Kotak_Bluechip": 120841
}

# 3. API base URL
BASE_URL = "https://api.mfapi.in/mf"

# 4. Store all NAV records
all_nav_data = []

# 5. Fetch latest NAV for each scheme
for scheme_name, scheme_code in schemes.items():

    print(f"\nFetching NAV: {scheme_name}")

    try:
        url = f"{BASE_URL}/{scheme_code}/latest"

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        # Parse JSON response
        nav_json = response.json()

        if nav_json.get("status") != "SUCCESS":
            print(f"API returned unsuccessful status for {scheme_name}")
            continue

        metadata = nav_json["meta"]
        nav_records = nav_json["data"]

        if not nav_records:
            print(f"No NAV records found for {scheme_name}")
            continue

        # Convert NAV records into DataFrame
        df = pd.DataFrame(nav_records)

        # Add scheme metadata
        df["scheme_code"] = metadata["scheme_code"]
        df["scheme_name"] = metadata["scheme_name"]
        df["fund_house"] = metadata["fund_house"]
        df["scheme_category"] = metadata["scheme_category"]

        # Add to master dataset
        all_nav_data.append(df)

        # Save individual raw CSV
        file_name = f"{scheme_name}_latest_NAV.csv"
        file_path = DATA_PATH / file_name

        df.to_csv(file_path, index=False)

        print("Successfully fetched!")
        print("Actual Scheme Name:", metadata["scheme_name"])
        print("NAV Date:", df["date"].iloc[0])
        print("NAV Value:", df["nav"].iloc[0])
        print("Saved:", file_name)

        # Small pause between API requests
        time.sleep(1)

    except Exception as e:
        print(f"Error fetching {scheme_name}: {e}")


# 6. Combine all five schemes into one master DataFrame
if all_nav_data:

    master_df = pd.concat(all_nav_data, ignore_index=True)

    # Save combined raw CSV
    master_file = DATA_PATH / "All_5_Mutual_Funds_Latest_NAV.csv"

    master_df.to_csv(master_file, index=False)

    print("\n" + "=" * 60)
    print("ALL SCHEMES FETCHED SUCCESSFULLY")
    print("=" * 60)

    print("\nTotal Schemes Fetched:", master_df["scheme_code"].nunique())
    print("Master Dataset Shape:", master_df.shape)

    print("\nMaster Dataset:")
    display(master_df)

    print("\nMaster CSV Saved:", master_file)

else:
    print("\nNo NAV data was successfully fetched.")


print("Dataset Shape:", master_df.shape)

print("\nData Types:")
print(master_df.dtypes)

print("\nFirst 5 Records:")
display(master_df.head())

print("\nMissing Values:")
print(master_df.isnull().sum())

print("\nDuplicate Records:")
print(master_df.duplicated().sum())


# Display available dataset names
print("Available datasets:")
print(list(datasets.keys()))


# Load Fund Master and NAV History using actual dictionary keys

fund_master = datasets[
    "1788499983024-b042c300-01_fund_master"
].copy()

nav_history = datasets[
    "1788499983331-4389156d-02_nav_history"
].copy()

# Display dataset information
print("Fund Master Shape:", fund_master.shape)
print("NAV History Shape:", nav_history.shape)

print("\nFund Master Columns:")
print(fund_master.columns.tolist())

print("\nNAV History Columns:")
print(nav_history.columns.tolist())


print("Fund Master Preview:")
display(fund_master.head())

print("\nNAV History Preview:")
display(nav_history.head())


print("Fund Master Columns:")
for col in fund_master.columns:
    print(col)


# Explore unique fund houses
print("UNIQUE FUND HOUSES:")
print(fund_master["fund_house"].dropna().unique())

print("\nUNIQUE FUND CATEGORIES:")
print(fund_master["category"].dropna().unique())

print("\nUNIQUE FUND SUB-CATEGORIES:")
print(fund_master["sub_category"].dropna().unique())

print("\nUNIQUE RISK CATEGORIES:")
print(fund_master["risk_category"].dropna().unique())


print("Fund House Distribution:")
display(fund_master["fund_house"].value_counts())

print("\nCategory Distribution:")
display(fund_master["category"].value_counts())

print("\nSub-Category Distribution:")
display(fund_master["sub_category"].value_counts())

print("\nRisk Category Distribution:")
display(fund_master["risk_category"].value_counts())


print(nav_history.columns.tolist())


# Standardize AMFI codes
fund_master["amfi_code"] = (
    fund_master["amfi_code"].astype("string").str.strip()
)

nav_history["amfi_code"] = (
    nav_history["amfi_code"].astype("string").str.strip()
)

# Compare unique codes
master_codes = set(fund_master["amfi_code"].dropna())
nav_codes = set(nav_history["amfi_code"].dropna())

matched_codes = master_codes.intersection(nav_codes)
missing_codes = master_codes.difference(nav_codes)

print("Fund Master Unique Codes:", len(master_codes))
print("NAV History Unique Codes:", len(nav_codes))
print("Matched Codes:", len(matched_codes))
print("Missing Codes:", len(missing_codes))

print("\nMissing AMFI Codes:")
print(sorted(missing_codes))


print(nav_history.columns.tolist())


# Standardize AMFI scheme codes
fund_master["amfi_code"] = (
    fund_master["amfi_code"]
    .astype("string")
    .str.strip()
)

nav_history["amfi_code"] = (
    nav_history["amfi_code"]
    .astype("string")
    .str.strip()
)

# Get unique AMFI codes
master_codes = set(fund_master["amfi_code"].dropna())
nav_codes = set(nav_history["amfi_code"].dropna())

# Compare scheme codes
matched_codes = master_codes.intersection(nav_codes)
missing_codes = master_codes.difference(nav_codes)

# Display validation results
print("Total Unique AMFI Codes in Fund Master:", len(master_codes))
print("Total Unique AMFI Codes in NAV History:", len(nav_codes))
print("Matched AMFI Codes:", len(matched_codes))
print("Missing AMFI Codes:", len(missing_codes))

print("\nAMFI Codes Missing in NAV History:")
print(sorted(missing_codes))


unmatched_funds = fund_master[
    ~fund_master["amfi_code"].isin(nav_codes)
]

display(unmatched_funds)


# Calculate match percentage
match_percentage = (
    len(matched_codes) / len(master_codes) * 100
    if len(master_codes) > 0 else 0
)

print("Match Percentage:", round(match_percentage, 2), "%")

quality_summary = pd.DataFrame({
    "Metric": [
        "Fund Master Records",
        "NAV History Records",
        "Unique AMFI Codes in Fund Master",
        "Unique AMFI Codes in NAV History",
        "Matched AMFI Codes",
        "Missing AMFI Codes",
        "Match Percentage"
    ],
    "Value": [
        len(fund_master),
        len(nav_history),
        len(master_codes),
        len(nav_codes),
        len(matched_codes),
        len(missing_codes),
        round(match_percentage, 2)
    ]
})

display(quality_summary)


if len(missing_codes) == 0:
    conclusion = "All Fund Master AMFI codes exist in NAV History."
else:
    conclusion = (
        f"{len(missing_codes)} AMFI codes from Fund Master "
        "are missing in NAV History and require investigation."
    )

print("\nDATA QUALITY CONCLUSION:")
print(conclusion)


# Calculate validation metrics
total_master = len(master_codes)
total_matched = len(matched_codes)
total_missing = len(missing_codes)

match_percentage = (
    total_matched / total_master * 100
    if total_master > 0 else 0
)

# Generate data quality summary
quality_summary = pd.DataFrame({
    "Metric": [
        "Total Fund Master Records",
        "Unique AMFI Scheme Codes",
        "Unique NAV History Scheme Codes",
        "Matched Scheme Codes",
        "Missing Scheme Codes",
        "Fund Master Missing AMFI Codes",
        "Duplicate Fund Master Codes",
        "AMFI Code Match Percentage"
    ],

    "Value": [
        len(fund_master),
        total_master,
        len(nav_codes),
        total_matched,
        total_missing,
        fund_master["amfi_code"].isna().sum(),
        fund_master["amfi_code"].duplicated().sum(),
        round(match_percentage, 2)
    ]
})

display(quality_summary)


report_path = Path(
    r"M:\Bluestock Fintech\Mutual_Fund_Analytics\reports"
)

report_path.mkdir(parents=True, exist_ok=True)

quality_summary.to_csv(
    report_path / "fund_master_data_quality_summary.csv",
    index=False
)

print("Data quality summary saved successfully!")
