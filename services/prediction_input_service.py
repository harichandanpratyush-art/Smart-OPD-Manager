
from database import get_connection
from services.queue_service import get_patients_ahead

# ============================================================
# 1. GET AVERAGE CONSULTATION TIME FOR A DOCTOR
# ============================================================

def get_average_consultation_time(doctor_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        query = """
            SELECT
                AVG(
                    TIMESTAMPDIFF(
                        MINUTE,
                        c.consultation_start,
                        c.consultation_end
                    )
                ) AS average_consultation_time

            FROM consultations c

            JOIN appointments a
                ON c.appointment_id = a.appointment_id

            WHERE a.doctor_id = %s

              AND c.consultation_status = 'COMPLETED'

              AND c.consultation_start IS NOT NULL

              AND c.consultation_end IS NOT NULL
        """

        cursor.execute(query, (doctor_id,))

        result = cursor.fetchone()

        if result is None or result[0] is None:
            return None

        return max(1, round(float(result[0]), 2))

    finally:

        cursor.close()
        conn.close()



# ============================================================
# 2. GET WALK-IN COUNT BEFORE SELECTED APPOINTMENT TIME
# ============================================================

def get_walkin_count(doctor_id, appointment_date, appointment_time):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        query = """
            SELECT COUNT(*)

            FROM appointments

            WHERE doctor_id = %s

              AND appointment_date = %s

              AND appointment_time <= %s

              AND appointment_type = 'WALKIN'

              AND appointment_status != 'CANCELLED'
        """

        cursor.execute(
            query,
            (doctor_id, appointment_date, appointment_time)
        )

        result = cursor.fetchone()

        return int(result[0]) if result else 0

    finally:

        cursor.close()
        conn.close()

# ============================================================
# 3. GET APPOINTMENT DETAILS FOR AI PREDICTION
# ============================================================

def get_appointment_prediction_details(appointment_id):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        query = """
            SELECT
                a.appointment_id,
                a.doctor_id,
                d.doctor_name,
                dep.department_name AS department,
                a.appointment_date,
                a.appointment_time,
                a.appointment_type

            FROM appointments a

            JOIN doctors d
                ON a.doctor_id = d.doctor_id

            JOIN departments dep
                ON d.department_id = dep.department_id

            WHERE a.appointment_id = %s
        """

        cursor.execute(query, (appointment_id,))

        result = cursor.fetchone()

        if result is None:
            raise ValueError("Appointment not found.")

        return result

    finally:

        cursor.close()
        conn.close()

# ============================================================
# 4. GET ALL INPUTS REQUIRED FOR AI WAITING TIME PREDICTION
# ============================================================

def get_prediction_inputs(appointment_id):

    # 1. Get appointment, doctor and department details
    appointment = get_appointment_prediction_details(appointment_id)

    doctor_id = appointment["doctor_id"]
    appointment_date = appointment["appointment_date"]
    appointment_time = appointment["appointment_time"]

    # 2. Get number of patients ahead in queue
    patients_ahead = get_patients_ahead(appointment_id)

    # 3. Get average consultation time
    avg_consultation_time = get_average_consultation_time(doctor_id)

    # 4. Use training dataset if no consultation history exists
    if avg_consultation_time is None:

        from services.prediction_service import load_data

        training_data = load_data()

        doctor_data = training_data[
            training_data["doctor_id"] == doctor_id
        ]

        if not doctor_data.empty:
            avg_consultation_time = float(
                doctor_data["avg_consultation_time"].mean()
            )
        else:
            avg_consultation_time = float(
                training_data["avg_consultation_time"].mean()
            )

    # 5. Get walk-in count
    walkin_patients = get_walkin_count(
        doctor_id,
        appointment_date,
        appointment_time
    )

    # 6. Extract hour
    hour = appointment_time.seconds // 3600

    # 7. Extract day of week
    day_of_week = appointment_date.strftime("%A")

    # 8. Prepare all model features
    prediction_inputs = {
        "patients_ahead": patients_ahead,
        "avg_consultation_time": avg_consultation_time,
        "walkin_patients": walkin_patients,
        "hour": hour,
        "doctor_id": doctor_id,
        "department": appointment["department"],
        "appointment_type": appointment["appointment_type"],
        "day_of_week": day_of_week
    }

    return prediction_inputs
