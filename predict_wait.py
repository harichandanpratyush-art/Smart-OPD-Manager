
import joblib
import pandas as pd

# Load trained model
model = joblib.load("waiting_time_model.pkl")

# New patient information
new_patient = pd.DataFrame([{

    "patients_ahead": 5,

    "avg_consultation_time": 15,

    "walkin_patients": 2,

    "hour": 10,

    "doctor_id": 1,

    "department": "Cardiology",

    "appointment_type": "SCHEDULED",

    "day_of_week": "Thursday"

}])

# Predict waiting time
prediction = model.predict(new_patient)

waiting_time = max(0, round(prediction[0]))

print("--------------------------------")
print("SMART OPD WAITING TIME PREDICTION")
print("--------------------------------")

print("Doctor ID: 1")

print("Department: Cardiology")

print("Patients ahead: 5")

print("Predicted waiting time:", waiting_time, "minutes")

print("--------------------------------")
