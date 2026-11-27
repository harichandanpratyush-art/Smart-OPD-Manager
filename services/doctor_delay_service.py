
import pandas as pd

from database import get_connection


# ============================================================
# 1. DOCTOR DELAY DETECTION DATA
# ============================================================

def get_doctor_delay_data(doctor_id=None):

    conn = get_connection()

    query = """
        SELECT
            a.appointment_id,
            a.doctor_id,
            p.patient_name,
            d.doctor_name,
            a.appointment_date,
            a.appointment_time,
            q.queue_status,
            q.check_in_time,
            c.consultation_start,

            CASE

                -- Consultation started and patient arrived on time
                WHEN c.consultation_start IS NOT NULL
                     AND q.check_in_time IS NOT NULL
                     AND q.check_in_time <= TIMESTAMP(
                         a.appointment_date,
                         a.appointment_time
                     )
                THEN GREATEST(
                    0,
                    TIMESTAMPDIFF(
                        MINUTE,
                        TIMESTAMP(
                            a.appointment_date,
                            a.appointment_time
                        ),
                        c.consultation_start
                    )
                )

                -- Patient arrived on time but is still waiting
                WHEN q.queue_status = 'WAITING'
                     AND q.check_in_time IS NOT NULL
                     AND q.check_in_time <= TIMESTAMP(
                         a.appointment_date,
                         a.appointment_time
                     )
                     AND NOW() > TIMESTAMP(
                         a.appointment_date,
                         a.appointment_time
                     )
                THEN GREATEST(
                    0,
                    TIMESTAMPDIFF(
                        MINUTE,
                        TIMESTAMP(
                            a.appointment_date,
                            a.appointment_time
                        ),
                        NOW()
                    )
                )

                ELSE NULL

            END AS start_delay_minutes,

            CASE
                WHEN q.queue_status = 'WAITING'
                     AND q.check_in_time IS NOT NULL
                THEN GREATEST(
                    0,
                    TIMESTAMPDIFF(
                        MINUTE,
                        q.check_in_time,
                        NOW()
                    )
                )
                ELSE NULL
            END AS waiting_minutes

        FROM appointments a

        JOIN patients p
            ON a.patient_id = p.patient_id

        JOIN doctors d
            ON a.doctor_id = d.doctor_id

        LEFT JOIN opd_queue q
            ON a.appointment_id = q.appointment_id

        LEFT JOIN consultations c
            ON a.appointment_id = c.appointment_id

        WHERE a.appointment_date = CURDATE()
    """

    params = ()

    if doctor_id is not None:
        query += " AND a.doctor_id = %s"
        params = (doctor_id,)

    query += """
        ORDER BY d.doctor_name, a.appointment_time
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
# 2. GET AVERAGE SIGNIFICANT DOCTOR DELAY
# ============================================================

def get_doctor_delay_minutes(doctor_id):

    conn = get_connection()

    query = """
        SELECT
            AVG(
                TIMESTAMPDIFF(
                    MINUTE,
                    TIMESTAMP(
                        a.appointment_date,
                        a.appointment_time
                    ),
                    c.consultation_start
                )
            ) AS average_delay

        FROM appointments a

        JOIN consultations c
            ON a.appointment_id = c.appointment_id

        JOIN opd_queue q
            ON a.appointment_id = q.appointment_id

        WHERE a.doctor_id = %s

          AND a.appointment_date = CURDATE()

          AND c.consultation_start IS NOT NULL

          -- Only include patients who checked in on time
          AND q.check_in_time IS NOT NULL

          AND q.check_in_time <= TIMESTAMP(
                a.appointment_date,
                a.appointment_time
          )

          -- Consider delays greater than 10 minutes
          AND TIMESTAMPDIFF(
                MINUTE,
                TIMESTAMP(
                    a.appointment_date,
                    a.appointment_time
                ),
                c.consultation_start
              ) > 10
    """

    try:

        result = pd.read_sql(
            query,
            conn,
            params=(doctor_id,)
        )

        if (
            result.empty
            or pd.isna(result.iloc[0]["average_delay"])
        ):
            return 0

        return max(
            0,
            int(result.iloc[0]["average_delay"])
        )

    finally:
        conn.close()
