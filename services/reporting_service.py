
import pandas as pd

from database import get_connection


# ============================================================
# 1. DATE VALIDATION
# ============================================================

def validate_date_range(start_date, end_date):

    if start_date is None or end_date is None:
        raise ValueError(
            "Both start date and end date are required."
        )

    try:
        start_date = pd.to_datetime(start_date).date()
        end_date = pd.to_datetime(end_date).date()

    except (ValueError, TypeError):
        raise ValueError("Please provide valid dates.")

    if start_date > end_date:
        raise ValueError(
            "Start date cannot be later than end date."
        )

    return start_date, end_date


def validate_report_date(report_date):

    if report_date is None:
        raise ValueError("Report date is required.")

    try:
        return pd.to_datetime(report_date).date()

    except (ValueError, TypeError):
        raise ValueError("Please provide a valid report date.")


# ============================================================
# 2. PATIENT WAITING TIME REPORT
# ============================================================

def get_waiting_time_report(start_date, end_date):

    start_date, end_date = validate_date_range(
        start_date, end_date
    )

    conn = get_connection()

    query = """
        SELECT
            a.appointment_id,
            p.patient_name,
            d.doctor_name,
            a.appointment_date,
            a.appointment_time,
            q.token_number,
            q.check_in_time,
            c.consultation_start,
            c.consultation_end,

            CASE
                WHEN q.check_in_time IS NOT NULL
                     AND c.consultation_start IS NOT NULL
                THEN TIMESTAMPDIFF(
                    MINUTE,
                    q.check_in_time,
                    c.consultation_start
                )
                ELSE NULL
            END AS waiting_time_minutes

        FROM appointments a

        JOIN patients p
            ON a.patient_id = p.patient_id

        JOIN doctors d
            ON a.doctor_id = d.doctor_id

        LEFT JOIN opd_queue q
            ON a.appointment_id = q.appointment_id

        LEFT JOIN consultations c
            ON a.appointment_id = c.appointment_id

        WHERE a.appointment_date BETWEEN %s AND %s

        ORDER BY a.appointment_date, a.appointment_time
    """

    try:
        return pd.read_sql(
            query,
            conn,
            params=(start_date, end_date)
        )

    finally:
        conn.close()


# ============================================================
# 3. DOCTOR PERFORMANCE REPORT
# ============================================================

def get_doctor_performance_report(start_date, end_date):

    start_date, end_date = validate_date_range(
        start_date, end_date
    )

    conn = get_connection()

    query = """
        SELECT
            d.doctor_name,

            COUNT(DISTINCT a.appointment_id)
                AS total_appointments,

            COUNT(DISTINCT
                CASE
                    WHEN c.consultation_status = 'COMPLETED'
                    THEN c.appointment_id
                END
            ) AS completed_consultations,

            ROUND(
                AVG(
                    CASE
                        WHEN q.check_in_time IS NOT NULL
                             AND c.consultation_start IS NOT NULL
                        THEN TIMESTAMPDIFF(
                            MINUTE,
                            q.check_in_time,
                            c.consultation_start
                        )
                    END
                ), 2
            ) AS average_waiting_time,

            ROUND(
                AVG(
                    CASE
                        WHEN c.consultation_start IS NOT NULL
                             AND c.consultation_end IS NOT NULL
                        THEN TIMESTAMPDIFF(
                            MINUTE,
                            c.consultation_start,
                            c.consultation_end
                        )
                    END
                ), 2
            ) AS average_consultation_time

        FROM doctors d

        LEFT JOIN appointments a
            ON d.doctor_id = a.doctor_id
            AND a.appointment_date BETWEEN %s AND %s

        LEFT JOIN opd_queue q
            ON a.appointment_id = q.appointment_id

        LEFT JOIN consultations c
            ON a.appointment_id = c.appointment_id

        GROUP BY d.doctor_id, d.doctor_name

        ORDER BY total_appointments DESC
    """

    try:
        return pd.read_sql(
            query,
            conn,
            params=(start_date, end_date)
        )

    finally:
        conn.close()


# ============================================================
# 4. DAILY OPD SUMMARY
# ============================================================

def get_daily_opd_summary(report_date):

    report_date = validate_report_date(report_date)

    conn = get_connection()

    query = """
        SELECT
            COUNT(DISTINCT a.appointment_id)
                AS total_appointments,

            COUNT(DISTINCT
                CASE
                    WHEN a.appointment_status = 'BOOKED'
                    THEN a.appointment_id
                END
            ) AS booked_appointments,

            COUNT(DISTINCT
                CASE
                    WHEN c.consultation_status = 'COMPLETED'
                    THEN c.appointment_id
                END
            ) AS completed_consultations,

            COUNT(DISTINCT
                CASE
                    WHEN q.queue_status = 'WAITING'
                    THEN q.appointment_id
                END
            ) AS waiting_patients,

            COUNT(DISTINCT
                CASE
                    WHEN q.queue_status = 'IN_PROGRESS'
                    THEN q.appointment_id
                END
            ) AS patients_in_consultation,

            ROUND(
                AVG(
                    CASE
                        WHEN q.check_in_time IS NOT NULL
                             AND c.consultation_start IS NOT NULL
                        THEN TIMESTAMPDIFF(
                            MINUTE,
                            q.check_in_time,
                            c.consultation_start
                        )
                    END
                ), 2
            ) AS average_waiting_time

        FROM appointments a

        LEFT JOIN opd_queue q
            ON a.appointment_id = q.appointment_id

        LEFT JOIN consultations c
            ON a.appointment_id = c.appointment_id

        WHERE a.appointment_date = %s
    """

    try:
        return pd.read_sql(
            query,
            conn,
            params=(report_date,)
        )

    finally:
        conn.close()


# ============================================================
# 5. DEPARTMENT APPOINTMENT REPORT
# ============================================================

def get_department_appointment_report(start_date, end_date):

    start_date, end_date = validate_date_range(
        start_date, end_date
    )

    conn = get_connection()

    query = """
        SELECT
            dep.department_name,
            COUNT(a.appointment_id) AS total_appointments

        FROM departments dep

        LEFT JOIN doctors d
            ON dep.department_id = d.department_id

        LEFT JOIN appointments a
            ON d.doctor_id = a.doctor_id
            AND a.appointment_date BETWEEN %s AND %s

        GROUP BY dep.department_id, dep.department_name

        ORDER BY total_appointments DESC
    """

    try:
        return pd.read_sql(
            query,
            conn,
            params=(start_date, end_date)
        )

    finally:
        conn.close()
