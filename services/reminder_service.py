
import pandas as pd

from database import get_connection


# ============================================================
# 1. GENERATE APPOINTMENT REMINDERS
# ============================================================

def generate_appointment_reminders():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                a.appointment_id,
                p.patient_name,
                d.doctor_name,
                a.appointment_date,
                a.appointment_time

            FROM appointments a

            JOIN patients p
                ON a.patient_id = p.patient_id

            JOIN doctors d
                ON a.doctor_id = d.doctor_id

            LEFT JOIN appointment_reminders r
                ON a.appointment_id = r.appointment_id

            LEFT JOIN opd_queue q
                ON a.appointment_id = q.appointment_id

            WHERE TIMESTAMP(
                    a.appointment_date,
                    a.appointment_time
                  )
                  BETWEEN NOW()
                  AND DATE_ADD(NOW(), INTERVAL 30 MINUTE)

              AND a.appointment_status = 'BOOKED'

              AND (
                    q.queue_status IS NULL
                    OR q.queue_status = 'NOT_ARRIVED'
                  )

              AND r.reminder_id IS NULL

            ORDER BY a.appointment_time
        """)

        appointments = cursor.fetchall()

        created_count = 0

        for appointment in appointments:

            message = (
                f"Hello {appointment['patient_name']}, "
                f"this is a reminder that your appointment "
                f"with {appointment['doctor_name']} is scheduled "
                f"for {appointment['appointment_time']}. "
                "Please arrive on time. Thank you!"
            )

            cursor.execute("""
                INSERT IGNORE INTO appointment_reminders (
                    appointment_id,
                    reminder_message,
                    reminder_status
                )
                VALUES (%s, %s, 'PENDING')
            """, (
                appointment["appointment_id"],
                message
            ))

            if cursor.rowcount == 1:
                created_count += 1

        conn.commit()

        return created_count

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()


# ============================================================
# 2. GET APPOINTMENT REMINDERS
# ============================================================

def get_appointment_reminders():

    conn = get_connection()

    query = """
        SELECT
            r.reminder_id,
            r.appointment_id,
            p.patient_name,
            d.doctor_name,
            a.appointment_date,
            a.appointment_time,
            r.reminder_message,
            r.reminder_status,
            r.reminder_created_at,
            r.sent_at

        FROM appointment_reminders r

        JOIN appointments a
            ON r.appointment_id = a.appointment_id

        JOIN patients p
            ON a.patient_id = p.patient_id

        JOIN doctors d
            ON a.doctor_id = d.doctor_id

        ORDER BY r.reminder_created_at DESC
    """

    try:

        return pd.read_sql(query, conn)

    finally:

        conn.close()


# ============================================================
# 3. MARK REMINDER AS SENT
# ============================================================

def mark_reminder_as_sent(reminder_id):

    if not isinstance(reminder_id, int) or reminder_id <= 0:
        raise ValueError("Invalid reminder ID.")

    conn = get_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("""
            UPDATE appointment_reminders

            SET reminder_status = 'SENT',
                sent_at = NOW()

            WHERE reminder_id = %s
              AND reminder_status = 'PENDING'
        """, (reminder_id,))

        updated = cursor.rowcount

        conn.commit()

        return updated

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()
