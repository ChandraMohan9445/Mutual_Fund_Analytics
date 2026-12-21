# Mutual Fund Analytics

## Project Overview

This project explores mutual fund data using Python, Pandas, SQL, and Power BI. The goal is to build a data analytics workflow that helps examine mutual fund schemes, NAV trends, fund-house assets under management (AUM), investor transactions, scheme performance, and other industry indicators.

The project is being developed in stages:
1. Data ingestion and initial exploration
2. Data cleaning and validation
3. SQLite database design and loading
4. Analytical SQL queries
5. Power BI dashboard development
6. Business insights and documentation

## Day 1: Data Ingestion

Day 1 focuses on organising the project, loading the provided CSV datasets, exploring their structure, fetching NAV data from MFapi.in, and validating AMFI scheme codes.

### Day 1 tasks

- Set up the project folder structure and Git repository.
- Install the Python dependencies listed in `requirements.txt`.
- Load and inspect the 10 provided CSV datasets using Pandas.
- Fetch NAV history from MFapi.in for HDFC Top 100 Direct (scheme code `125497`).
- Fetch NAV data for five additional schemes:
  - SBI Bluechip (`119551`)
  - ICICI Bluechip (`120503`)
  - Nippon Large Cap (`118632`)
  - Axis Bluechip (`119092`)
  - Kotak Bluechip (`120841`)
- Explore fund houses, categories, sub-categories, and risk classifications in the fund master.
- Check whether the AMFI codes in the fund master are present in NAV history.
- Record observations and data-quality findings in `reports/Day_1_Data_Quality_Summary.md`.

## Project Structure

```text
Mutual_Fund_Analytics/
├── data/
│   ├── raw/                 # Original source CSVs and fetched NAV files
│   └── processed/           # Cleaned datasets (later stages)
├── notebooks/
│   └── 01_Data_Ingestion_and_Exploration.ipynb
├── scripts/
│   ├── data_ingestion.py
│   └── live_nav_fetch.py
├── sql/                     # SQL schema and analytical queries (later stages)
├── dashboard/               # Power BI dashboard files (later stages)
├── reports/
│   └── Day_1_Data_Quality_Summary.md
├── requirements.txt
├── README.md
└── .gitignore
```

## Environment Setup

Use Python 3.10 or later if possible.

### 1. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Git Bash:**

```bash
python -m venv venv
source venv/Scripts/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Run the scripts

Run these commands from the project root:

```bash
python scripts/data_ingestion.py
python scripts/live_nav_fetch.py
```

If your scripts use different filenames or locations, update the commands to match your actual project.

## Data Sources

- **Provided CSV datasets:** The 10 source datasets supplied for the project.
- **MFapi.in:** NAV data retrieved from the mutual fund API. Example endpoint: `https://api.mfapi.in/mf/125497`.

The `data/raw/` folder should contain the original source files. Keep source data unchanged; place cleaned versions in `data/processed/`.

## Tools and Technologies

- Python
- Pandas and NumPy
- Matplotlib, Seaborn, and Plotly
- Requests
- SQLAlchemy and SQLite
- Jupyter Notebook
- Git and GitHub
- Power BI (planned dashboard stage)

## Data Handling Notes

- Preserve the original source CSV files in `data/raw/`.
- Do not silently replace missing NAV values or remove unusual records during initial exploration.
- Treat invalid, missing, and duplicate records as data-quality findings to investigate.
- Keep the original AMFI scheme code as the scheme identifier when joining fund master and NAV history.
- Do not interpret a high NAV as proof that a mutual fund is better; NAV is the per-unit value of a scheme.

## Project Status

| Stage | Status |
|---|---|
| Project setup and folder structure | Day 1 |
| Data ingestion and initial exploration | Day 1 |
| NAV API extraction | Day 1 |
| AMFI code validation | Day 1 |
| Data cleaning and SQLite loading | Planned |
| SQL analysis | Planned |
| Power BI dashboard | Planned |

## Author

Chandra Mohan G.
