
import pandas as pd

from database import get_connection


# ============================================================
# 1. GET LIVE OPD QUEUE
# ============================================================

def get_live_queue(doctor_id=None):

    conn = get_connection()

    query = """
        SELECT
            q.queue_id,
            q.appointment_id,
            q.token_number,
            p.patient_name,
            d.doctor_name,
            q.queue_status,
            q.check_in_time
        FROM opd_queue q
        JOIN appointments a
            ON q.appointment_id = a.appointment_id
        JOIN patients p
            ON a.patient_id = p.patient_id
        JOIN doctors d
            ON a.doctor_id = d.doctor_id
    """

    params = ()

    if doctor_id is not None:
        query += " WHERE a.doctor_id = %s"
        params = (doctor_id,)

    query += """
        ORDER BY
            a.appointment_date,
            d.doctor_id,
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
# 2. UPDATE PATIENT STATUS
# ============================================================

def update_patient_status(appointment_id, action, doctor_id=None):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        conn.start_transaction()

        # Verify queue record and assigned doctor
        cursor.execute("""
            SELECT
                q.queue_status,
                a.doctor_id
            FROM opd_queue q
            JOIN appointments a
                ON q.appointment_id = a.appointment_id
            WHERE q.appointment_id = %s
            FOR UPDATE
        """, (appointment_id,))

        record = cursor.fetchone()

        if record is None:
            raise ValueError("Queue record not found.")

        current_status = record[0]
        assigned_doctor_id = record[1]

        # Prevent doctors from updating another doctor's patients
        if (
            doctor_id is not None
            and int(doctor_id) != int(assigned_doctor_id)
        ):
            raise PermissionError(
                "You are not authorized to update this patient's queue."
            )

        # ----------------------------------------------------
        # CHECK IN
        # ----------------------------------------------------

        if action == "CHECK_IN":

            if current_status != "NOT_ARRIVED":
                raise ValueError(
                    "Patient is not awaiting check-in."
                )

            cursor.execute("""
                UPDATE opd_queue
                SET queue_status = 'WAITING',
                    check_in_time = NOW()
                WHERE appointment_id = %s
            """, (appointment_id,))

        # ----------------------------------------------------
        # START CONSULTATION
        # ----------------------------------------------------

        elif action == "START":

            if current_status != "WAITING":
                raise ValueError(
                    "Patient must be waiting before consultation."
                )

            cursor.execute("""
                SELECT consultation_id
                FROM consultations
                WHERE appointment_id = %s
                FOR UPDATE
            """, (appointment_id,))

            if cursor.fetchone() is None:
                raise ValueError(
                    "Consultation record not found for this appointment."
                )

            cursor.execute("""
                UPDATE opd_queue
                SET queue_status = 'IN_PROGRESS'
                WHERE appointment_id = %s
            """, (appointment_id,))

            cursor.execute("""
                UPDATE consultations
                SET consultation_status = 'IN_PROGRESS',
                    consultation_start = NOW()
                WHERE appointment_id = %s
            """, (appointment_id,))

        # ----------------------------------------------------
        # COMPLETE CONSULTATION
        # ----------------------------------------------------

        elif action == "COMPLETE":

            if current_status != "IN_PROGRESS":
                raise ValueError(
                    "Consultation is not currently in progress."
                )

            cursor.execute("""
                SELECT
                    consultation_id,
                    consultation_status,
                    consultation_start
                FROM consultations
                WHERE appointment_id = %s
                FOR UPDATE
            """, (appointment_id,))

            consultation = cursor.fetchone()

            if consultation is None:
                raise ValueError(
                    "Consultation record not found for this appointment."
                )

            consultation_status = consultation[1]
            consultation_start = consultation[2]

            if (
                consultation_status != "IN_PROGRESS"
                or consultation_start is None
            ):
                raise ValueError(
                    "Consultation has not been properly started."
                )

            # Update queue status
            cursor.execute("""
                UPDATE opd_queue
                SET queue_status = 'COMPLETED'
                WHERE appointment_id = %s
            """, (appointment_id,))

            # Update consultation status
            cursor.execute("""
                UPDATE consultations
                SET consultation_status = 'COMPLETED',
                    consultation_end = NOW()
                WHERE appointment_id = %s
            """, (appointment_id,))

            # Update appointment status
            cursor.execute("""
                UPDATE appointments
                SET appointment_status = 'COMPLETED'
                WHERE appointment_id = %s
            """, (appointment_id,))

        else:

            raise ValueError("Invalid patient action.")

        conn.commit()

        return True

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()


# ============================================================
# 3. CALCULATE PATIENTS AHEAD
# ============================================================

def get_patients_ahead(appointment_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        query = """
            SELECT
                target.doctor_id,
                target.appointment_date,
                target.appointment_time,
                target_queue.token_number,

                (
                    SELECT COUNT(*)
                    FROM opd_queue q

                    JOIN appointments a
                        ON q.appointment_id = a.appointment_id

                    WHERE q.appointment_id != target.appointment_id

                      AND q.queue_status IN (
                          'WAITING',
                          'IN_PROGRESS'
                      )

                      AND a.doctor_id = target.doctor_id

                      AND a.appointment_date = target.appointment_date

                      AND (
                          a.appointment_time < target.appointment_time

                          OR (
                              a.appointment_time = target.appointment_time
                              AND q.token_number < target_queue.token_number
                          )
                      )
                ) AS patients_ahead

            FROM appointments target

            JOIN opd_queue target_queue
                ON target.appointment_id = target_queue.appointment_id

            WHERE target.appointment_id = %s
        """

        cursor.execute(query, (appointment_id,))
        result = cursor.fetchone()

        if result is None:
            raise ValueError(
                "Appointment not found or queue record missing."
            )

        return int(result[4])

    finally:
        cursor.close()
        conn.close()
