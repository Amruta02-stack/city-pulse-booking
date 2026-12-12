"""Summarize Silver booking data for the Gold reports and BI charts."""

import argparse
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SILVER_PATH = ROOT / "data" / "silver_data.csv"
CITIES = ("Mumbai", "Pune", "Bengaluru", "Delhi", "Hyderabad")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
LEAD_BUCKETS = ("Same-Day", "Short (1–3 days)", "Standard (4–7 days)", "Advance (>7 days)")
VOUCHER_TIERS = ("0% (Full Price)", "1%–10% (Low)", "11%–20% (Medium)", ">20% (Deep)")
MEMBERSHIP_TIERS = ("Standard", "Silver", "Gold", "Platinum", "WALK-IN")
STATUSES = ("Attended", "Cancelled", "No-Show", "Rescheduled")


def percent(numerator, denominator):
    """Divide by a Series while leaving undefined percentages blank in CSV."""
    return numerator.div(denominator.where(denominator.ne(0))).mul(100)


def booking_performance(attended, dimensions, order=None):
    summary = attended.groupby(dimensions, observed=True).agg(
        Net_Revenue=("Net_Revenue", "sum"),
        Booking_Count=("Booking_ID", "size"),
    )
    if order is not None:
        summary = summary.reindex(order, fill_value=0)
    summary["ABV"] = summary["Net_Revenue"].div(
        summary["Booking_Count"].where(summary["Booking_Count"].ne(0))
    )
    return summary


def status_breakdown(bookings):
    overall = bookings.groupby("Booking_Status").agg(
        Booking_Count=("Booking_ID", "size"),
        Revenue_Lost=("Revenue_Lost", "sum"),
    ).reindex(STATUSES, fill_value=0)
    overall["Booking_Share_Pct"] = overall["Booking_Count"].div(len(bookings)).mul(100)

    category_status = pd.MultiIndex.from_product(
        [sorted(bookings["Service_Category"].unique()), STATUSES],
        names=["Service_Category", "Booking_Status"],
    )
    by_service = bookings.groupby(["Service_Category", "Booking_Status"]).agg(
        Booking_Count=("Booking_ID", "size"),
        Revenue_Lost=("Revenue_Lost", "sum"),
    ).reindex(category_status, fill_value=0)
    category_counts = by_service.groupby(level="Service_Category")["Booking_Count"].transform("sum")
    by_service["Booking_Share_Pct"] = percent(by_service["Booking_Count"], category_counts)
    return overall, by_service


def build_reports(bookings, chain_revenue):
    attended = bookings.loc[bookings["Booking_Status"].eq("Attended")]
    booking_count = len(attended)
    net_revenue = attended["Net_Revenue"].sum()

    kpis = pd.DataFrame([{
        "Total_Attended_Bookings": booking_count,
        "Total_Slots_Booked": attended["Slots_Booked"].sum(),
        "Gross_Revenue": attended["Gross_Revenue"].sum(),
        "Total_Voucher_Discount": attended["Voucher_Amount"].sum(),
        "Net_Revenue": net_revenue,
        "ABV": net_revenue / (booking_count or float("nan")),
    }])

    city = booking_performance(attended, ["Center_Zone", "Center_City"])
    city = city.sort_values("Net_Revenue", ascending=False, kind="stable")
    city["Revenue_Share_Pct"] = city["Net_Revenue"].div(chain_revenue or float("nan")).mul(100)

    service = attended.groupby("Service_Category").agg(
        Net_Revenue=("Net_Revenue", "sum"),
        Slots_Booked=("Slots_Booked", "sum"),
        Avg_Voucher_Discount_Pct=("Voucher_Discount", "mean"),
    ).sort_values("Net_Revenue", ascending=False, kind="stable")
    service["Avg_Voucher_Discount_Pct"] *= 100
    packages = attended.groupby("Package_Code")[["Net_Revenue"]].sum()
    packages = packages.sort_values("Net_Revenue", ascending=False, kind="stable").head(5)

    months = pd.period_range("2025-01", "2025-12", freq="M").astype(str)
    monthly = booking_performance(attended, "Appointment_Month", months)
    previous_revenue = monthly["Net_Revenue"].shift()
    monthly["MoM_Growth_Pct"] = percent(monthly["Net_Revenue"] - previous_revenue, previous_revenue)

    weekday = booking_performance(attended, "Appointment_DayOfWeek", WEEKDAYS)
    lead_time = booking_performance(attended, "Lead_Time_Bucket", LEAD_BUCKETS)

    memberships = booking_performance(attended, "Membership_Tier", MEMBERSHIP_TIERS)
    memberships = memberships.rename(columns={"Booking_Count": "Total_Attended_Bookings"})
    memberships["Total_Bookings"] = bookings["Membership_Tier"].value_counts().reindex(
        MEMBERSHIP_TIERS, fill_value=0
    )
    memberships["Attendance_Rate_Pct"] = percent(
        memberships["Total_Attended_Bookings"], memberships["Total_Bookings"]
    )

    status, status_by_service = status_breakdown(bookings)
    correlation = attended["Lead_Time_Days"].corr(attended["Experience_Rating"])
    correlation_report = pd.DataFrame([{
        "Pearson_Correlation": correlation,
        "Booking_Count": booking_count,
    }])
    rating = attended.groupby("Lead_Time_Bucket", observed=True).agg(
        Mean_Experience_Rating=("Experience_Rating", "mean"),
        Booking_Count=("Booking_ID", "size"),
    ).reindex(LEAD_BUCKETS)
    rating["Booking_Count"] = rating["Booking_Count"].fillna(0).astype(int)

    vouchers = attended.groupby("Voucher_Tier", observed=True).agg(
        Avg_Slots_Per_Booking=("Slots_Booked", "mean"),
        Avg_Net_Revenue_Per_Booking=("Net_Revenue", "mean"),
        Booking_Count=("Booking_ID", "size"),
    ).reindex(VOUCHER_TIERS)
    vouchers["Booking_Count"] = vouchers["Booking_Count"].fillna(0).astype(int)

    payment = booking_performance(attended, "Payment_Mode")
    payment = payment.sort_values("Booking_Count", ascending=False, kind="stable")
    payment["Revenue_Share_Pct"] = payment["Net_Revenue"].div(net_revenue or float("nan")).mul(100)
    payment_by_city = pd.crosstab(
        attended["Center_City"], attended["Payment_Mode"], normalize="index"
    ).mul(100)
    payment_by_city = payment_by_city.reindex(
        index=sorted(bookings["Center_City"].unique()),
        columns=sorted(bookings["Payment_Mode"].unique()),
        fill_value=0,
    ).rename_axis(index="Center_City", columns=None)

    return {
        "kpi_summary": kpis,
        "city_leaderboard": city.reset_index(),
        "service_performance": service.reset_index(),
        "top5_packages": packages.reset_index(),
        "monthly_trend": monthly.reset_index(),
        "weekday_performance": weekday.reset_index(),
        "lead_time_performance": lead_time.reset_index(),
        "membership_performance": memberships.reset_index(),
        "booking_status": status.reset_index(),
        "booking_status_by_service": status_by_service.reset_index(),
        "lead_time_rating_correlation": correlation_report,
        "lead_time_rating": rating.reset_index(),
        "voucher_tier_performance": vouchers.reset_index(),
        "payment_mode_performance": payment.reset_index(),
        "payment_by_city": payment_by_city.reset_index(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", default="ALL", type=str.title, choices=("All", *CITIES),
                        help="city to summarize (default: ALL)")
    args = parser.parse_args()
    if not SILVER_PATH.is_file():
        parser.exit(1, "Missing data/silver_data.csv. Run scripts/silver.py first.\n")

    bookings = pd.read_csv(SILVER_PATH).rename(columns={
        "Gross_Booking_Value": "Gross_Revenue",
        "Net_Booking_Value": "Net_Revenue",
        "Discount_Amount": "Voucher_Amount",
        "Booking_Month": "Appointment_Month",
        "Booking_DayOfWeek": "Appointment_DayOfWeek",
        "Discount_Tier": "Voucher_Tier",
    })
    # Silver has five lead-time windows. Gold groups all bookings beyond seven days.
    bookings["Lead_Time_Bucket"] = pd.cut(
        bookings["Lead_Time_Days"], [-1, 0, 3, 7, float("inf")], labels=LEAD_BUCKETS
    )
    bookings["Voucher_Tier"] = bookings["Voucher_Tier"].str.replace("-", "–", regex=False)
    bookings.loc[bookings["Is_Walk_In"], "Membership_Tier"] = "WALK-IN"
    chain_revenue = bookings.loc[bookings["Booking_Status"].eq("Attended"), "Net_Revenue"].sum()

    reports_dir = ROOT / "reports"
    if args.city != "All":
        bookings = bookings.loc[bookings["Center_City"].eq(args.city)]
        reports_dir /= args.city.lower()
    if bookings.empty:
        parser.exit(1, f"No Silver bookings for {args.city}.\n")

    reports = build_reports(bookings, chain_revenue)
    reports_dir.mkdir(parents=True, exist_ok=True)
    for name, report in reports.items():
        path = reports_dir / f"gold_{name}.csv"
        report.to_csv(path, index=False, float_format="%.6f")
        print(f"\n{name.replace('_', ' ').title()}\n")
        print(report.to_string(index=False, float_format=lambda value: f"{value:,.2f}", na_rep="—"))
    print(f"\nSaved {len(reports)} reports to {reports_dir.relative_to(ROOT)}.")


if __name__ == "__main__":
    main()
