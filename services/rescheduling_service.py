
import pandas as pd
import math

from datetime import datetime, timedelta
from database import get_connection


# ============================================================
# GET AFFECTED APPOINTMENTS
# ============================================================

def get_affected_appointments():

    conn = get_connection()

    query = """
        SELECT
            a.appointment_id,
            p.patient_name,
            d.doctor_name,
            a.doctor_id,
            a.appointment_date,
            a.appointment_time,
            q.queue_status
        FROM appointments a
        JOIN patients p
            ON a.patient_id = p.patient_id
        JOIN doctors d
            ON a.doctor_id = d.doctor_id
        JOIN opd_queue q
            ON a.appointment_id = q.appointment_id
        LEFT JOIN rescheduling_suggestions rs
            ON a.appointment_id = rs.appointment_id
           AND rs.suggestion_status = 'PENDING'
        WHERE a.appointment_date = CURDATE()
          AND a.appointment_status = 'BOOKED'
          AND q.queue_status = 'NOT_ARRIVED'
          AND TIMESTAMP(a.appointment_date, a.appointment_time) > NOW()
          AND rs.suggestion_id IS NULL
        ORDER BY a.doctor_id, a.appointment_time
    """

    try:
        return pd.read_sql(query, conn)

    finally:
        conn.close()


# ============================================================
# GET PENDING RESCHEDULING SUGGESTIONS
# ============================================================

def get_pending_rescheduling_suggestions():

    conn = get_connection()

    query = """
        SELECT
            rs.suggestion_id,
            rs.appointment_id,
            p.patient_name,
            d.doctor_name,
            rs.original_appointment_datetime,
            rs.suggested_appointment_datetime,
            rs.rescheduling_reason,
            rs.suggestion_status
        FROM rescheduling_suggestions rs
        JOIN appointments a
            ON rs.appointment_id = a.appointment_id
        JOIN patients p
            ON a.patient_id = p.patient_id
        JOIN doctors d
            ON a.doctor_id = d.doctor_id
        WHERE rs.suggestion_status = 'PENDING'
        ORDER BY rs.created_at DESC
    """

    try:
        return pd.read_sql(query, conn)

    finally:
        conn.close()


# ============================================================
# CHECK PATIENT APPOINTMENT CONFLICT
# ============================================================

def _has_patient_conflict(
    cursor,
    patient_id,
    appointment_datetime,
    appointment_id
):
    """
    Checks whether the patient has another booked appointment
    within 15 minutes of the proposed appointment time.
    """

    cursor.execute("""
        SELECT appointment_id
        FROM appointments
        WHERE patient_id = %s
          AND appointment_status = 'BOOKED'
          AND appointment_id != %s
          AND ABS(
                TIMESTAMPDIFF(
                    MINUTE,
                    TIMESTAMP(appointment_date, appointment_time),
                    %s
                )
              ) < 15
        LIMIT 1
        FOR UPDATE
    """, (
        patient_id,
        appointment_id,
        appointment_datetime
    ))

    return cursor.fetchone() is not None


# ============================================================
# RESPOND TO RESCHEDULING SUGGESTION
# ============================================================

def respond_to_rescheduling_suggestion(suggestion_id, decision):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        # 1. Get and lock the pending suggestion
        cursor.execute("""
            SELECT
                appointment_id,
                suggested_appointment_datetime
            FROM rescheduling_suggestions
            WHERE suggestion_id = %s
              AND suggestion_status = 'PENDING'
            FOR UPDATE
        """, (suggestion_id,))

        suggestion = cursor.fetchone()

        if suggestion is None:
            conn.rollback()
            return "This suggestion is no longer pending."

        appointment_id, suggested_datetime = suggestion

        if decision == "ACCEPT":

            # 2. Lock and verify the original appointment
            cursor.execute("""
                SELECT
                    appointment_status,
                    doctor_id,
                    patient_id
                FROM appointments
                WHERE appointment_id = %s
                FOR UPDATE
            """, (appointment_id,))

            appointment = cursor.fetchone()

            if appointment is None or appointment[0] != "BOOKED":
                conn.rollback()
                return "Appointment not found or no longer booked."

            doctor_id = appointment[1]
            patient_id = appointment[2]

            # 3. Validate the suggested slot
            if suggested_datetime is None:
                conn.rollback()
                return "Suggested appointment time is invalid."

            # 4. Check doctor availability and ensure
            # the suggested appointment is still in the future.
            available = is_doctor_available(
                doctor_id=doctor_id,
                appointment_datetime=suggested_datetime,
                appointment_id=appointment_id
            )

            if not available:
                conn.rollback()
                return (
                    "This suggested slot is no longer available "
                    "or has already passed. Please generate a new suggestion."
                )

            # 5. Check patient availability
            patient_conflict = _has_patient_conflict(
                cursor=cursor,
                patient_id=patient_id,
                appointment_datetime=suggested_datetime,
                appointment_id=appointment_id
            )

            if patient_conflict:
                conn.rollback()
                return (
                    "The patient already has another appointment "
                    "near this time. Please generate a new suggestion."
                )

            # 6. Update appointment only if both checks pass
            cursor.execute("""
                UPDATE appointments
                SET appointment_date = DATE(%s),
                    appointment_time = TIME(%s)
                WHERE appointment_id = %s
            """, (
                suggested_datetime,
                suggested_datetime,
                appointment_id
            ))

            new_status = "ACCEPTED"

        elif decision == "REJECT":

            new_status = "REJECTED"

        else:
            conn.rollback()
            return "Invalid decision."

        # 7. Update suggestion status
        cursor.execute("""
            UPDATE rescheduling_suggestions
            SET suggestion_status = %s,
                responded_at = NOW()
            WHERE suggestion_id = %s
        """, (new_status, suggestion_id))

        conn.commit()

        return f"Suggestion {new_status.lower()} successfully."

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# ============================================================
# FIND AVAILABLE RESCHEDULING SLOT
# ============================================================

def find_available_reschedule_slot(
    doctor_id,
    appointment_id,
    original_datetime,
    delay_minutes
):

    if delay_minutes <= 0:
        return None

    original_datetime = pd.to_datetime(
        original_datetime
    ).to_pydatetime()

    revised_time = original_datetime + timedelta(
        minutes=delay_minutes
    )

    minutes_from_midnight = (
        revised_time.hour * 60 + revised_time.minute
    )

    rounded_minutes = math.ceil(
        minutes_from_midnight / 15
    ) * 15

    candidate_time = (
        original_datetime.replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0
        )
        + timedelta(minutes=rounded_minutes)
    )

    if candidate_time.date() != original_datetime.date():
        return None

    # Check up to 8 possible slots (15-minute intervals)
    for attempt in range(8):

        suggested_time = candidate_time + timedelta(
            minutes=15 * attempt
        )

        if suggested_time.date() != original_datetime.date():
            break

        available = is_doctor_available(
            doctor_id=doctor_id,
            appointment_datetime=suggested_time,
            appointment_id=appointment_id
        )

        if available:
            return suggested_time

    return None


# ============================================================
# SAVE RESCHEDULING SUGGESTION
# ============================================================

def save_rescheduling_suggestion(
    appointment_id,
    original_datetime,
    suggested_datetime,
    reason
):

    if suggested_datetime is None:
        return None

    suggested_datetime = pd.to_datetime(
        suggested_datetime
    ).to_pydatetime()

    original_datetime = pd.to_datetime(
        original_datetime
    ).to_pydatetime()

    conn = get_connection()
    cursor = conn.cursor()

    try:
        conn.start_transaction()

        # 1. Verify and lock the appointment
        cursor.execute("""
            SELECT
                doctor_id,
                appointment_status,
                patient_id
            FROM appointments
            WHERE appointment_id = %s
            FOR UPDATE
        """, (appointment_id,))

        appointment = cursor.fetchone()

        if appointment is None or appointment[1] != "BOOKED":
            conn.rollback()
            return None

        doctor_id = appointment[0]
        patient_id = appointment[2]

        # 2. Check for an existing pending suggestion
        cursor.execute("""
            SELECT suggestion_id
            FROM rescheduling_suggestions
            WHERE appointment_id = %s
              AND suggestion_status = 'PENDING'
            FOR UPDATE
        """, (appointment_id,))

        if cursor.fetchone() is not None:
            conn.rollback()
            return None

        # 3. Validate doctor availability and future time
        available = is_doctor_available(
            doctor_id=doctor_id,
            appointment_datetime=suggested_datetime,
            appointment_id=appointment_id
        )

        if not available:
            conn.rollback()
            return None

        # 4. Validate patient availability
        patient_conflict = _has_patient_conflict(
            cursor=cursor,
            patient_id=patient_id,
            appointment_datetime=suggested_datetime,
            appointment_id=appointment_id
        )

        if patient_conflict:
            conn.rollback()
            return None

        # 5. Save the suggestion
        cursor.execute("""
            INSERT INTO rescheduling_suggestions (
                appointment_id,
                original_appointment_datetime,
                suggested_appointment_datetime,
                rescheduling_reason,
                suggestion_status
            )
            VALUES (%s, %s, %s, %s, 'PENDING')
        """, (
            appointment_id,
            original_datetime,
            suggested_datetime,
            reason
        ))

        suggestion_id = cursor.lastrowid

        conn.commit()

        return suggestion_id

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


# ============================================================
# CHECK DOCTOR AVAILABILITY
# ============================================================

def is_doctor_available(
    doctor_id,
    appointment_datetime,
    appointment_id=None
):

    appointment_datetime = pd.to_datetime(
        appointment_datetime
    ).to_pydatetime()

    appointment_date = appointment_datetime.date()
    appointment_time = appointment_datetime.time()

    day_of_week = appointment_date.weekday()

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # 1. Check whether the proposed time is in the future
        cursor.execute("SELECT NOW() AS current_datetime")

        current_datetime = cursor.fetchone()["current_datetime"]

        if appointment_datetime <= current_datetime:
            return False

        # 2. Check doctor's working schedule
        cursor.execute("""
            SELECT
                start_time,
                end_time,
                break_start,
                break_end,
                is_working
            FROM doctor_schedule
            WHERE doctor_id = %s
              AND day_of_week = %s
        """, (doctor_id, day_of_week))

        schedule = cursor.fetchone()

        if schedule is None or not schedule["is_working"]:
            return False

        # MySQL TIME values may be returned as timedelta, time, or text.
        def convert_to_time(value):

            if value is None:
                return None

            if isinstance(value, timedelta):
                return (datetime.min + value).time()

            if isinstance(value, str):
                return pd.to_datetime(value).time()

            return value

        start_time = convert_to_time(schedule["start_time"])
        end_time = convert_to_time(schedule["end_time"])
        break_start = convert_to_time(schedule["break_start"])
        break_end = convert_to_time(schedule["break_end"])

        # 3. Check working hours
        if not (start_time <= appointment_time < end_time):
            return False

        # 4. Check doctor's break
        if (
            break_start is not None
            and break_end is not None
            and break_start <= appointment_time < break_end
        ):
            return False

        # 5. Check existing appointment conflicts
        query = """
            SELECT COUNT(*) AS conflict_count
            FROM appointments
            WHERE doctor_id = %s
              AND appointment_date = %s
              AND appointment_status = 'BOOKED'
              AND ABS(
                    TIMESTAMPDIFF(
                        MINUTE,
                        TIMESTAMP(appointment_date, appointment_time),
                        %s
                    )
                  ) < 15
        """

        params = [
            doctor_id,
            appointment_date,
            appointment_datetime
        ]

        if appointment_id is not None:
            query += " AND appointment_id != %s"
            params.append(appointment_id)

        cursor.execute(query, tuple(params))

        conflict_count = cursor.fetchone()["conflict_count"]

        return conflict_count == 0

    finally:
        cursor.close()
        conn.close()
