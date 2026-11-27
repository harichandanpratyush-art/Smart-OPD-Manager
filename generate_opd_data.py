
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, date, time

# --------------------------------
# 1. INITIAL SETTINGS
# --------------------------------

np.random.seed(42)

TOTAL_DOCTORS = 10
TOTAL_DAYS = 50
SCHEDULED_PER_DAY = 10
WALKINS_PER_DAY = 2

START_DATE = date(2026, 9, 1)

# Department mapping
departments = {
    1: "Cardiology",
    2: "Cardiology",
    3: "Orthopaedics",
    4: "Orthopaedics",
    5: "Neurology",
    6: "Neurology",
    7: "General Medicine",
    8: "General Medicine",
    9: "Dermatology",
    10: "Dermatology"
}

# Average consultation duration per doctor
doctor_average = {
    doctor_id: np.random.randint(10, 21)
    for doctor_id in range(1, TOTAL_DOCTORS + 1)
}

all_records = []

patient_counter = 1

# --------------------------------
# 2. GENERATE DAILY OPD RECORDS
# --------------------------------

for day_number in range(TOTAL_DAYS):

    opd_date = START_DATE + timedelta(days=day_number)

    for doctor_id in range(1, TOTAL_DOCTORS + 1):

        daily_patients = []

        # Generate scheduled patients
        for i in range(SCHEDULED_PER_DAY):

            appointment_time = datetime.combine(
                opd_date,
                time(9, 0)
            ) + timedelta(minutes=i * 20)

            arrival_time = appointment_time + timedelta(
                minutes=int(np.random.randint(-10, 11))
            )

            daily_patients.append({
                "patient_id": f"P{patient_counter:05d}",
                "doctor_id": doctor_id,
                "department": departments[doctor_id],
                "appointment_type": "SCHEDULED",
                "appointment_time": appointment_time,
                "arrival_time": arrival_time
            })

            patient_counter += 1

        # Generate walk-in patients
        for i in range(WALKINS_PER_DAY):

            arrival_time = datetime.combine(
                opd_date,
                time(9, 0)
            ) + timedelta(
                minutes=int(np.random.randint(0, 180))
            )

            daily_patients.append({
                "patient_id": f"P{patient_counter:05d}",
                "doctor_id": doctor_id,
                "department": departments[doctor_id],
                "appointment_type": "WALKIN",
                "appointment_time": arrival_time,
                "arrival_time": arrival_time
            })

            patient_counter += 1

        # --------------------------------
        # 3. SIMULATE PATIENT QUEUE
        # --------------------------------

        daily_patients.sort(
            key=lambda x: x["arrival_time"]
        )

        doctor_available_time = datetime.combine(
            opd_date,
            time(9, 0)
        )

        completed_patients = []

        daily_walkins = 0

        avg_consultation = doctor_average[doctor_id]

        for patient in daily_patients:

            arrival = patient["arrival_time"]
            appointment = patient["appointment_time"]

            if patient["appointment_type"] == "WALKIN":
                daily_walkins += 1

            # Count patients still waiting or being consulted
            patients_ahead = sum(
                1 for p in completed_patients
                if p["consultation_end"] > arrival
            )

            # Delay known when patient arrives
            current_delay = max(
                0,
                int(
                    (doctor_available_time - arrival).total_seconds()
                    / 60
                )
            )

            # Determine actual consultation start
            consultation_start = max(
                arrival,
                doctor_available_time
            )

            waiting_time = int(
                (consultation_start - arrival).total_seconds() / 60
            )

            # Generate consultation duration
            duration = max(
                5,
                int(np.random.normal(avg_consultation, 4))
            )

            consultation_end = consultation_start + timedelta(
                minutes=duration
            )

            # Store patient record
            record = {
                "patient_id": patient["patient_id"],
                "doctor_id": doctor_id,
                "department": patient["department"],
                "appointment_type": patient["appointment_type"],
                "appointment_date": opd_date,
                "appointment_time": appointment,
                "arrival_time": arrival,
                "patients_ahead": patients_ahead,
                "avg_consultation_time": avg_consultation,
                "current_doctor_delay": current_delay,
                "walkin_patients": daily_walkins,
                "day_of_week": opd_date.strftime("%A"),
                "hour": arrival.hour,
                "consultation_start": consultation_start,
                "consultation_end": consultation_end,
                "actual_consultation_duration": duration,
                "waiting_time": waiting_time
            }

            all_records.append(record)

            completed_patients.append(record)

            doctor_available_time = consultation_end


# --------------------------------
# 4. CREATE DATAFRAME
# --------------------------------

df = pd.DataFrame(all_records)

# --------------------------------
# 5. SAVE DATASET
# --------------------------------

df.to_csv(
    "opd_data.csv",
    index=False
)

print("OPD DATASET GENERATED SUCCESSFULLY")

print("Total patient records:", len(df))

print("\nFirst 10 records:")
print(df.head(10))

print("\nDataset information:")
print(df.info())

print("\nAverage waiting time:")
print(df["waiting_time"].mean())

print("\nMaximum waiting time:")
print(df["waiting_time"].max())

print("\nDepartment-wise patients:")
print(df["department"].value_counts())

print("\nDataset saved as opd_data.csv")
