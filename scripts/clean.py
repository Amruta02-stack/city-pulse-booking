from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"

def clean():
    df = pd.read_csv(DATA / "raw_data.csv")
    original = len(df)

    # 1. Remove exact duplicates
    df = df.drop_duplicates()

    # 2. Standardize text
    for col in df.select_dtypes(include="object"):
        df[col] = df[col].str.strip().replace("", pd.NA)

    df["Membership_Tier"] = df["Membership_Tier"].str.title()
    df["Service_Category"] = df["Service_Category"].str.title()
    df["Booking_Status"] = df["Booking_Status"].str.title()

    payment = {
        "cc": "Credit Card",
        "credit card": "Credit Card",
        "dc": "Debit Card",
        "debit card": "Debit Card",
        "wallet": "Digital Wallet",
        "digital wallet": "Digital Wallet",
        "venue": "Pay at Venue",
        "pay at venue": "Pay at Venue",
        "upi": "UPI"
    }

    df["Payment_Mode"] = df["Payment_Mode"].str.lower().map(payment)
    df["Payment_Mode"] = df["Payment_Mode"].fillna("Unknown")

    # 3. Correct city names
    cities = {
        "Mumabi": "Mumbai",
        "Bangalore": "Bengaluru",
        "New Delhi": "Delhi",
        "Hyd": "Hyderabad"
    }

    df["Center_City"] = df["Center_City"].str.title().replace(cities)

    # 4. Convert dates
    df["Appointment_Date"] = pd.to_datetime(
        df["Appointment_Date"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    df = df.dropna(subset=["Appointment_Date"])

    # 5. Clean numeric columns
    df["Slots_Booked"] = df["Slots_Booked"].replace({
        "two": 2,
        "three": 3
    })

    df["Slot_Fee"] = df["Slot_Fee"].str.replace(
        r"[$,]", "", regex=True
    )

    df["Lead_Time_Days"] = df["Lead_Time_Days"].str.replace(
        " days", ""
    )

    for col in ["Slots_Booked", "Slot_Fee", "Lead_Time_Days"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 6. Clean voucher discounts
    def fix_discount(value):
        if pd.isna(value):
            return 0.0

        value = str(value)

        if "%" in value:
            value = float(value.replace("%", "")) / 100
        else:
            value = float(value)

            if value > 1:
                value = value / 100

        if value < 0 or value > 0.80:
            return 0.0

        return value

    df["Voucher_Discount"] = df["Voucher_Discount"].apply(fix_discount)

    # 7. Fill missing values
    zones = {
        "Mumbai": "West",
        "Pune": "West",
        "Bengaluru": "South",
        "Hyderabad": "South",
        "Delhi": "North"
    }

    df["Center_Zone"] = df["Center_Zone"].fillna(
        df["Center_City"].map(zones)
    )

    df["Member_ID"] = df["Member_ID"].fillna("WALK-IN")
    df["Membership_Tier"] = df["Membership_Tier"].fillna("Standard")

    df.loc[df["Slot_Fee"] <= 0, "Slot_Fee"] = None

    median_fee = df.groupby("Package_Code")["Slot_Fee"].transform("median")

    df["Slot_Fee"] = df["Slot_Fee"].fillna(median_fee)

    # 8. Handle invalid slots and lead time
    df = df[df["Slots_Booked"].between(1, 100)].copy()

    df["Slots_Booked"] = df["Slots_Booked"].astype(int)

    df.loc[df["Lead_Time_Days"] < 0, "Lead_Time_Days"] = None

    median_lead = df["Lead_Time_Days"].median()

    df["Lead_Time_Days"] = df["Lead_Time_Days"].fillna(median_lead)
    df["Lead_Time_Days"] = df["Lead_Time_Days"].astype(int)

    # Keep the first valid booking
    df = df.drop_duplicates(subset="Booking_ID", keep="first")

    # 9. Clean experience ratings
    df["Experience_Rating"] = pd.to_numeric(
        df["Experience_Rating"], errors="coerce"
    )

    df.loc[~df["Experience_Rating"].between(1, 5),
           "Experience_Rating"] = None

    median_rating = df.groupby("Service_Category")[
        "Experience_Rating"
    ].transform("median")

    df["Experience_Rating"] = df["Experience_Rating"].fillna(median_rating)
    df["Experience_Rating"] = df["Experience_Rating"].round(1)

    # 10. Create new columns
    df["Gross_Booking_Value"] = df["Slots_Booked"] * df["Slot_Fee"]

    df["Net_Booking_Value"] = (
        df["Gross_Booking_Value"] * (1 - df["Voucher_Discount"])
    )

    df["Booking_Month"] = df["Appointment_Date"].dt.strftime("%Y-%m")
    df["Booking_DayOfWeek"] = df["Appointment_Date"].dt.day_name()

    # Verify missing values
    nulls = df.isna().sum().sum()

    # Cleaning summary
    print("Cleaning Summary")
    print("Original records:", original)
    print("Cleaned records:", len(df))
    print("Removed records:", original - len(df))
    print("Remaining null values:", nulls)

    # Export cleaned data
    if nulls == 0:
        df.to_csv(DATA / "cleaned_booking_data.csv", index=False)
        print("Cleaned data saved successfully.")
        return df
    else:
        print("Cleaning incomplete. Missing values remain.")
       

if __name__ == "__main__":
    print(clean())