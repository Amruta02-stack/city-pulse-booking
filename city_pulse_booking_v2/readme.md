# City Pulse Booking V2 – Capstone Project

## Team 7

**Team Members:**
- Mohammed Shafi-A25UG036
- Amruta Nagavi-AU25UG005(Repo Owner)
- Darsh Keshav-AU25UG011
- Samhitha-AU25UG050
- Madiha-AU25UG078

## Project Description

City Pulse Booking V2 is a **medallion-style data engineering and center analytics pipeline**. It processes appointment booking records from five cities — Mumbai, Pune, Bengaluru, Delhi, and Hyderabad — across five service lines: Wellness & Spa, Fitness Studio, Home Consultation, Personal Styling, and Tech Repair.

The raw export (`data/raw_data.csv`, 1,235 records) contains portal sync failures, member self-service edits, and front-desk overrides, which introduce duplicate IDs, mixed date formats, city-name typos, invalid numbers, and missing values. The pipeline cleans this data, enriches it with revenue and booking features, produces center KPIs, and generates chart images for leadership.

Unlike V1, the project is split into four layers so each step saves its output and the next layer reads it cleanly.

## Architecture

| Layer | Script | Purpose | Reads | Writes |
| :--- | :--- | :--- | :--- | :--- |
| Bronze | `scripts/bronze.py` | Data cleaning | `data/raw_data.csv` | `data/bronze_data.csv` |
| Silver | `scripts/silver.py` | Data enrichment | `data/bronze_data.csv` | `data/silver_data.csv` |
| Gold | `scripts/gold.py` | Center KPIs (supports `--city`) | `data/silver_data.csv` | `reports/gold_*.csv` |
| BI | `scripts/bi.py` | Business intelligence (charts) | `data/silver_data.csv`, `reports/gold_*.csv` | `reports/*.png` |

## Features

### Bronze Layer – Data Cleaning (`bronze.py`)

1. Remove exact duplicate rows and repeated `Booking_ID`s (keep the first valid record).
2. Strip spaces from all text columns; standardize casing for `Service_Category`, `Membership_Tier`, and `Booking_Status`; map payment abbreviations (`CC`, `DC`, `Wallet`, `Venue`, etc.) to full names, with nulls → `Unknown`.
3. Normalize city typos and casing (`Mumabi`, `Bangalore`, `New Delhi`, `hyd`, all-caps variants) to the five canonical cities.
4. Parse all four date formats with `format='mixed', dayfirst=True, errors='coerce'` and drop unparseable dates.
5. Convert text numbers (`two`, `three`), strip `$`/commas from `Slot_Fee` and `' days'` from `Lead_Time_Days`, then coerce to numeric.
6. Normalize voucher discounts to decimals (`15%` → `0.15`, `10` → `0.10`); nulls and out-of-range values reset to `0.0`.
7. Impute missing values: zone from city, member → `WALK-IN`, tier → `Standard`, bad fees → per-package median fee.
8. Drop invalid slot counts (`<= 0` or `> 20`) and replace negative lead times with the median.
9. Invalidate ratings outside `1.0–5.0` and impute with the per-service-category median (1 decimal place).
10. Assert zero remaining nulls, print a row-audit log, and export `data/bronze_data.csv`.

### Silver Layer – Data Enrichment (`silver.py`)

1. **Revenue features:** `Gross_Revenue`, `Net_Revenue`, and `Voucher_Amount`.
2. **Calendar features:** `Appointment_Month`, `Appointment_DayOfWeek`, and `Is_Weekend`.
3. **Voucher tier:** `0% (Full Price)`, `1%–10% (Low)`, `11%–20% (Medium)`, `>20% (Deep)`.
4. **Lead time bucket:** `Same-Day`, `Short (1–3 days)`, `Standard (4–7 days)`, `Advance (>7 days)`.
5. **Walk-in flag:** `Is_Walk_In` for `Member_ID == 'WALK-IN'`.
6. **Revenue loss:** `Revenue_Lost` = gross revenue for `Cancelled`/`No-Show`, otherwise `0`.
7. Verify zero nulls, round monetary columns to 2 decimals, print final shape and columns, and export `data/silver_data.csv`.

### Gold Layer – Business Analysis (`gold.py`)

1. **Executive KPIs:** attended bookings, slots, gross revenue, voucher discount, net revenue, and average booking value (ABV).
2. **City & zone leaderboard:** centers ranked by net revenue, booking count, ABV, and share of chain revenue.
3. **Service & package performance:** net revenue, slots, and average discount by service, plus the Top 5 packages.
4. **Monthly trend:** monthly net revenue, booking count, and month-over-month growth via `.pct_change()`.
5. **Day & lead time performance:** revenue, bookings, and ABV by weekday and by lead-time bucket.
6. **Membership tier analysis:** attended bookings, net revenue, ABV, and attendance rate per tier (including `WALK-IN`).
7. **Status & loss audit:** status distribution overall and by service, plus gross revenue lost to cancellations/no-shows.
8. **Lead time vs rating:** Pearson correlation and mean rating by lead-time bucket.
9. **Voucher elasticity:** average slots and average net revenue per booking across voucher tiers.
10. **Payment adoption:** booking count, revenue share, ABV, and a normalized city × payment crosstab.

Each summary is printed and exported to a CSV in `reports/` (for example `reports/gold_city_leaderboard.csv`).

### BI Layer – Visualizations (`bi.py`)

| # | Output File | Chart |
| :--- | :--- | :--- |
| 1 | `reports/01_kpi_summary.png` | Executive KPI summary card |
| 2 | `reports/02_city_revenue.png` | Net revenue by city with % share labels |
| 3 | `reports/03_service_revenue.png` | Net revenue by service category (horizontal bars) |
| 4 | `reports/04_top5_packages.png` | Top 5 packages by net revenue |
| 5 | `reports/05_monthly_trend.png` | Monthly net revenue with MoM growth annotations |
| 6 | `reports/06_day_and_leadtime.png` | Two-panel weekday and lead-time performance chart |
| 7 | `reports/07_membership_tier.png` | Net revenue and attendance rate by tier |
| 8 | `reports/08_booking_status.png` | Booking status distribution |
| 9 | `reports/09_leadtime_vs_rating.png` | Mean experience rating by lead-time bucket |
| 10 | `reports/10_voucher_tier.png` | Average net revenue per booking by voucher tier |
| 11 | `reports/11_payment_by_city.png` | Stacked payment-mode share by city |

## Technologies Used

- Python
- Pandas
- NumPy
- Matplotlib
- Bash

## File Structure

```text
city-pulse-booking/
├── readme.md
├── setup.sh
├── requirement.txt
├── data/
│   ├── raw_data.csv
│   ├── bronze_data.csv
│   └── silver_data.csv
├── scripts/
│   ├── bronze.py
│   ├── silver.py
│   ├── gold.py
│   └── bi.py
└── reports/
    ├── gold_*.csv
    └── *.png
```

## Setup & How to Run

1. Open the `city-pulse-booking` workspace in VS Code and launch the integrated terminal with Ctrl+grave accent (Windows/Linux) or Cmd+grave accent (macOS).
2. Set up folders, virtual environment, and dependencies:
   ```bash
   bash setup.sh
   ```
3. Select **Python: Select Interpreter** and choose `./.venv/bin/python` (Windows: `.venv\Scripts\activate`).
4. Run the layers in order — each one writes the file the next one reads:
   ```bash
   python scripts/bronze.py
   python scripts/silver.py
   python scripts/gold.py --city ALL
   python scripts/bi.py
   ```

## CLI Flags

| Script | Flag | Default | Purpose |
| :--- | :--- | :--- | :--- |
| `gold.py` | `--city` | `ALL` | Restrict the KPI run to one city (e.g. `--city Mumbai`) or all cities. |

Example:

```bash
python scripts/gold.py --city Mumbai
```

## Outputs

- `data/bronze_data.csv` – cleaned and validated booking records.
- `data/silver_data.csv` – enriched dataset with revenue, calendar, and segment features.
- `reports/gold_*.csv` – one summary table per Gold analysis.
- `reports/*.png` – 11 leadership charts generated by the BI layer.

## Key Findings

Findings will be filled in from the Gold summaries once `gold.py` is run. The V1 analysis of the same dataset showed that West leads revenue (~44%), Bengaluru and Mumbai are the top cities, UPI is the dominant payment mode (~38% of revenue), weekends account for only ~27% of bookings, and no-shows plus cancellations leak roughly $66K of gross value. These figures are a reference point for the V2 results.

## Embedded Charts

Charts are saved in `reports/` and can be embedded here once `bi.py` generates them, for example:

```markdown
![City Revenue](reports/02_city_revenue.png)
```

## Project Status

- **Bronze:** `bronze.py` implemented; `data/bronze_data.csv` generated.
- **Silver:** `silver.py` scaffolded; enrichment pending.
- **Gold:** `gold.py` scaffolded; KPI summaries pending.
- **BI:** `bi.py` scaffolded; charts pending.
