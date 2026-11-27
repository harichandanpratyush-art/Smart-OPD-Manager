
import streamlit as st

from datetime import date

from services.patient_service import (
    search_patient_by_phone,
    get_departments,
    get_doctors_by_department,
    get_available_time_slots,
    get_available_appointment_dates,
    book_appointment
)

from services.appointment_service import clear_appointment_cache


# ============================================================
# PATIENT REGISTRATION AND APPOINTMENT BOOKING
# ============================================================

def render_appointment_registration():

    st.title("📝 Patient Registration & Appointment Booking")

    st.write(
        "Search for an existing patient or register a new patient "
        "and book an OPD appointment."
    )

    st.divider()

    # ========================================================
    # 1. PATIENT SEARCH
    # ========================================================

    st.subheader("🔍 Search Patient")

    with st.form("patient_search_form"):

        phone = st.text_input(
            "Enter Patient Phone Number",
            max_chars=15,
            placeholder="Enter registered phone number"
        ).strip()

        search_clicked = st.form_submit_button(
            "Search Patient",
            width="stretch"
        )

    if search_clicked:

        if not phone:

            st.error("Please enter a phone number.")

            st.session_state.pop(
                "patient_search_results", None
            )

            st.session_state.pop(
                "patient_search_phone", None
            )

        else:

            try:

                patients = search_patient_by_phone(phone)

                st.session_state.patient_search_results = patients
                st.session_state.patient_search_phone = phone

                if patients:

                    st.success(
                        f"{len(patients)} matching patient record(s) found."
                    )

                else:

                    st.info(
                        "No existing patient found. "
                        "Please register the patient below."
                    )

            except Exception as e:

                st.error(f"Patient search failed: {e}")

    # ========================================================
    # 2. CHECK SEARCH RESULTS
    # ========================================================

    patients = st.session_state.get(
        "patient_search_results"
    )

    searched_phone = st.session_state.get(
        "patient_search_phone"
    )

    if patients is None:

        st.info("Search for a patient to continue.")

        return

    # ========================================================
    # 3. EXISTING PATIENT SELECTION
    # ========================================================

    selected_patient_id = None

    if patients:

        st.divider()

        st.subheader("👤 Existing Patient Details")

        patient_options = {
            (
                f"{p['patient_name']} "
                f"(Patient ID: {p['patient_id']})"
            ): p
            for p in patients
        }

        selected_patient_label = st.selectbox(
            "Select Patient",
            list(patient_options.keys()),
            key="booking_patient_selection"
        )

        selected_patient = patient_options[
            selected_patient_label
        ]

        selected_patient_id = selected_patient["patient_id"]

        col1, col2 = st.columns(2)

        with col1:

            st.text_input(
                "Patient Name",
                value=selected_patient["patient_name"],
                disabled=True
            )

            st.text_input(
                "Phone Number",
                value=selected_patient["phone"],
                disabled=True
            )

        with col2:

            st.text_input(
                "Age",
                value=str(selected_patient["age"] or ""),
                disabled=True
            )

            st.text_input(
                "Gender",
                value=selected_patient["gender"] or "",
                disabled=True
            )

    # ========================================================
    # 4. NEW PATIENT REGISTRATION
    # ========================================================

    else:

        st.divider()

        st.subheader("➕ Register New Patient")

        st.info(
            "Enter the patient's details below to create "
            "a new patient record."
        )

        patient_name = st.text_input(
            "Patient Full Name",
            key="new_patient_name"
        )

        col1, col2 = st.columns(2)

        with col1:

            age = st.number_input(
                "Age",
                min_value=0,
                max_value=120,
                value=25,
                key="new_patient_age"
            )

        with col2:

            gender = st.selectbox(
                "Gender",
                ["Male", "Female", "Other"],
                key="new_patient_gender"
            )

    # ========================================================
    # 5. DEPARTMENT AND DOCTOR SELECTION
    # ========================================================

    st.divider()

    st.subheader("👨‍⚕️ Doctor Selection")

    try:

        departments = get_departments()

        if departments.empty:

            st.warning("No departments are available.")
            return

        department_options = {
            row["department_name"]: row["department_id"]
            for _, row in departments.iterrows()
        }

        selected_department = st.selectbox(
            "Select Department",
            list(department_options.keys()),
            key="booking_department"
        )

        department_id = department_options[
            selected_department
        ]

        doctors = get_doctors_by_department(department_id)

        if doctors.empty:

            st.warning(
                "No available doctors in this department."
            )

            return

        doctor_options = {
            (
                f"{row['doctor_name']} "
                f"({row['specialization'] or 'General'})"
            ): row["doctor_id"]
            for _, row in doctors.iterrows()
        }

        selected_doctor = st.selectbox(
            "Select Doctor",
            list(doctor_options.keys()),
            key="booking_doctor"
        )

        doctor_id = doctor_options[selected_doctor]

    except Exception as e:

        st.error(f"Unable to load appointment details: {e}")
        return

    # ========================================================
    # 6. GET DOCTOR AVAILABLE APPOINTMENT DATES
    # ========================================================

    st.divider()

    st.subheader("📅 Appointment Date & Available Time")

    try:

        available_dates = get_available_appointment_dates(
            doctor_id=doctor_id,
            days_ahead=90
        )

        if not available_dates:

            st.warning(
                "This doctor has no working days configured."
            )

            return

        appointment_date = st.selectbox(
            "Select Doctor's Available Date",
            options=available_dates,
            format_func=lambda d: d.strftime(
                "%A, %d %B %Y"
            ),
            key=f"booking_available_date_{doctor_id}"
        )

    except Exception as e:

        st.error(
            f"Unable to load available appointment dates: {e}"
        )

        return

    # ========================================================
    # 7. FETCH AVAILABLE TIME SLOTS
    # ========================================================

    try:

        available_slots = get_available_time_slots(
            doctor_id=doctor_id,
            appointment_date=appointment_date,
            patient_id=selected_patient_id,
            slot_interval=15
        )

    except Exception as e:

        st.error(
            f"Unable to fetch available appointment slots: {e}"
        )

        return

    if available_slots:

        st.success(
            f"{len(available_slots)} available time slot(s) found."
        )

        appointment_time = st.selectbox(
            "Select Available Appointment Time",
            options=available_slots,
            format_func=lambda slot: slot.strftime("%I:%M %p"),
            key=(
                f"booking_available_time_"
                f"{doctor_id}_{appointment_date.isoformat()}"
            )
        )

    else:

        st.warning(
            "No available time slots for this doctor on the selected date. "
            "All slots may be booked, or the remaining slots may have passed."
        )

        appointment_time = None

    # ========================================================
    # 8. APPOINTMENT TYPE
    # ========================================================

    appointment_type = st.selectbox(
        "Appointment Type",
        ["SCHEDULED", "WALK_IN"],
        key="booking_appointment_type"
    )

    # ========================================================
    # 9. CONFIRM BOOKING
    # ========================================================

    st.divider()

    st.subheader("✅ Confirm Appointment")

    book_clicked = st.button(
        "Confirm Appointment Booking",
        width="stretch",
        type="primary",
        disabled=appointment_time is None
    )

    # ========================================================
    # 10. SAVE APPOINTMENT
    # ========================================================

    if book_clicked:

        if not patients and not patient_name.strip():

            st.error("Please enter the patient's name.")

        else:

            try:

                if patients:

                    result = book_appointment(
                        doctor_id=doctor_id,
                        appointment_date=appointment_date,
                        appointment_time=appointment_time,
                        appointment_type=appointment_type,
                        patient_id=selected_patient_id
                    )

                else:

                    result = book_appointment(
                        doctor_id=doctor_id,
                        appointment_date=appointment_date,
                        appointment_time=appointment_time,
                        appointment_type=appointment_type,
                        patient_details={
                            "patient_name": patient_name.strip(),
                            "age": age,
                            "gender": gender,
                            "phone": searched_phone
                        }
                    )

                clear_appointment_cache()

                st.success(
                    "Appointment booked successfully!"
                )

                st.write("### Booking Confirmation")

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Patient ID",
                    result["patient_id"]
                )

                col2.metric(
                    "Appointment ID",
                    result["appointment_id"]
                )

                col3.metric(
                    "Queue Token",
                    result["token_number"]
                )

                st.write(
                    "**Appointment Type:**",
                    result["appointment_type"]
                )

                st.write(
                    "**Queue Status:**",
                    result["queue_status"]
                )

                st.write(
                    "**Appointment Date:**",
                    appointment_date.strftime("%d-%m-%Y")
                )

                st.write(
                    "**Appointment Time:**",
                    appointment_time.strftime("%I:%M %p")
                )

                st.balloons()

                st.session_state.pop(
                    "patient_search_results",
                    None
                )

                st.session_state.pop(
                    "patient_search_phone",
                    None
                )

            except Exception as e:

                st.error(
                    f"Unable to book appointment: {e}"
                )
