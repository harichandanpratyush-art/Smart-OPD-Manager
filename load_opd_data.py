
import pandas as pd
from database import get_connection

# Read generated CSV
df = pd.read_csv("opd_data.csv")

# Convert date/time columns
date_columns = [
    "appointment_time",
    "arrival_time",
    "consultation_start",
    "consultation_end"
]

for column in date_columns:
    df[column] = pd.to_datetime(df[column])

df["appointment_date"] = pd.to_datetime(
    df["appointment_date"]
).dt.date

# Connect to MySQL
conn = get_connection()
cursor = conn.cursor()

query = """
INSERT INTO opd_training_data (
    patient_id,
    doctor_id,
    department,
    appointment_type,
    appointment_date,
    appointment_time,
    arrival_time,
    patients_ahead,
    avg_consultation_time,
    current_doctor_delay,
    walkin_patients,
    day_of_week,
    hour,
    consultation_start,
    consultation_end,
    actual_consultation_duration,
    waiting_time
)
VALUES (
    %s, %s, %s, %s, %s, %s, %s,
    %s, %s, %s, %s, %s, %s, %s,
    %s, %s, %s
)
"""

records = []

for row in df.itertuples(index=False):

    records.append((
        row.patient_id,
        int(row.doctor_id),
        row.department,
        row.appointment_type,
        row.appointment_date,
        row.appointment_time.to_pydatetime(),
        row.arrival_time.to_pydatetime(),
        int(row.patients_ahead),
        float(row.avg_consultation_time),
        int(row.current_doctor_delay),
        int(row.walkin_patients),
        row.day_of_week,
        int(row.hour),
        row.consultation_start.to_pydatetime(),
        row.consultation_end.to_pydatetime(),
        int(row.actual_consultation_duration),
        int(row.waiting_time)
    ))

cursor.executemany(query, records)

conn.commit()

print("Data successfully inserted into MySQL!")

print("Total inserted records:", cursor.rowcount)

cursor.close()
conn.close()
