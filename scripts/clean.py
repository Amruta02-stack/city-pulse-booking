import pandas as pd

# load dataset
data = pd.read_csv('data/raw_data.csv')
original_rows = len(data)


# ---------- 1. Remove duplicates ----------
data = data.drop_duplicates()


# ---------- 2. Clean text columns ----------
# remove extra spaces and turn empty text into missing values
for col in data.columns:
    if data[col].dtype == 'str':
        data[col] = data[col].str.strip()
        data[col] = data[col].replace('', pd.NA)

# make capitalization the same (gold -> Gold)
data['Membership_Tier'] = data['Membership_Tier'].str.title()
data['Service_Category'] = data['Service_Category'].str.title()
data['Booking_Status'] = data['Booking_Status'].str.title()

# payment mode: different spellings -> one standard name
data['Payment_Mode'] = data['Payment_Mode'].str.lower()
data['Payment_Mode'] = data['Payment_Mode'].map({
    'cc': 'Credit Card',
    'credit card': 'Credit Card',
    'dc': 'Debit Card',
    'debit card': 'Debit Card',
    'wallet': 'Digital Wallet',
    'digital wallet': 'Digital Wallet',
    'venue': 'Pay at Venue',
    'pay at venue': 'Pay at Venue',
    'upi': 'UPI'
})
data['Payment_Mode'] = data['Payment_Mode'].fillna('Unknown')


# ---------- 3. Fix city names ----------
data['Center_City'] = data['Center_City'].str.title()
data['Center_City'] = data['Center_City'].replace({
    'Mumabi': 'Mumbai',
    'Bangalore': 'Bengaluru',
    'New Delhi': 'Delhi',
    'Hyd': 'Hyderabad'
})


# ---------- 4. Convert dates ----------
data['Appointment_Date'] = pd.to_datetime(data['Appointment_Date'],
                                          format='mixed',
                                          dayfirst=True,
                                          errors='coerce')

# remove rows where the date could not be read
data = data.dropna(subset=['Appointment_Date'])


# ---------- 5. Clean number columns ----------
# words to numbers
data['Slots_Booked'] = data['Slots_Booked'].replace({'two': 2, 'three': 3})

# remove $ and , from the fee
data['Slot_Fee'] = data['Slot_Fee'].astype(str).str.replace(r'[$,]', '', regex=True)

# remove the word "days"
data['Lead_Time_Days'] = data['Lead_Time_Days'].astype(str).str.replace(' days', '')

data['Slots_Booked'] = pd.to_numeric(data['Slots_Booked'], errors='coerce')
data['Slot_Fee'] = pd.to_numeric(data['Slot_Fee'], errors='coerce')
data['Lead_Time_Days'] = pd.to_numeric(data['Lead_Time_Days'], errors='coerce')


# ---------- 6. Clean voucher discounts ----------
# turns '15%', 0.15 or 15 into 0.15. Invalid values become 0
def fix_discount(value):
    if pd.isna(value):
        return 0.0

    value = str(value)

    if '%' in value:
        value = float(value.replace('%', '')) / 100
    else:
        value = float(value)
        if value > 1:
            value = value / 100

    if value < 0 or value > 0.80:
        return 0.0

    return value


data['Voucher_Discount'] = data['Voucher_Discount'].apply(fix_discount)


# ---------- 7. Fill missing values ----------
# zone comes from the city
data['Center_Zone'] = data['Center_Zone'].fillna(data['Center_City'].map({
    'Mumbai': 'West',
    'Pune': 'West',
    'Bengaluru': 'South',
    'Hyderabad': 'South',
    'Delhi': 'North'
}))

data['Member_ID'] = data['Member_ID'].fillna('WALK-IN')
data['Membership_Tier'] = data['Membership_Tier'].fillna('Standard')

# a fee of 0 or less is wrong -> make it missing,
# then fill with the median fee of the same package
data.loc[data['Slot_Fee'] <= 0, 'Slot_Fee'] = None
median_fee = data.groupby('Package_Code')['Slot_Fee'].transform('median')
data['Slot_Fee'] = data['Slot_Fee'].fillna(median_fee)


# ---------- 8. Fix slots and lead time ----------
# keep only rows with 1 to 100 slots
data = data[data['Slots_Booked'].between(1, 100)].copy()
data['Slots_Booked'] = data['Slots_Booked'].astype(int)

# negative lead time is wrong -> replace with the median
data.loc[data['Lead_Time_Days'] < 0, 'Lead_Time_Days'] = None
data['Lead_Time_Days'] = data['Lead_Time_Days'].fillna(data['Lead_Time_Days'].median())
data['Lead_Time_Days'] = data['Lead_Time_Days'].astype(int)

# if a Booking_ID is repeated, keep the first one
data = data.drop_duplicates(subset='Booking_ID', keep='first')


# ---------- 9. Clean ratings ----------
data['Experience_Rating'] = pd.to_numeric(data['Experience_Rating'], errors='coerce')

# rating must be 1 to 5, otherwise make it missing
data.loc[~data['Experience_Rating'].between(1, 5), 'Experience_Rating'] = None

# fill with the median rating of the same service category
median_rating = data.groupby('Service_Category')['Experience_Rating'].transform('median')
data['Experience_Rating'] = data['Experience_Rating'].fillna(median_rating)
data['Experience_Rating'] = data['Experience_Rating'].round(1)


# ---------- 10. Create new columns ----------
data['Gross_Booking_Value'] = (data['Slots_Booked'] * data['Slot_Fee']).round(2)
data['Net_Booking_Value'] = (data['Gross_Booking_Value'] * (1 - data['Voucher_Discount'])).round(2)
data['Booking_Month'] = data['Appointment_Date'].dt.strftime('%Y-%m')
data['Booking_DayOfWeek'] = data['Appointment_Date'].dt.day_name()


# ---------- Check and summary ----------
remaining_nulls = data.isna().sum().sum()

# print(data.head(20))
# print(data.info())

# print('Cleaning Summary')
# print('Original records:', original_rows)
# print('Cleaned records:', len(data))
# print('Removed records:', original_rows - len(data))
print('Remaining null values:', remaining_nulls)

# print("\nMissing values in each column:")
# print(data.isna().sum())

print(data.loc[data['Center_Zone'].isna(),
               ['Center_City', 'Center_Zone']])

# save only if no missing values are left
if remaining_nulls == 0:
    data.to_csv("data/cleaned_booking_data.csv", index=False)
    print('Cleaned data saved successfully.')
else:
    print('Cleaning incomplete. Missing values remain.')