
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN_PATH = ROOT / "data" / "cleaned_booking_data.csv"
REPORT_PATH = ROOT / "data" / "booking_summary_report.csv"

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 50)
pd.set_option("display.float_format", lambda value: f"{value:,.2f}")

report_rows = []



def show(title, table):
    """Print one table, then copy each of its cells into the report."""
    print(f"\n--- {title} ---")
    print(table.to_string())

    for row_label, row in table.iterrows():
        # Some tables have one label per row (a city), others have two (zone + city).
        if isinstance(row_label, tuple):
            label = " | ".join(str(part) for part in row_label)
        else:
            label = str(row_label)

        for column_name, value in row.items():
            report_rows.append({
                "Section": title,
                "Metric": f"{label} :: {column_name}",
                "Value": value,
            })


def show_numbers(title, numbers):
    """Print a short list of headline numbers, then save them too."""
    print(f"\n--- {title} ---")
    for name, value in numbers.items():
        if isinstance(value, (int, float)):
            print(f"  {name:<34} {value:>16,.2f}")
        else:
            print(f"  {name:<34} {value}")
        report_rows.append({"Section": title, "Metric": name, "Value": value})


def revenue_ranking(booked, group_columns):
    """Total revenue per group, plus average booking value and revenue share."""
    table = booked.groupby(group_columns).agg(
        Booking_Count=("Booking_ID", "count"),
        Slots_Booked=("Slots_Booked", "sum"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
    )
    table["ABV"] = table["Net_Booking_Value"] / table["Booking_Count"]
    table["Revenue_Share_%"] = table["Net_Booking_Value"] / table["Net_Booking_Value"].sum() * 100
    return table.sort_values("Net_Booking_Value", ascending=False).round(2)



def topline_kpis(booked):
    """1. How much business did these bookings generate?"""
    discount_given = booked["Gross_Booking_Value"] * booked["Voucher_Discount"]
    return {
        "Total Bookings": len(booked),
        "Total Slots Booked": int(booked["Slots_Booked"].sum()),
        "Gross Booking Value": booked["Gross_Booking_Value"].sum(),
        "Total Voucher Discount": discount_given.sum(),
        "Net Booking Value": booked["Net_Booking_Value"].sum(),
        "Average Booking Value (ABV)": booked["Net_Booking_Value"].mean(),
    }


def revenue_leaders(booked):
    """2. Which zones and cities earn the most?"""
    by_zone = revenue_ranking(booked, ["Center_Zone"])
    by_city = revenue_ranking(booked, ["Center_Zone", "Center_City"])
    return by_zone, by_city


def services_and_packages(booked):
    """3. Which services and which 5 packages earn the most?"""
    by_service = booked.groupby("Service_Category").agg(
        Booking_Count=("Booking_ID", "count"),
        Slots_Booked=("Slots_Booked", "sum"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
        Avg_Voucher_Discount_pct=("Voucher_Discount", "mean"),
    )
    by_service["Avg_Voucher_Discount_pct"] = by_service["Avg_Voucher_Discount_pct"] * 100
    by_service = by_service.sort_values("Net_Booking_Value", ascending=False)

    top_packages = booked.groupby("Package_Code").agg(
        Booking_Count=("Booking_ID", "count"),
        Slots_Booked=("Slots_Booked", "sum"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
    )
    top_packages = top_packages.sort_values("Net_Booking_Value", ascending=False).head(5)
    return by_service.round(2), top_packages.round(2)


def monthly_trend(booked):
    """4. How does revenue change from month to month?"""
    months = [f"2025-{month:02d}" for month in range(1, 13)]

    # List all 12 months so months with no bookings still appear as zero.
    table = booked.groupby("Booking_Month").agg(
        Booking_Count=("Booking_ID", "count"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
    ).reindex(months, fill_value=0)

    growth = table["Net_Booking_Value"].pct_change() * 100
    table["MoM_Growth_%"] = growth.fillna(0)  # the first month has no previous month
    return table.round(2)


def weekday_demand(booked):
    """5. Which days are busiest, and how do weekends compare?"""
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    by_day = booked.groupby("Booking_DayOfWeek").agg(
        Booking_Count=("Booking_ID", "count"),
        Slots_Booked=("Slots_Booked", "sum"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
    ).reindex(days, fill_value=0)

    is_weekend = booked["Booking_DayOfWeek"].isin(["Saturday", "Sunday"])
    day_type = is_weekend.map({True: "Weekend", False: "Weekday"})
    by_type = booked.groupby(day_type.rename("Day_Type")).agg(
        Booking_Count=("Booking_ID", "count"),
        Slots_Booked=("Slots_Booked", "sum"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
    )
    by_type["Booking_Share_%"] = by_type["Booking_Count"] / by_type["Booking_Count"].sum() * 100
    return by_day.round(2), by_type.round(2)


def membership_value(booked):
    """6. Which loyalty tiers are valuable, and do members come back?"""
    tiers = booked.groupby("Membership_Tier").agg(
        Booking_Count=("Booking_ID", "count"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
        Avg_Voucher_Discount_pct=("Voucher_Discount", "mean"),
    )
    tiers["ABV"] = tiers["Net_Booking_Value"] / tiers["Booking_Count"]
    tiers["Avg_Voucher_Discount_pct"] = tiers["Avg_Voucher_Discount_pct"] * 100

    # Count bookings per member, ignoring walk-in guests with no member ID.
    members = booked.loc[booked["Member_ID"] != "WALK-IN", "Member_ID"].value_counts()
    repeat_members = int((members > 1).sum())
    repeat_rate = 0 if len(members) == 0 else repeat_members / len(members) * 100

    repeat_summary = pd.DataFrame(
        {"Value": [len(members), repeat_members, repeat_rate]},
        index=["Registered Members", "Repeat Members", "Repeat Member Rate_%"],
    )
    return tiers.sort_values("Net_Booking_Value", ascending=False).round(2), repeat_summary.round(2)


def status_audit(all_bookings):
    """7. Where do bookings get lost? (uses every status, not just the filter)"""
    share = all_bookings["Booking_Status"].value_counts(normalize=True) * 100
    status_share = share.round(2).to_frame("Share_%")

    status_by_service = pd.crosstab(
        all_bookings["Service_Category"], all_bookings["Booking_Status"], normalize="index"
    ) * 100

    lost = all_bookings[all_bookings["Booking_Status"].isin(["No-Show", "Cancelled"])]
    leakage = lost.groupby("Booking_Status").agg(
        Bookings=("Booking_ID", "count"),
        Gross_Value_Lost=("Gross_Booking_Value", "sum"),
    ).reindex(["No-Show", "Cancelled"], fill_value=0)

    return status_share, status_by_service.round(2), leakage.round(2)


def lead_time_effect(all_bookings):
    """8. Do people who book earlier rate higher and show up more often?"""
    correlation = all_bookings["Lead_Time_Days"].corr(all_bookings["Experience_Rating"])
    summary = {
        "Pearson Correlation (Lead_Time_Days, Experience_Rating)": round(correlation, 4)
    }

    windows = ["Same-Day (0d)", "1-3 Days", "4-7 Days", "8-14 Days", "15+ Days"]
    window = pd.cut(
        all_bookings["Lead_Time_Days"],
        bins=[-1, 0, 3, 7, 14, float("inf")],
        labels=windows,
    )

    table = all_bookings.groupby(window, observed=True).agg(
        Bookings=("Booking_ID", "count"),
        Mean_Experience_Rating=("Experience_Rating", "mean"),
    )
    no_show = all_bookings["Booking_Status"] == "No-Show"
    table["No_Show_Rate_pct"] = no_show.groupby(window, observed=True).mean() * 100

    table = table.reindex(windows, fill_value=0)
    table = table[table["Bookings"] > 0]  # hide empty windows
    return summary, table.round(2)


def discount_group(discount):
    """Put one discount value into one of the four voucher buckets."""
    if discount == 0:
        return "0% (Full Price)"
    if discount <= 0.10:
        return "1%-10% (Low)"
    if discount <= 0.20:
        return "11%-20% (Medium)"
    return ">20% (Deep)"


def voucher_elasticity(booked):
    """9. Do bigger discounts bring more slots or more spending?"""
    buckets = ["0% (Full Price)", "1%-10% (Low)", "11%-20% (Medium)", ">20% (Deep)"]
    groups = booked["Voucher_Discount"].map(discount_group)

    table = booked.groupby(groups).agg(
        Bookings=("Booking_ID", "count"),
        Avg_Slots_Booked=("Slots_Booked", "mean"),
        Avg_Net_Booking_Value=("Net_Booking_Value", "mean"),
    )
    return table.reindex(buckets, fill_value=0).round(2)


def payment_mix(booked):
    """10. How do customers pay, and does that vary by city?"""
    payments = booked.groupby("Payment_Mode").agg(
        Booking_Count=("Booking_ID", "count"),
        Net_Booking_Value=("Net_Booking_Value", "sum"),
    )
    payments["Revenue_Share_%"] = payments["Net_Booking_Value"] / payments["Net_Booking_Value"].sum() * 100
    payments["ABV"] = payments["Net_Booking_Value"] / payments["Booking_Count"]

    by_city = pd.crosstab(
        booked["Center_City"], booked["Payment_Mode"], normalize="index"
    ) * 100
    return payments.sort_values("Booking_Count", ascending=False).round(2), by_city.round(2)


# ---------- Run the analyses in order ----------

def main():
    parser = argparse.ArgumentParser(description="City Pulse Booking analytics")
    parser.add_argument("--status", default="Attended", help="Booking status to analyse (default: Attended)")
    args = parser.parse_args()

    if not CLEAN_PATH.exists():
        raise SystemExit(f"Missing {CLEAN_PATH.relative_to(ROOT)} - run scripts/clean.py first.")

    all_bookings = pd.read_csv(CLEAN_PATH, parse_dates=["Appointment_Date"])
    booked = all_bookings[all_bookings["Booking_Status"] == args.status].copy()
    print(f"Analysing {len(booked):,} '{args.status}' bookings out of {len(all_bookings):,} total records.")

    show_numbers("1. Executive Booking Topline KPIs", topline_kpis(booked))

    zone_leaders, city_leaders = revenue_leaders(booked)
    show("2a. Zone Revenue Leaderboard", zone_leaders)
    show("2b. City Revenue Leaderboard", city_leaders)

    services, top_packages = services_and_packages(booked)
    show("3a. Service Category Performance", services)
    show("3b. Top 5 Packages by Net Booking Value", top_packages)

    show("4. Monthly Revenue and MoM Growth", monthly_trend(booked))

    by_day, by_type = weekday_demand(booked)
    show("5a. Day-of-Week Demand", by_day)
    show("5b. Weekend vs Weekday Utilization", by_type)

    tiers, repeat_summary = membership_value(booked)
    show("6a. Membership Tier Value", tiers)
    show("6b. Repeat Booking Rate", repeat_summary)

    status_share, status_by_service, leakage = status_audit(all_bookings)
    show("7a. Booking Status Distribution", status_share)
    show("7b. Status Distribution by Service Category", status_by_service)
    show("7c. No-Show / Cancellation Leakage", leakage)

    lead_summary, lead_table = lead_time_effect(all_bookings)
    show_numbers("8a. Lead Time vs Rating Correlation", lead_summary)
    show("8b. Lead-Time Windows", lead_table)

    show("9. Voucher Discount Tier Elasticity", voucher_elasticity(booked))

    payments, by_city = payment_mix(booked)
    show("10a. Payment Mode Adoption", payments)
    show("10b. Payment Mode Share by City (%)", by_city)

    report = pd.DataFrame(report_rows, columns=["Section", "Metric", "Value"])
    report.to_csv(REPORT_PATH, index=False)
    print(f"\nFull report exported to {REPORT_PATH.relative_to(ROOT)} ({len(report):,} metrics).")


if __name__ == "__main__":
    main()