import pandas as pd

from database import get_connection




# ==================================================
# 1. OPD SUMMARY
# ==================================================

def get_opd_summary():

    conn = get_connection()

    query = """
        SELECT
            (SELECT COUNT(*) FROM patients)
                AS total_patients,

            (SELECT COUNT(*) FROM doctors)
                AS total_doctors,

            (SELECT COUNT(*) FROM departments)
                AS total_departments,

            (SELECT COUNT(*) FROM appointments
             WHERE appointment_date = CURDATE())
                AS today_appointments,

            (SELECT COUNT(*) FROM appointments
             WHERE appointment_status = 'BOOKED')
                AS booked_appointments,

            (SELECT COUNT(*) FROM consultations
             WHERE consultation_status = 'COMPLETED')
                AS completed_consultations,
            
            (SELECT COUNT(*) FROM opd_queue
             WHERE queue_status = 'WAITING')
                AS waiting_patients,

            (SELECT COUNT(*) FROM opd_queue
             WHERE queue_status = 'IN_PROGRESS')
                AS patients_in_consultation
    """

    try:

        df = pd.read_sql(query, conn)

        if not df.empty:
            return df.iloc[0].to_dict()

        return {}

    finally:
        conn.close()


# ==================================================
# 2. DEPARTMENT ANALYTICS
# ==================================================

def get_department_analytics():

    conn = get_connection()

    query = """
        SELECT
            d.department_name,
            COUNT(a.appointment_id) AS total_appointments
        FROM departments d
        LEFT JOIN doctors doc
            ON d.department_id = doc.department_id
        LEFT JOIN appointments a
            ON doc.doctor_id = a.doctor_id
        GROUP BY d.department_id, d.department_name
        ORDER BY total_appointments DESC
    """

    try:
        return pd.read_sql(query, conn)

    finally:
        conn.close()


# ==================================================
# 3. DOCTOR ANALYTICS
# ==================================================

def get_doctor_analytics():

    conn = get_connection()

    query = """
        SELECT
            d.doctor_name,
            COUNT(a.appointment_id) AS total_appointments
        FROM doctors d
        LEFT JOIN appointments a
            ON d.doctor_id = a.doctor_id
        GROUP BY d.doctor_id, d.doctor_name
        ORDER BY total_appointments DESC
    """

    try:
        return pd.read_sql(query, conn)

    finally:
        conn.close()



# ==================================================
# 4. WAITING TIME ANALYTICS
# ==================================================

def get_waiting_time_analytics():

    conn = get_connection()

    query = """
        SELECT
            d.doctor_name,

            COUNT(*) AS patients_with_waiting_time,

            AVG(TIMESTAMPDIFF(
                MINUTE,
                q.check_in_time,
                c.consultation_start
            )) AS average_waiting_time,

            MAX(TIMESTAMPDIFF(
                MINUTE,
                q.check_in_time,
                c.consultation_start
            )) AS maximum_waiting_time,

            MIN(TIMESTAMPDIFF(
                MINUTE,
                q.check_in_time,
                c.consultation_start
            )) AS minimum_waiting_time

        FROM opd_queue q

        JOIN consultations c
            ON q.appointment_id = c.appointment_id

        JOIN appointments a
            ON q.appointment_id = a.appointment_id

        JOIN doctors d
            ON a.doctor_id = d.doctor_id

        WHERE q.check_in_time IS NOT NULL
          AND c.consultation_start IS NOT NULL

        GROUP BY d.doctor_id, d.doctor_name

        ORDER BY average_waiting_time DESC
    """

    try:
        return pd.read_sql(query, conn)

    finally:
        conn.close()


# ==================================================
# 5. QUEUE ANALYTICS
# ==================================================

def get_queue_analytics():

    conn = get_connection()

    query = """
        SELECT
            queue_status,
            COUNT(*) AS total_patients
        FROM opd_queue
        GROUP BY queue_status
    """

    try:
        return pd.read_sql(query, conn)

    finally:
        conn.close()




# ==================================================
# 6. PATIENT ANALYTICS
# ==================================================

def get_patient_analytics():

    conn = get_connection()

    query = """
        SELECT
            gender,

            COUNT(*) AS total_patients,

            AVG(age) AS average_age,

            SUM(CASE
                WHEN age < 18
                THEN 1 ELSE 0
            END) AS below_18,

            SUM(CASE
                WHEN age BETWEEN 18 AND 35
                THEN 1 ELSE 0
            END) AS age_18_35,

            SUM(CASE
                WHEN age BETWEEN 36 AND 60
                THEN 1 ELSE 0
            END) AS age_36_60,

            SUM(CASE
                WHEN age > 60
                THEN 1 ELSE 0
            END) AS above_60

        FROM patients

        GROUP BY gender
    """

    try:

        return pd.read_sql(query, conn)

    finally:
        conn.close()
