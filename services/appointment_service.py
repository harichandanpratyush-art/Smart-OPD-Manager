
import pandas as pd
import streamlit as st

from database import get_connection


# ============================================================
# 1. GET APPOINTMENTS
# ============================================================

@st.cache_data(ttl=30)
def get_appointments(doctor_id=None):

    conn = get_connection()

    query = """
        SELECT
            a.appointment_id,
            p.patient_name,
            d.doctor_name,
            dep.department_name,
            a.appointment_date,
            a.appointment_time,
            a.appointment_status,
            q.token_number,
            q.queue_status
        FROM appointments a
        JOIN patients p
            ON a.patient_id = p.patient_id
        JOIN doctors d
            ON a.doctor_id = d.doctor_id
        JOIN departments dep
            ON d.department_id = dep.department_id
        LEFT JOIN opd_queue q
            ON a.appointment_id = q.appointment_id
    """

    params = None

    if doctor_id is not None:
        query += " WHERE a.doctor_id = %s"
        params = (doctor_id,)

    query += """
        ORDER BY a.appointment_date DESC,
                 a.appointment_time,
                 q.token_number
    """

    try:
        return pd.read_sql(
            query,
            conn,
            params=params
        )

    finally:
        conn.close()


# ============================================================
# 2. CLEAR APPOINTMENT CACHE
# ============================================================

def clear_appointment_cache():

    get_appointments.clear()


# ============================================================
# 3. GET APPOINTMENT REPORT
# ============================================================

def get_appointment_report(start_date, end_date):

    # Validate dates
    if start_date is None or end_date is None:
        raise ValueError("Both start date and end date are required.")

    start_date = pd.to_datetime(start_date).date()
    end_date = pd.to_datetime(end_date).date()

    if start_date > end_date:
        raise ValueError(
            "Start date cannot be later than end date."
        )

    conn = get_connection()

    query = """
        SELECT
            a.appointment_id,
            p.patient_name,
            d.doctor_name,
            dep.department_name,
            a.appointment_date,
            a.appointment_time,
            a.appointment_status
        FROM appointments a
        JOIN patients p
            ON a.patient_id = p.patient_id
        JOIN doctors d
            ON a.doctor_id = d.doctor_id
        JOIN departments dep
            ON d.department_id = dep.department_id
        WHERE a.appointment_date BETWEEN %s AND %s
        ORDER BY a.appointment_date, a.appointment_time
    """

    try:

        df = pd.read_sql(
            query,
            conn,
            params=(start_date, end_date)
        )

        return df

    finally:
        conn.close()
