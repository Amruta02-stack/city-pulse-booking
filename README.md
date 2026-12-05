# City Pulse Booking – Capstone Project

## Team 7

**Team Members:**
- Mohammed Shafi-A25UG036
- Amruta Nagavi-AU25UG005(Repo Owner)
- Darsh Keshav-AU25UGXXX
- Samhitha-AU25UGXXX
- Madiha-AU25UGXXX


## Project Description

City Pulse Booking is a data cleaning and analysis project that processes appointment booking data across five cities. The objective is to clean raw data and generate meaningful business insights using Python and Pandas.

## Features

## Data Cleaning

- Duplicate booking removal.
- Text and payment mode standardization.
- City name correction.
- Date format standardization.
- Numerical data conversion.
- Voucher discount normalization.
- Missing value handling using defaults and median values.
- Slots, lead-time and rating validation.
- Feature engineering for booking values, months and weekdays.
- Data quality verification and cleaned CSV export.

## Data Analysis
- Executive booking KPIs and revenue calculation.
- Zone-wise and city-wise revenue ranking.
- Service category performance and top 5 package identification.
- Monthly revenue trends and month-over-month growth analysis.
- Day-of-week demand and weekend vs weekday comparison.
- Membership tier performance and repeat booking rate.
- Booking status distribution and revenue leakage analysis.
- Lead-time correlation with experience ratings and no-show rates.
- Voucher discount impact on booking volume and spending.
- Payment mode adoption and city-wise payment preferences.
- Analysis report generation and CSV export.

## Technologies Used

- Python
- Pandas
- NumPy
- Bash

## File Structure

```text
city-pulse-booking/
├── data/
│   ├── raw_data.csv
│   ├── cleaned_booking_data.csv
│   └── booking_summary_report.csv
├── scripts/
|  ├── clean.py
|  └── analysis.py
├── setup.sh 
└── requirement.txt
```

## How to Run

1. Install dependencies:

   ```bash
   pip install -r requirement.txt
   ```

2. Run the data cleaning script:

   ```bash
   python scripts/clean.py
   ```

3. Run the data analysis script:

   ```bash
   python scripts/analysis.py
   ```

## Output

- `cleaned_booking_data.csv` – Cleaned and validated dataset.
- `booking_summary_report.csv` – Business insights and analytical results.

## Project Status

Data cleaning completed. Business analysis in progress.
