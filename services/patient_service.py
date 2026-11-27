
import pandas as pd

from datetime import date, datetime, timedelta

from database import get_connection
from services.rescheduling_service import is_doctor_available


# ============================================================
# 1. SEARCH PATIENT BY PHONE NUMBER
# ============================================================

def search_patient_by_phone(phone):

    phone = str(phone).strip()

    if not phone:
        raise ValueError("Please enter a phone number.")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                patient_id,
                patient_name,
                age,
                gender,
                phone
            FROM patients
            WHERE phone = %s
            ORDER BY patient_id
        """, (phone,))

        return cursor.fetchall()

    finally:
        cursor.close()
        conn.close()


# ============================================================
# 2. GET ALL DEPARTMENTS
# ============================================================

def get_departments():

    conn = get_connection()

    try:

        query = """
            SELECT
                department_id,
                department_name
            FROM departments
            ORDER BY department_name
        """

        return pd.read_sql(query, conn)

    finally:
        conn.close()


# ============================================================
# 3. GET DOCTORS BY DEPARTMENT
# ============================================================

def get_doctors_by_department(department_id):

    conn = get_connection()

    try:

        query = """
            SELECT
                doctor_id,
                doctor_name,
                department_id,
                specialization,
                consultation_fee
            FROM doctors
            WHERE department_id = %s
              AND is_available = 1
            ORDER BY doctor_name
        """

        return pd.read_sql(
            query,
            conn,
            params=(department_id,)
        )

    finally:
        conn.close()


# ============================================================
# 4. BOOK APPOINTMENT
# ============================================================

def book_appointment(
    doctor_id,
    appointment_date,
    appointment_time,
    appointment_type,
    patient_id=None,
    patient_details=None
):

    conn = get_connection()
    cursor = conn.cursor()

    try:

        conn.start_transaction()

        # ----------------------------------------------------
        # A. VALIDATE APPOINTMENT DETAILS
        # ----------------------------------------------------

        if appointment_date is None:
            raise ValueError("Appointment date is required.")

        if appointment_time is None:
            raise ValueError("Appointment time is required.")

        appointment_date = pd.to_datetime(
            appointment_date
        ).date()

        if isinstance(appointment_time, str):
            appointment_time = pd.to_datetime(
                appointment_time
            ).time()

        if appointment_date < date.today():
            raise ValueError(
                "Appointment date cannot be in the past."
            )

        appointment_datetime = datetime.combine(
            appointment_date,
            appointment_time
        )

        if appointment_datetime <= datetime.now():
            raise ValueError(
                "Appointment time must be in the future."
            )

        appointment_type = str(
            appointment_type
        ).upper()

        if appointment_type not in (
            "SCHEDULED",
            "WALK_IN"
        ):
            raise ValueError("Invalid appointment type.")

        # ----------------------------------------------------
        # B. LOCK AND VERIFY DOCTOR
        # ----------------------------------------------------

        cursor.execute("""
            SELECT
                doctor_id,
                department_id,
                is_available
            FROM doctors
            WHERE doctor_id = %s
            FOR UPDATE
        """, (doctor_id,))

        doctor = cursor.fetchone()

        if doctor is None:
            raise ValueError(
                "Selected doctor does not exist."
            )

        if doctor[2] != 1:
            raise ValueError(
                "Selected doctor is not available."
            )

        # ----------------------------------------------------
        # C. VALIDATE DOCTOR WORKING HOURS
        # ----------------------------------------------------

        available = is_doctor_available(
            doctor_id=doctor_id,
            appointment_datetime=appointment_datetime
        )

        if not available:
            raise ValueError(
                "The selected doctor is not available "
                "at this date and time. Please check "
                "the doctor's working hours, weekly "
                "schedule, break timings and existing "
                "appointments."
            )

        # ----------------------------------------------------
        # D. VALIDATE OR REGISTER PATIENT
        # ----------------------------------------------------

        if patient_id is None:

            if not patient_details:
                raise ValueError(
                    "Patient details are required."
                )

            patient_name = str(
                patient_details.get("patient_name", "")
            ).strip()

            phone = str(
                patient_details.get("phone", "")
            ).strip()

            age = patient_details.get("age")
            gender = patient_details.get("gender")

            if not patient_name:
                raise ValueError(
                    "Patient name is required."
                )

            if not phone:
                raise ValueError(
                    "Patient phone number is required."
                )

            if age is not None and (
                isinstance(age, bool) or int(age) < 0
            ):
                raise ValueError(
                    "Please enter a valid patient age."
                )

            cursor.execute("""
                INSERT INTO patients (
                    patient_name,
                    age,
                    gender,
                    phone
                )
                VALUES (%s, %s, %s, %s)
            """, (
                patient_name,
                age,
                gender,
                phone
            ))

            patient_id = cursor.lastrowid

        else:

            cursor.execute("""
                SELECT patient_id
                FROM patients
                WHERE patient_id = %s
            """, (patient_id,))

            if cursor.fetchone() is None:
                raise ValueError(
                    "Selected patient does not exist."
                )

        # ----------------------------------------------------
        # E. CHECK DOCTOR APPOINTMENT CONFLICT
        # ----------------------------------------------------

        cursor.execute("""
            SELECT appointment_id
            FROM appointments
            WHERE doctor_id = %s
              AND appointment_date = %s
              AND appointment_time = %s
              AND COALESCE(appointment_status, '') != 'CANCELLED'
            LIMIT 1
        """, (
            doctor_id,
            appointment_date,
            appointment_time
        ))

        if cursor.fetchone():
            raise ValueError(
                "This doctor already has an appointment "
                "at the selected date and time."
            )

        # ----------------------------------------------------
        # F. CHECK PATIENT APPOINTMENT CONFLICT
        # ----------------------------------------------------

        cursor.execute("""
            SELECT appointment_id
            FROM appointments
            WHERE patient_id = %s
              AND appointment_date = %s
              AND appointment_time = %s
              AND COALESCE(appointment_status, '') != 'CANCELLED'
            LIMIT 1
        """, (
            patient_id,
            appointment_date,
            appointment_time
        ))

        if cursor.fetchone():
            raise ValueError(
                "This patient already has an appointment "
                "at the selected date and time."
            )

        # ----------------------------------------------------
        # G. GENERATE NEXT QUEUE TOKEN
        # ----------------------------------------------------

        cursor.execute("""
            SELECT COALESCE(MAX(q.token_number), 0) + 1
            FROM opd_queue q
            JOIN appointments a
                ON q.appointment_id = a.appointment_id
            WHERE a.doctor_id = %s
              AND a.appointment_date = %s
        """, (
            doctor_id,
            appointment_date
        ))

        token_number = cursor.fetchone()[0]

        # ----------------------------------------------------
        # H. INSERT APPOINTMENT
        # ----------------------------------------------------

        cursor.execute("""
            INSERT INTO appointments (
                patient_id,
                doctor_id,
                appointment_date,
                appointment_time,
                appointment_type,
                appointment_status
            )
            VALUES (%s, %s, %s, %s, %s, 'BOOKED')
        """, (
            patient_id,
            doctor_id,
            appointment_date,
            appointment_time,
            appointment_type
        ))

        appointment_id = cursor.lastrowid

        # ----------------------------------------------------
        # I. CREATE OPD QUEUE RECORD
        # ----------------------------------------------------

        if appointment_type == "WALK_IN":

            queue_status = "WAITING"

            cursor.execute("""
                INSERT INTO opd_queue (
                    appointment_id,
                    token_number,
                    queue_status,
                    check_in_time
                )
                VALUES (%s, %s, %s, NOW())
            """, (
                appointment_id,
                token_number,
                queue_status
            ))

        else:

            queue_status = "NOT_ARRIVED"

            cursor.execute("""
                INSERT INTO opd_queue (
                    appointment_id,
                    token_number,
                    queue_status
                )
                VALUES (%s, %s, %s)
            """, (
                appointment_id,
                token_number,
                queue_status
            ))

        # ----------------------------------------------------
        # J. CREATE CONSULTATION RECORD
        # ----------------------------------------------------

        cursor.execute("""
            INSERT INTO consultations (
                appointment_id,
                consultation_status
            )
            VALUES (%s, 'PENDING')
        """, (appointment_id,))

        # ----------------------------------------------------
        # K. COMMIT TRANSACTION
        # ----------------------------------------------------

        conn.commit()

        return {
            "patient_id": patient_id,
            "appointment_id": appointment_id,
            "token_number": token_number,
            "appointment_type": appointment_type,
            "queue_status": queue_status
        }

    except Exception:

        conn.rollback()
        raise

    finally:

        cursor.close()
        conn.close()


# ============================================================
# 5. GET AVAILABLE APPOINTMENT TIME SLOTS
# ============================================================

def get_available_time_slots(
    doctor_id,
    appointment_date,
    patient_id=None,
    slot_interval=15
):

    if appointment_date is None:
        return []

    if slot_interval <= 0:
        raise ValueError("Slot interval must be greater than zero.")

    appointment_date = pd.to_datetime(
        appointment_date
    ).date()

    if appointment_date < date.today():
        return []

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        # ----------------------------------------------------
        # A. GET DOCTOR WORKING SCHEDULE
        # ----------------------------------------------------

        day_of_week = appointment_date.weekday()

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
        """, (
            doctor_id,
            day_of_week
        ))

        schedule = cursor.fetchone()

        if schedule is None or not schedule["is_working"]:
            return []

        # ----------------------------------------------------
        # B. CONVERT MYSQL TIME VALUES
        # ----------------------------------------------------

        def convert_to_time(value):

            if value is None:
                return None

            if isinstance(value, datetime):
                return value.time()

            if isinstance(value, timedelta):
                return (datetime.min + value).time()

            if isinstance(value, str):
                return pd.to_datetime(value).time()

            return value

        start_time = convert_to_time(
            schedule["start_time"]
        )

        end_time = convert_to_time(
            schedule["end_time"]
        )

        break_start = convert_to_time(
            schedule["break_start"]
        )

        break_end = convert_to_time(
            schedule["break_end"]
        )

        if start_time is None or end_time is None:
            return []

        # ----------------------------------------------------
        # C. GET EXISTING DOCTOR APPOINTMENTS
        # ----------------------------------------------------

        cursor.execute("""
            SELECT appointment_time
            FROM appointments
            WHERE doctor_id = %s
              AND appointment_date = %s
              AND COALESCE(appointment_status, '') != 'CANCELLED'
        """, (
            doctor_id,
            appointment_date
        ))

        doctor_appointments = [
            convert_to_time(row["appointment_time"])
            for row in cursor.fetchall()
        ]

        # ----------------------------------------------------
        # D. GET PATIENT'S EXISTING APPOINTMENTS
        # ----------------------------------------------------

        patient_appointments = []

        if patient_id is not None:

            cursor.execute("""
                SELECT appointment_time
                FROM appointments
                WHERE patient_id = %s
                  AND appointment_date = %s
                  AND COALESCE(appointment_status, '') != 'CANCELLED'
            """, (
                patient_id,
                appointment_date
            ))

            patient_appointments = [
                convert_to_time(row["appointment_time"])
                for row in cursor.fetchall()
            ]

        # ----------------------------------------------------
        # E. GENERATE AVAILABLE TIME SLOTS
        # ----------------------------------------------------

        available_slots = []

        current_datetime = datetime.now()

        current_slot = datetime.combine(
            appointment_date,
            start_time
        )

        closing_datetime = datetime.combine(
            appointment_date,
            end_time
        )

        while current_slot < closing_datetime:

            slot_time = current_slot.time()

            # Do not show past time slots
            if current_slot <= current_datetime:
                current_slot += timedelta(
                    minutes=slot_interval
                )
                continue

            # Exclude doctor's break time
            if (
                break_start is not None
                and break_end is not None
                and break_start <= slot_time < break_end
            ):
                current_slot += timedelta(
                    minutes=slot_interval
                )
                continue

            # Check whether doctor already has an appointment
            doctor_conflict = any(
                abs(
                    (
                        datetime.combine(
                            appointment_date,
                            existing_time
                        ) - current_slot
                    ).total_seconds()
                ) < 15 * 60
                for existing_time in doctor_appointments
                if existing_time is not None
            )

            # Check whether patient already has an appointment
            patient_conflict = any(
                existing_time == slot_time
                for existing_time in patient_appointments
                if existing_time is not None
            )

            if not doctor_conflict and not patient_conflict:
                available_slots.append(slot_time)

            current_slot += timedelta(
                minutes=slot_interval
            )

        return available_slots

    finally:

        cursor.close()
        conn.close()

# ============================================================
# 6. GET AVAILABLE APPOINTMENT DATES
# ============================================================

def get_available_appointment_dates(
    doctor_id,
    days_ahead=90
):

    if days_ahead <= 0:
        return []

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT day_of_week
            FROM doctor_schedule
            WHERE doctor_id = %s
              AND is_working = 1
        """, (doctor_id,))

        schedule = cursor.fetchall()

        working_days = {
            row["day_of_week"]
            for row in schedule
        }

        if not working_days:
            return []

        today = date.today()

        available_dates = []

        for day_offset in range(days_ahead + 1):

            appointment_date = today + timedelta(
                days=day_offset
            )

            if appointment_date.weekday() in working_days:

                available_dates.append(
                    appointment_date
                )

        return available_dates

    finally:

        cursor.close()
        conn.close()
