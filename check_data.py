import pandas as pd

df = pd.read_csv("opd_data.csv")

print("Total records:", len(df))

print("\nMissing values:")
print(df.isnull().sum())

print("\nDoctor-wise patient count:")
print(df.groupby("doctor_id")["patient_id"].count())

print("\nDepartment-wise average waiting time:")
print(
    df.groupby("department")["waiting_time"]
    .mean()
)

print("\nAppointment type:")
print(df["appointment_type"].value_counts())