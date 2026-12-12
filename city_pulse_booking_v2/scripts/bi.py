
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


# Project paths
ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
SILVER = ROOT / "data" / "silver_data.csv"


# Read Gold summary CSV files
def read_gold(name):
    return pd.read_csv(REPORTS / f"gold_{name}.csv")


# Save charts as PNG files
def save(fig, filename):
    fig.tight_layout()
    fig.savefig(
        REPORTS / filename,
        dpi=150,
        bbox_inches="tight"
    )
    plt.close(fig)
    print(f"Saved {filename}")


# Common function for revenue bar charts
def revenue_bar(ax, data, x, title, y="Net_Revenue"):
    bars = ax.bar(data[x].astype(str), data[y])

    ax.set(
        title=title,
        xlabel=x.replace("_", " "),
        ylabel="Revenue (USD)"
    )

    ax.tick_params(axis="x", labelrotation=25)
    ax.ticklabel_format(axis="y", style="plain")
    ax.margins(y=0.18)

    return bars


def main():

    REPORTS.mkdir(parents=True, exist_ok=True)

    if not SILVER.exists():
        raise SystemExit("Run scripts/silver.py first.")

    if not (REPORTS / "gold_kpi_summary.csv").exists():
        raise SystemExit("Run scripts/gold.py --city ALL first.")

    silver = pd.read_csv(SILVER)
    kpi = read_gold("kpi_summary").iloc[0]

    # --------------------------------------------------
    # 1. Executive KPI Summary
    # --------------------------------------------------

    fig, ax = plt.subplots(figsize=(8, 4))

    ax.axis("off")

    rows = [
        [
            "Attended bookings",
            f"{kpi['Total_Attended_Bookings']:,.0f}"
        ],
        [
            "Total slots booked",
            f"{kpi['Total_Slots_Booked']:,.0f}"
        ],
        [
            "Gross revenue",
            f"${kpi['Gross_Revenue']:,.2f}"
        ],
        [
            "Total voucher discount",
            f"${kpi['Total_Voucher_Discount']:,.2f}"
        ],
        [
            "Net revenue",
            f"${kpi['Net_Revenue']:,.2f}"
        ],
        [
            "Average booking value",
            f"${kpi['ABV']:,.2f}"
        ]
    ]

    table = ax.table(
        cellText=rows,
        colLabels=["Metric", "Value"],
        loc="center",
        cellLoc="left"
    )

    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 1.7)

    ax.set_title("Executive KPI Summary - Attended Bookings")

    save(fig, "01_kpi_summary.png")


    # --------------------------------------------------
    # 2. City Revenue with Percentage Share
    # --------------------------------------------------

    city = read_gold("city_leaderboard").sort_values(
        "Net_Revenue",
        ascending=False
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = revenue_bar(
        ax,
        city,
        "Center_City",
        "Net Revenue by City"
    )

    ax.bar_label(
        bars,
        labels=[
            f"{v:.1f}%"
            for v in city["Revenue_Share_Pct"]
        ],
        padding=3
    )

    save(fig, "02_city_revenue.png")


    # --------------------------------------------------
    # 3. Service Category Revenue
    # --------------------------------------------------

    service = read_gold("service_performance").sort_values(
        "Net_Revenue"
    )

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.barh(
        service["Service_Category"],
        service["Net_Revenue"]
    )

    ax.set(
        title="Net Revenue by Service Category",
        xlabel="Net Revenue (USD)",
        ylabel="Service Category"
    )

    save(fig, "03_service_revenue.png")


    # --------------------------------------------------
    # 4. Top 5 Packages by Revenue
    # --------------------------------------------------

    packages = read_gold("top5_packages").sort_values(
        "Net_Revenue",
        ascending=False
    ).head(5)

    fig, ax = plt.subplots(figsize=(9, 5))

    revenue_bar(
        ax,
        packages,
        "Package_Code",
        "Top 5 Packages by Net Revenue"
    )

    save(fig, "04_top5_packages.png")


    # --------------------------------------------------
    # 5. Monthly Revenue Trend and MoM Growth
    # --------------------------------------------------

    monthly = read_gold("monthly_trend")

    # Handle the month column exported by Gold
    if "Appointment_Month" in monthly.columns:
        month_col = "Appointment_Month"
    else:
        month_col = "index"

    monthly = monthly.sort_values(month_col)

    fig, ax = plt.subplots(figsize=(12, 5))

    x = range(len(monthly))

    ax.plot(
        x,
        monthly["Net_Revenue"],
        marker="o"
    )

    ax.set_xticks(
        list(x),
        monthly[month_col].astype(str),
        rotation=45
    )

    growth = pd.to_numeric(
        monthly["MoM_Growth_Pct"],
        errors="coerce"
    )

    for i, (revenue, change) in enumerate(
        zip(monthly["Net_Revenue"], growth)
    ):
        if pd.notna(change) and pd.notna(revenue):
            ax.annotate(
                f"{change:+.1f}%",
                (i, revenue),
                xytext=(0, 9),
                textcoords="offset points",
                ha="center",
                fontsize=8
            )

    ax.set(
        title="Monthly Net Revenue and MoM Growth",
        xlabel="Month",
        ylabel="Net Revenue (USD)"
    )

    ax.margins(y=0.2)

    save(fig, "05_monthly_trend.png")


    # --------------------------------------------------
    # 6. Weekday and Lead Time Performance
    # --------------------------------------------------

    weekday = read_gold("weekday_performance")

    days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    weekday = weekday.set_index(
        "Appointment_DayOfWeek"
    ).reindex(days).reset_index()

    lead = read_gold("lead_time_performance")

    fig, axes = plt.subplots(
        1, 2,
        figsize=(14, 5)
    )

    revenue_bar(
        axes[0],
        weekday,
        "Appointment_DayOfWeek",
        "Revenue by Weekday"
    )

    revenue_bar(
        axes[1],
        lead,
        "Lead_Time_Bucket",
        "Revenue by Lead Time"
    )

    save(fig, "06_day_and_leadtime.png")


    # --------------------------------------------------
    # 7. Membership Tier Revenue and Attendance Rate
    # --------------------------------------------------

    members = read_gold("membership_performance")

    fig, axes = plt.subplots(
        1, 2,
        figsize=(12, 5)
    )

    revenue_bar(
        axes[0],
        members,
        "Membership_Tier",
        "Revenue by Membership Tier"
    )

    bars = axes[1].bar(
        members["Membership_Tier"],
        members["Attendance_Rate_Pct"]
    )

    axes[1].set(
        title="Attendance Rate by Membership Tier",
        xlabel="Membership Tier",
        ylabel="Attendance Rate (%)",
        ylim=(0, 110)
    )

    axes[1].bar_label(
        bars,
        fmt="%.1f%%",
        padding=3
    )

    axes[1].tick_params(
        axis="x",
        labelrotation=25
    )

    save(fig, "07_membership_tier.png")


    # --------------------------------------------------
    # 8. Booking Status Distribution
    # --------------------------------------------------

    status = silver["Booking_Status"].value_counts()

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.pie(
        status.values,
        labels=status.index,
        autopct="%1.1f%%",
        startangle=90
    )

    ax.set_title("Booking Status Distribution")

    save(fig, "08_booking_status.png")


    # --------------------------------------------------
    # 9. Lead Time vs Experience Rating
    # --------------------------------------------------

    rating = read_gold("lead_time_rating")

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = ax.bar(
        rating["Lead_Time_Bucket"],
        rating["Mean_Experience_Rating"]
    )

    ax.bar_label(
        bars,
        fmt="%.2f",
        padding=3
    )

    ax.set(
        title="Mean Experience Rating by Lead Time",
        xlabel="Lead Time Bucket",
        ylabel="Mean Experience Rating (out of 5)",
        ylim=(0, 5.5)
    )

    ax.tick_params(
        axis="x",
        labelrotation=20
    )

    save(fig, "09_leadtime_vs_rating.png")


    # --------------------------------------------------
    # 10. Voucher Tier Performance
    # --------------------------------------------------

    vouchers = read_gold("voucher_tier_performance")

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = revenue_bar(
        ax,
        vouchers,
        "Voucher_Tier",
        "Average Net Revenue by Voucher Tier",
        y="Avg_Net_Revenue_Per_Booking"
    )

    ax.set_ylabel(
        "Average Net Revenue per Booking (USD)"
    )

    ax.bar_label(
        bars,
        fmt="%.2f",
        padding=3
    )

    save(fig, "10_voucher_tier.png")


    # --------------------------------------------------
    # 11. Payment Mode Share by City
    # --------------------------------------------------

    payments = read_gold("payment_by_city").set_index(
        "Center_City"
    )

    fig, ax = plt.subplots(figsize=(10, 5))

    payments.plot(
        kind="bar",
        stacked=True,
        ax=ax
    )

    ax.set(
        title="Payment Mode Share by City",
        xlabel="City",
        ylabel="Booking Share (%)",
        ylim=(0, 100.1)
    )

    ax.tick_params(
        axis="x",
        labelrotation=0
    )

    ax.legend(
        title="Payment Mode",
        bbox_to_anchor=(1.02, 1),
        loc="upper left"
    )

    save(fig, "11_payment_by_city.png")


    print("\nBI completed: 11 charts saved in reports/.")


if __name__ == "__main__":
    main()
