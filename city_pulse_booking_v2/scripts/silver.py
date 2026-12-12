from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
BRONZE_PATH = ROOT / "data" / "bronze_data.csv"
SILVER_PATH = ROOT / "data" / "silver_data.csv"

MEMBERSHIP_TIER_RANK = {
    "Standard": 1,
    "Silver": 2,
    "Gold": 3,
    "Platinum": 4,
}

PAYMENT_CHANNEL_MAP = {
    "UPI": "Digital",
    "Credit Card": "Digital",
    "Debit Card": "Digital",
    "Digital Wallet": "Digital",
    "Pay at Venue": "Offline",
    "Unknown": "Unknown",
}


def classify_discount(discount: float) -> str:
    """Map numeric voucher discount into business discount tiers."""
    if discount == 0:
        return "0% (Full Price)"
    if discount <= 0.10:
        return "1%-10% (Low)"
    if discount <= 0.20:
        return "11%-20% (Medium)"
    return ">20% (Deep)"


def enrich_financials(df: pd.DataFrame) -> pd.DataFrame:
    """Add pricing, discount, value tier, and realized/lost revenue columns."""
    df["Discount_Amount"] = (df["Gross_Booking_Value"] - df["Net_Booking_Value"]).round(2)
    df["Net_Slot_Fee"] = (df["Net_Booking_Value"] / df["Slots_Booked"]).round(2)
    df["Is_Discounted"] = df["Voucher_Discount"] > 0
    df["Discount_Tier"] = df["Voucher_Discount"].map(classify_discount)

    df["Booking_Value_Tier"] = pd.cut(
        df["Net_Booking_Value"],
        bins=[-float("inf"), 150, 300, 600, float("inf")],
        labels=["Low (<150)", "Medium (150-300)", "High (300-600)", "Premium (>600)"],
    ).astype(str)

    df["Is_Attended"] = df["Booking_Status"] == "Attended"
    df["Is_Lost_Booking"] = df["Booking_Status"].isin(["No-Show", "Cancelled"])

    df["Realized_Revenue"] = np.where(df["Is_Attended"], df["Net_Booking_Value"], 0.0).round(2)
    df["Revenue_Lost"] = np.where(df["Is_Lost_Booking"], df["Gross_Booking_Value"], 0.0).round(2)
    return df


def enrich_calendar(df: pd.DataFrame) -> pd.DataFrame:
    """Add calendar and weekend/weekday attributes from Appointment_Date."""
    dt = df["Appointment_Date"].dt
    df["Booking_Year"] = dt.year.astype(int)
    df["Booking_Quarter"] = dt.to_period("Q").astype(str)
    df["Booking_Month_Num"] = dt.month.astype(int)
    df["Booking_Month_Name"] = dt.strftime("%b")
    df["Booking_Week"] = dt.isocalendar().week.astype(int)
    df["Is_Weekend"] = df["Booking_DayOfWeek"].isin(["Saturday", "Sunday"])
    df["Day_Type"] = np.where(df["Is_Weekend"], "Weekend", "Weekday")
    return df


def enrich_booking_behavior(df: pd.DataFrame) -> pd.DataFrame:
    """Add lead-time windows, group size buckets, and experience rating bands."""
    df["Lead_Time_Window"] = pd.cut(
        df["Lead_Time_Days"],
        bins=[-1, 0, 3, 7, 14, float("inf")],
        labels=["Same-Day (0d)", "1-3 Days", "4-7 Days", "8-14 Days", "15+ Days"],
    ).astype(str)

    df["Booking_Group_Size"] = pd.cut(
        df["Slots_Booked"],
        bins=[0, 1, 3, float("inf")],
        labels=["Single (1)", "Small Group (2-3)", "Large Group (4+)"],
    ).astype(str)

    df["Rating_Band"] = pd.cut(
        df["Experience_Rating"],
        bins=[0, 3.49, 4.49, 5.0],
        labels=["Low (<3.5)", "Good (3.5-4.4)", "Excellent (4.5-5.0)"],
    ).astype(str)
    return df


def enrich_members(df: pd.DataFrame) -> pd.DataFrame:
    """Add walk-in flags, membership rank, and registered member history metrics."""
    df["Is_Walk_In"] = df["Member_ID"] == "WALK-IN"
    df["Customer_Type"] = np.where(df["Is_Walk_In"], "Walk-In", "Registered Member")
    df["Membership_Tier_Rank"] = df["Membership_Tier"].map(MEMBERSHIP_TIER_RANK).fillna(1).astype(int)

    registered = df.loc[~df["Is_Walk_In"]]
    member_counts = registered.groupby("Member_ID")["Booking_ID"].count()
    member_spend = registered.groupby("Member_ID")["Net_Booking_Value"].sum().round(2)

    df["Member_Booking_Count"] = np.where(
        df["Is_Walk_In"],
        1,
        df["Member_ID"].map(member_counts).fillna(1),
    ).astype(int)

    df["Is_Repeat_Member"] = (~df["Is_Walk_In"]) & (df["Member_Booking_Count"] > 1)

    df["Member_Total_Spend"] = np.where(
        df["Is_Walk_In"],
        df["Net_Booking_Value"],
        df["Member_ID"].map(member_spend).fillna(df["Net_Booking_Value"]),
    ).round(2)
    return df


def enrich_packages_and_payments(df: pd.DataFrame) -> pd.DataFrame:
    """Add package price benchmarks/tiers and payment channel groupings."""
    package_medians = df.groupby("Package_Code")["Slot_Fee"].transform("median").round(2)
    df["Package_Median_Fee"] = package_medians

    pkg_summary = (
        df.groupby(["Service_Category", "Package_Code"])["Slot_Fee"]
        .median()
        .reset_index()
    )
    pkg_summary["Rank_In_Category"] = (
        pkg_summary.groupby("Service_Category")["Slot_Fee"]
        .rank(method="dense", ascending=True)
        .astype(int)
    )
    pkg_summary["Package_Price_Tier"] = (
        pkg_summary["Rank_In_Category"]
        .map({1: "Economy", 2: "Standard", 3: "Premium"})
        .fillna("Standard")
    )
    tier_map = pkg_summary.set_index("Package_Code")["Package_Price_Tier"]
    df["Package_Price_Tier"] = df["Package_Code"].map(tier_map).fillna("Standard")

    df["Payment_Channel"] = df["Payment_Mode"].map(PAYMENT_CHANNEL_MAP).fillna("Unknown")
    return df


def run_silver_pipeline() -> None:
    """Read Bronze dataset, apply Silver enrichments, validate, and export CSV."""
    if not BRONZE_PATH.exists():
        raise SystemExit(f"Missing {BRONZE_PATH.relative_to(ROOT)} - run scripts/bronze.py first.")

    df = pd.read_csv(BRONZE_PATH, parse_dates=["Appointment_Date"])
    bronze_cols = df.shape[1]

    df = enrich_financials(df)
    df = enrich_calendar(df)
    df = enrich_booking_behavior(df)
    df = enrich_members(df)
    df = enrich_packages_and_payments(df)

    remaining_nulls = int(df.isna().sum().sum())

    print("Silver Enrichment Summary")
    print(f"Input records       : {len(df):,}")
    print(f"Bronze columns      : {bronze_cols}")
    print(f"Silver columns      : {df.shape[1]} (+{df.shape[1] - bronze_cols} enriched)")
    print(f"Remaining nulls     : {remaining_nulls}")
    print(f"Realized revenue    : {df['Realized_Revenue'].sum():,.2f}")
    print(f"Lost revenue        : {df['Revenue_Lost'].sum():,.2f}")
    print(f"Repeat member rows  : {int(df['Is_Repeat_Member'].sum()):,}")
    print("\nSample enriched columns:")
    preview_cols = [
        "Booking_ID",
        "Center_City",
        "Booking_Quarter",
        "Day_Type",
        "Discount_Tier",
        "Booking_Value_Tier",
        "Lead_Time_Window",
        "Package_Price_Tier",
        "Customer_Type",
        "Member_Booking_Count",
        "Payment_Channel",
        "Realized_Revenue",
        "Revenue_Lost",
    ]
    print(df[preview_cols].head(10).to_string(index=False))

    if remaining_nulls == 0:
        df.to_csv(SILVER_PATH, index=False)
        print(f"\nSilver data saved successfully to {SILVER_PATH.relative_to(ROOT)}.")
    else:
        raise SystemExit("Silver enrichment incomplete. Missing values remain.")


if __name__ == "__main__":
    run_silver_pipeline()
