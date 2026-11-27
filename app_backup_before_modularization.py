
import streamlit as st
import pandas as pd
import plotly.express as px
import math
from datetime import datetime, timedelta, time

from database import get_connection
from services.auth_service import (
    authenticate_user,
    create_user,
    get_doctors
)

from services.appointment_service import (
    get_appointments,
    get_appointment_report
)

from services.queue_service import (
    get_live_queue,
    update_patient_status
)

from services.reporting_service import (
    get_waiting_time_report,
    get_doctor_performance_report,
    get_daily_opd_summary,
    get_department_appointment_report
)

from services.reminder_service import (
    generate_appointment_reminders,
    get_appointment_reminders,
    mark_reminder_as_sent
)

from services.prediction_service import (
    load_model,
    predict_waiting_time,
    load_data
)
from services.prediction_input_service import (
    get_prediction_inputs
)
from services.doctor_delay_service import (
    get_doctor_delay_data,
    get_doctor_delay_minutes
)
from services.rescheduling_service import (
    get_affected_appointments,
    get_pending_rescheduling_suggestions,
    respond_to_rescheduling_suggestion,
    find_available_reschedule_slot,
    save_rescheduling_suggestion
)

from services.analytics_service import (
    get_opd_summary,
    get_department_analytics,
    get_doctor_analytics,
    get_waiting_time_analytics,
    get_queue_analytics,
    get_patient_analytics
)

# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Smart OPD Manager",
    page_icon="🏥",
    layout="wide"
)
# ============================================================
# 3. APPLICATION HEADER
# ============================================================

st.title("🏥 Smart OPD Manager")
st.caption("AI-powered OPD Appointment and Waiting Time Management")


# ============================================================
# 4. LOAD AI MODEL
# ============================================================

try:
    model = load_model()
    model_error = None

except Exception as e:
    model = None
    model_error = str(e)


# ============================================================
# 5. LOAD TRAINING DATA
# ============================================================


try:
    training_data = load_data()
    data_error = None
except Exception as e:
    training_data = pd.DataFrame()
    data_error = str(e)


# ==================================================
# 2. USER LOGIN AND AUTHENTICATION
# ==================================================

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:

    st.title("🏥 Smart OPD Manager")
    st.subheader("User Login")

    with st.form("login_form"):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        login_button = st.form_submit_button(
            "Login",
            use_container_width=True
        )

    if login_button:

        if not username or not password:
            st.warning("Please enter username and password.")

        else:
            user = authenticate_user(username, password)

            if user:

                st.session_state.authenticated = True
                st.session_state.user = user

                st.success("Login successful!")

                st.rerun()

            else:
                st.error("Invalid username or password.")

    st.stop()


# ==================================================
# LOGGED-IN USER INFORMATION
# ==================================================

logged_in_user = st.session_state.user



# ==================================================
# SIDEBAR NAVIGATION - ROLE BASED ACCESS
# ==================================================

st.sidebar.title("🏥 Smart OPD Manager")

st.sidebar.success(
    f"Logged in as: {logged_in_user['username']}"
)

st.sidebar.caption(
    f"Role: {logged_in_user['role']}"
)

# Role-based module permissions

role_permissions = {

    "ADMIN": [
    "Dashboard",
    "Appointment Details",
    "AI Waiting Time Prediction",
    "Live Queue Management",
    "Doctor Delay Detection",
    "Appointment Reminder System",
    "Smart Appointment Rescheduling",
    "Reports and Data Export",
    "User Management"
    ],

    "RECEPTIONIST": [
        "Dashboard",
        "Appointment Details",
        "AI Waiting Time Prediction",
        "Live Queue Management",
        "Appointment Reminder System",
        "Smart Appointment Rescheduling"
    ],

    "DOCTOR": [
        "Dashboard",
        "Appointment Details",
        "Live Queue Management",
        "Doctor Delay Detection"
    ],

    "IT_SUPPORT": [
        "Dashboard"
    ]
}

# Get permitted pages for logged-in user

user_role = logged_in_user["role"]

allowed_pages = role_permissions.get(user_role, [])

st.sidebar.subheader("Navigation")

page = st.sidebar.radio(
    "Select Module",
    allowed_pages,
    key="main_navigation"
)

# Logout

if st.sidebar.button("Logout"):
    st.session_state.clear()
    st.rerun()


# ============================================================
# 12. DASHBOARD
# ============================================================

if page == "Dashboard":
    st.subheader("📊 OPD Overview")

    try:
        summary = get_opd_summary()

        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Patients", summary["total_patients"])
        col2.metric("Total Doctors", summary["total_doctors"])
        col3.metric("Total Departments", summary["total_departments"])
        col4.metric("Today's Appointments", summary["today_appointments"])

        col5, col6, col7, col8 = st.columns(4)
        col5.metric("Booked Appointments", summary["booked_appointments"])
        col6.metric("Completed Consultations", summary["completed_consultations"])
        col7.metric("Waiting Patients", summary["waiting_patients"])
        col8.metric("In Consultation", summary["patients_in_consultation"])

        st.divider()

        # Department analytics
        st.subheader("🏥 Department-wise Appointments")
        department_df = get_department_analytics()

        if not department_df.empty:
            st.bar_chart(
                department_df.set_index("department_name")["total_appointments"]
            )
            st.dataframe(department_df, use_container_width=True, hide_index=True)
        else:
            st.info("No department analytics available.")

        st.divider()

        # Doctor analytics
        st.subheader("👨‍⚕️ Doctor-wise Appointments")
        doctor_df = get_doctor_analytics()

        if not doctor_df.empty:
            st.bar_chart(
                doctor_df.set_index("doctor_name")["total_appointments"]
            )
            st.dataframe(doctor_df, use_container_width=True, hide_index=True)
        else:
            st.info("No doctor analytics available.")

        st.divider()

        # Queue analytics
        st.subheader("🚦 OPD Queue Status Analytics")
        queue_df = get_queue_analytics()

        if not queue_df.empty:
            queue_col1, queue_col2, queue_col3, queue_col4 = st.columns(4)

            status_counts = dict(
                zip(queue_df["queue_status"], queue_df["total_patients"])
            )

            queue_col1.metric("Not Arrived", int(status_counts.get("NOT_ARRIVED", 0)))
            queue_col2.metric("Waiting", int(status_counts.get("WAITING", 0)))
            queue_col3.metric("In Progress", int(status_counts.get("IN_PROGRESS", 0)))
            queue_col4.metric("Completed", int(status_counts.get("COMPLETED", 0)))

            st.bar_chart(
                queue_df.set_index("queue_status")["total_patients"]
            )
            st.dataframe(queue_df, use_container_width=True, hide_index=True)
        else:
            st.info("No queue records available.")

        st.divider()

        # Waiting time analytics
        st.subheader("⏱️ Patient Waiting Time Analytics")
        waiting_df = get_waiting_time_analytics()

        if not waiting_df.empty:
            total_waiting_patients = waiting_df["total_patients"].sum()

            if total_waiting_patients > 0:
                avg_wait = (
                    waiting_df["average_waiting_time"] *
                    waiting_df["total_patients"]
                ).sum() / total_waiting_patients
            else:
                avg_wait = 0

            max_wait = waiting_df["maximum_waiting_time"].max()
            min_wait = waiting_df["minimum_waiting_time"].min()

            wait_col1, wait_col2, wait_col3 = st.columns(3)
            wait_col1.metric("Average Waiting Time", f"{avg_wait:.1f} min")
            wait_col2.metric("Maximum Waiting Time", f"{max_wait:.0f} min")
            wait_col3.metric("Minimum Waiting Time", f"{min_wait:.0f} min")

            st.write("### Doctor-wise Average Waiting Time")
            st.bar_chart(
                waiting_df.set_index("doctor_name")["average_waiting_time"]
            )

            st.write("### Detailed Waiting Time Report")
            st.dataframe(waiting_df, use_container_width=True, hide_index=True)
        else:
            st.info("No completed waiting-time records are available yet.")

        st.divider()

        # Patient demographics
        st.subheader("👥 Patient Demographics Analytics")
        patient_df = get_patient_analytics()

        if not patient_df.empty:
            total_patients = patient_df["total_patients"].sum()

            if total_patients > 0:
                avg_age = (
                    patient_df["average_age"] * patient_df["total_patients"]
                ).sum() / total_patients
            else:
                avg_age = 0

            patient_col1, patient_col2 = st.columns(2)
            patient_col1.metric("Total Patients", int(total_patients))
            patient_col2.metric("Average Patient Age", f"{avg_age:.1f} years")

            st.write("### Gender-wise Patient Distribution")
            gender_df = patient_df[["gender", "total_patients"]].set_index("gender")
            st.bar_chart(gender_df)

            st.write("### Age-wise Patient Distribution")
            age_data = {
                "Age Group": ["Below 18", "18–35", "36–60", "Above 60"],
                "Total Patients": [
                    int(patient_df["below_18"].sum()),
                    int(patient_df["age_18_35"].sum()),
                    int(patient_df["age_36_60"].sum()),
                    int(patient_df["above_60"].sum())
                ]
            }
            age_df = pd.DataFrame(age_data)
            st.bar_chart(age_df.set_index("Age Group"))

            st.write("### Detailed Patient Report")
            st.dataframe(patient_df, use_container_width=True, hide_index=True)
        else:
            st.info("No patient records available.")

        st.divider()

        # Recent appointments
        st.subheader("📋 Recent Appointments")
        appointments = get_appointments()

        if not appointments.empty:
            st.dataframe(
                appointments.head(20),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No appointment records available.")

    except Exception as e:
        st.error(f"Dashboard error: {e}")



# ============================================================
# 13. APPOINTMENT DETAILS
# ============================================================

elif page == "Appointment Details":

    st.subheader("📋 Patient Appointment Records")

    try:

        # Fetch appointments based on logged-in user's role
        if logged_in_user["role"] == "DOCTOR":

            appointments = get_appointments(
                doctor_id=logged_in_user["doctor_id"]
            )

            st.caption(
                "Showing appointments assigned to your doctor account."
            )

        else:

            appointments = get_appointments()

        # Display appointment records
        if appointments.empty:

            st.info("No appointment records available.")

        else:

            st.dataframe(
                appointments,
                use_container_width=True,
                hide_index=True
            )

    except Exception as e:

        st.error(f"Unable to load appointments: {e}")



# ============================================================
# 14. AI WAITING TIME PREDICTION
# ============================================================

elif page == "AI Waiting Time Prediction":

    st.subheader("🤖 AI Patient Waiting Time Predictor")

    st.write(
        "Select an appointment to automatically estimate "
        "the patient's waiting time using AI."
    )

    if model is None:

        st.error(f"Unable to load AI model: {model_error}")

    elif training_data.empty:

        st.error(f"Unable to load training data: {data_error}")

    else:

        try:

            # 1. LOAD APPOINTMENTS FROM DATABASE
            appointments = get_appointments()

            if appointments.empty:

                st.info("No appointments found.")

            else:

                # 2. EXCLUDE COMPLETED, CANCELLED AND
                # IN-PROGRESS APPOINTMENTS
                active_appointments = appointments[
                    ~appointments["appointment_status"]
                    .astype(str)
                    .str.upper()
                    .isin(["COMPLETED", "CANCELLED"])
                    &
                    ~appointments["queue_status"]
                    .fillna("")
                    .astype(str)
                    .str.upper()
                    .eq("IN_PROGRESS")
                ].copy()

                if active_appointments.empty:

                    st.info(
                        "No active appointments available for prediction."
                    )

                else:

                    # 3. FORMAT APPOINTMENT DROPDOWN
                    def format_appointment(appointment_id):

                        row = active_appointments[
                            active_appointments["appointment_id"]
                            == appointment_id
                        ].iloc[0]

                        appointment_date = pd.to_datetime(
                            row["appointment_date"]
                        ).strftime("%d %b %Y")

                        time_text = str(
                            row["appointment_time"]
                        ).split()[-1]

                        formatted_time = datetime.strptime(
                            time_text,
                            "%H:%M:%S"
                        ).strftime("%I:%M %p")

                        return (
                            f"#{appointment_id} | "
                            f"{row['patient_name']} | "
                            f"{row['doctor_name']} | "
                            f"{appointment_date} | "
                            f"{formatted_time}"
                        )

                    # 4. APPOINTMENT SELECTION FORM
                    with st.form("ai_prediction_form"):

                        selected_appointment_id = st.selectbox(
                            "Select Appointment",

                            options=active_appointments[
                                "appointment_id"
                            ].tolist(),

                            format_func=format_appointment
                        )

                        submitted = st.form_submit_button(
                            "Predict Waiting Time",
                            use_container_width=True
                        )

                    # 5. GENERATE AI PREDICTION
                    if submitted:

                        with st.spinner(
                            "Calculating predicted waiting time..."
                        ):

                            prediction_inputs = get_prediction_inputs(
                                selected_appointment_id
                            )

                            new_patient = pd.DataFrame([
                                prediction_inputs
                            ])

                            waiting_time = predict_waiting_time(
                                model,
                                new_patient
                            )

                        # 6. DISPLAY APPOINTMENT DETAILS
                        selected_row = active_appointments[
                            active_appointments["appointment_id"]
                            == selected_appointment_id
                        ].iloc[0]

                        st.success(
                            "Waiting Time Prediction Completed!"
                        )

                        col1, col2 = st.columns(2)

                        with col1:

                            st.metric(
                                "Estimated Patient Waiting Time",
                                f"{waiting_time} minutes"
                            )

                        with col2:

                            st.metric(
                                "Patients Ahead",
                                prediction_inputs["patients_ahead"]
                            )

                        st.write("### Appointment Details")

                        st.write(
                            f"**Patient:** "
                            f"{selected_row['patient_name']}"
                        )

                        st.write(
                            f"**Doctor:** "
                            f"{selected_row['doctor_name']}"
                        )

                        st.write(
                            f"**Department:** "
                            f"{prediction_inputs['department']}"
                        )

                        st.write(
                            f"**Appointment ID:** "
                            f"{selected_appointment_id}"
                        )

                        # 7. DISPLAY AI INPUT FEATURES
                        st.write("### AI Prediction Inputs")

                        st.dataframe(
                            new_patient,
                            use_container_width=True,
                            hide_index=True
                        )

                        st.info(
                            "This is an AI-generated estimate, "
                            "not a guaranteed consultation time."
                        )

        except Exception as e:

            st.error(f"Prediction error: {e}")


# ============================================================
# 15. LIVE QUEUE MANAGEMENT
# ============================================================

elif page == "Live Queue Management":

    st.subheader("🏥 Live OPD Queue Management")

    try:

        # Identify logged-in doctor's ID
        current_doctor_id = None

        if logged_in_user["role"] == "DOCTOR":
            current_doctor_id = logged_in_user["doctor_id"]

            st.caption(
                "Showing queue patients assigned to your doctor account."
            )

        # Fetch queue based on user role
        queue_df = get_live_queue(
            doctor_id=current_doctor_id
        )

        if queue_df.empty:

            st.info("No patients found in the queue.")

        else:

            # ==========================================
            # QUEUE STATISTICS
            # ==========================================

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Not Arrived",
                int((queue_df["queue_status"] == "NOT_ARRIVED").sum())
            )

            col2.metric(
                "Waiting",
                int((queue_df["queue_status"] == "WAITING").sum())
            )

            col3.metric(
                "In Progress",
                int((queue_df["queue_status"] == "IN_PROGRESS").sum())
            )

            col4, col5 = st.columns(2)

            col4.metric(
                "Completed",
                int((queue_df["queue_status"] == "COMPLETED").sum())
            )

            col5.metric(
                "Total Patients",
                len(queue_df)
            )

            # ==========================================
            # PATIENT QUEUE
            # ==========================================

            st.divider()

            st.subheader("Patient Queue")

            st.dataframe(
                queue_df,
                use_container_width=True,
                hide_index=True
            )

            # ==========================================
            # UPDATE PATIENT STATUS
            # ==========================================

            st.divider()

            st.subheader("Update Patient Status")

            selected_id = st.selectbox(
                "Select Queue ID",
                queue_df["queue_id"].tolist()
            )

            patient = queue_df[
                queue_df["queue_id"] == selected_id
            ].iloc[0]

            st.write("**Patient:**", patient["patient_name"])
            st.write("**Doctor:**", patient["doctor_name"])
            st.write("**Token Number:**", patient["token_number"])
            st.write("**Current Status:**", patient["queue_status"])

            appointment_id = int(patient["appointment_id"])

            # ==========================================
            # CHECK IN PATIENT
            # ==========================================

            if patient["queue_status"] == "NOT_ARRIVED":

                if st.button(
                    "✅ Check In Patient",
                    use_container_width=True
                ):

                    try:

                        update_patient_status(
                            appointment_id,
                            "CHECK_IN",
                            doctor_id=current_doctor_id
                        )

                        get_appointments.clear()

                        st.success(
                            "Patient checked in successfully!"
                        )

                        st.rerun()

                    except Exception as e:

                        st.error(
                            f"Unable to check in patient: {e}"
                        )

            # ==========================================
            # START CONSULTATION
            # ==========================================

            elif patient["queue_status"] == "WAITING":

                if st.button(
                    "▶️ Start Consultation",
                    use_container_width=True
                ):

                    try:

                        update_patient_status(
                            appointment_id,
                            "START",
                            doctor_id=current_doctor_id
                        )

                        get_appointments.clear()

                        st.success(
                            "Consultation started successfully!"
                        )

                        st.rerun()

                    except Exception as e:

                        st.error(
                            f"Unable to start consultation: {e}"
                        )

            # ==========================================
            # COMPLETE CONSULTATION
            # ==========================================

            elif patient["queue_status"] == "IN_PROGRESS":

                if st.button(
                    "✅ Complete Consultation",
                    use_container_width=True
                ):

                    try:

                        update_patient_status(
                            appointment_id,
                            "COMPLETE",
                            doctor_id=current_doctor_id
                        )

                        get_appointments.clear()

                        st.success(
                            "Consultation completed successfully!"
                        )

                        st.rerun()

                    except Exception as e:

                        st.error(
                            f"Unable to complete consultation: {e}"
                        )

            # ==========================================
            # COMPLETED STATUS
            # ==========================================

            elif patient["queue_status"] == "COMPLETED":

                st.success(
                    "This patient's consultation is already completed."
                )

            else:

                st.warning(
                    "No action is available for this patient status."
                )

    except Exception as e:

        st.error(
            f"Unable to load Live Queue Management: {e}"
        )


# ============================================================
# END OF LIVE QUEUE MANAGEMENT
# ============================================================


# ============================================================
# 16. DOCTOR DELAY DETECTION
# ============================================================

elif page == "Doctor Delay Detection":

    st.subheader("⏱️ Doctor Delay Detection")

    st.write(
        "Monitor appointment delays, consultation start times, "
        "and patient waiting durations."
    )

    if logged_in_user["role"] == "DOCTOR":
        current_doctor_id = logged_in_user["doctor_id"]
        st.caption(
            "Showing delay information for your assigned appointments."
        )
    else:
        current_doctor_id = None

    if st.button("🔄 Refresh Delay Information"):
        st.rerun()

    try:

        delay_df = get_doctor_delay_data(
            doctor_id=current_doctor_id
        )

        if delay_df.empty:

            st.info(
                "No appointments are scheduled for today."
            )

        else:

            # ------------------------------------------------
            # PREPARE DATA
            # ------------------------------------------------

            delay_df["start_delay_minutes"] = pd.to_numeric(
                delay_df["start_delay_minutes"],
                errors="coerce"
            )

            delay_df["waiting_minutes"] = pd.to_numeric(
                delay_df["waiting_minutes"],
                errors="coerce"
            )

            started = delay_df[
                delay_df["consultation_start"].notna()
            ].copy()

            waiting = delay_df[
                delay_df["queue_status"] == "WAITING"
            ].copy()

            # ------------------------------------------------
            # DELAY CLASSIFICATION
            # ------------------------------------------------

            def get_delay_status(minutes):

                if pd.isna(minutes) or minutes <= 10:
                    return "On Time"

                elif minutes <= 20:
                    return "Minor Delay"

                else:
                    return "Significant Delay"

            delay_df["delay_status"] = (
                delay_df["start_delay_minutes"]
                .apply(get_delay_status)
            )

            # ------------------------------------------------
            # TODAY'S OPD OVERVIEW
            # ------------------------------------------------

            st.subheader("📊 Today's OPD Delay Overview")

            total_appointments = len(delay_df)
            consultations_started = len(started)
            waiting_patients = len(waiting)

            average_start_delay = (
                started["start_delay_minutes"].mean()
                if not started.empty else 0
            )

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Today's Appointments",
                total_appointments
            )

            col2.metric(
                "Consultations Started",
                consultations_started
            )

            col3.metric(
                "Patients Waiting",
                waiting_patients
            )

            col4.metric(
                "Average Start Delay",
                f"{average_start_delay:.1f} min"
            )

            st.divider()

            # ------------------------------------------------
            # DOCTOR-WISE PERFORMANCE
            # ------------------------------------------------

            if logged_in_user["role"] != "DOCTOR":

                st.subheader("👨‍⚕️ Doctor-wise Performance")

                doctor_summary = delay_df.groupby(
                    "doctor_name"
                ).agg(
                    total_appointments=("appointment_id", "count"),

                    consultations_started=(
                        "consultation_start",
                        lambda values: values.notna().sum()
                    ),

                    average_start_delay_minutes=(
                        "start_delay_minutes",
                        "mean"
                    ),

                    waiting_patients=(
                        "queue_status",
                        lambda values: (values == "WAITING").sum()
                    )

                ).reset_index()

                doctor_summary[
                    "average_start_delay_minutes"
                ] = doctor_summary[
                    "average_start_delay_minutes"
                ].round(2)

                st.dataframe(
                    doctor_summary,
                    use_container_width=True,
                    hide_index=True
                )

                st.divider()

            # ------------------------------------------------
            # CONSULTATION START-TIME ALERTS
            # ------------------------------------------------

            st.subheader("🚨 Consultation Start-Time Alerts")

            delayed_started = started[
                started["start_delay_minutes"] > 10
            ].copy()

            if not delayed_started.empty:

                st.warning(
                    f"{len(delayed_started)} consultation(s) "
                    "started more than 10 minutes after "
                    "their scheduled time."
                )

                delayed_started["delay_status"] = (
                    delayed_started["start_delay_minutes"]
                    .apply(get_delay_status)
                )

                st.dataframe(
                    delayed_started[[
                        "appointment_id",
                        "patient_name",
                        "doctor_name",
                        "appointment_time",
                        "consultation_start",
                        "start_delay_minutes",
                        "delay_status"
                    ]],
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.success(
                    "No consultation start delays above "
                    "10 minutes were recorded."
                )

            st.caption(
                "Delay is calculated from scheduled appointment time "
                "to actual consultation start time. It does not "
                "automatically establish the cause of the delay."
            )

            st.divider()

            # ------------------------------------------------
            # WAITING PATIENT MONITORING
            # ------------------------------------------------

            st.subheader("⏳ Waiting Patient Monitoring")

            if not waiting.empty:

                waiting["waiting_minutes"] = (
                    waiting["waiting_minutes"].fillna(0)
                )

                waiting["waiting_status"] = (
                    waiting["waiting_minutes"]
                    .apply(get_delay_status)
                )

                st.dataframe(
                    waiting[[
                        "appointment_id",
                        "patient_name",
                        "doctor_name",
                        "appointment_time",
                        "check_in_time",
                        "waiting_minutes",
                        "waiting_status",
                        "queue_status"
                    ]],
                    use_container_width=True,
                    hide_index=True
                )

                long_waiting = waiting[
                    waiting["waiting_minutes"] > 10
                ]

                if not long_waiting.empty:

                    st.warning(
                        f"{len(long_waiting)} patient(s) "
                        "have been waiting for more than "
                        "10 minutes."
                    )

                else:

                    st.success(
                        "No checked-in patient has waited "
                        "more than 10 minutes."
                    )

            else:

                st.info(
                    "There are currently no patients waiting."
                )

            st.divider()

            # ------------------------------------------------
            # COMPLETE APPOINTMENT DELAY REPORT
            # ------------------------------------------------

            st.subheader("📋 Complete Appointment Delay Report")

            st.dataframe(
                delay_df[[
                    "appointment_id",
                    "patient_name",
                    "doctor_name",
                    "appointment_date",
                    "appointment_time",
                    "queue_status",
                    "check_in_time",
                    "consultation_start",
                    "start_delay_minutes",
                    "delay_status",
                    "waiting_minutes"
                ]],
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Click Refresh Delay Information to retrieve "
                "the latest recorded information."
            )

    except Exception as e:

        st.error(
            f"Unable to load Doctor Delay Detection: {e}"
        )

# ============================================================
# 17. APPOINTMENT REMINDER SYSTEM
# ============================================================

elif page == "Appointment Reminder System":
    st.subheader("📩 Appointment Reminder System")
    st.write(
        "Generate reminder records for patients whose appointments "
        "are scheduled within the next 30 minutes."
    )

    st.info(
        "This prototype records reminders in MySQL. It does not send "
        "an actual SMS, WhatsApp message, or email."
    )

    st.divider()
    st.subheader("🔔 Generate Appointment Reminders")

    if st.button("Generate Reminders", use_container_width=True):
        try:
            created_count = generate_appointment_reminders()
            st.success(
                f"Reminder generation completed. "
                f"New reminders created: {created_count}"
            )
            st.rerun()
        except Exception as e:
            st.error(f"Unable to generate reminders: {e}")

    st.divider()
    st.subheader("📋 Reminder Records")

    try:
        reminder_df = get_appointment_reminders()

        if reminder_df.empty:
            st.info(
                "No reminders found. Click Generate Reminders to check "
                "for upcoming appointments."
            )

        else:
            total_reminders = len(reminder_df)
            pending_count = int(
                (reminder_df["reminder_status"] == "PENDING").sum()
            )
            sent_count = int(
                (reminder_df["reminder_status"] == "SENT").sum()
            )

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Reminders", total_reminders)
            col2.metric("Pending Reminders", pending_count)
            col3.metric("Sent Reminders", sent_count)

            st.divider()
            st.subheader("All Appointment Reminders")
            st.dataframe(
                reminder_df,
                use_container_width=True,
                hide_index=True
            )

            st.divider()
            st.subheader("⏳ Pending Reminders")

            pending_df = reminder_df[
                reminder_df["reminder_status"] == "PENDING"
            ]

            if pending_df.empty:
                st.success("There are no pending reminders.")
            else:
                for _, reminder in pending_df.iterrows():
                    with st.expander(
                        f"Appointment ID: {reminder['appointment_id']} - "
                        f"{reminder['patient_name']}"
                    ):
                        st.write("**Patient:**", reminder["patient_name"])
                        st.write("**Doctor:**", reminder["doctor_name"])
                        st.write(
                            "**Appointment Date:**",
                            reminder["appointment_date"]
                        )
                        st.write(
                            "**Appointment Time:**",
                            reminder["appointment_time"]
                        )
                        st.info(reminder["reminder_message"])

            st.divider()
            st.subheader("✅ Update Reminder Status")

            if not pending_df.empty:
                selected_reminder = st.selectbox(
                    "Select Pending Reminder",
                    pending_df["reminder_id"].tolist()
                )

                if st.button(
                    "Mark Reminder as Sent",
                    use_container_width=True
                ):
                    try:
                        updated = mark_reminder_as_sent(
                            int(selected_reminder)
                        )

                        if updated > 0:
                            st.success(
                                "Reminder marked as SENT successfully!"
                            )
                            st.rerun()
                        else:
                            st.warning(
                                "Reminder was already sent or could not "
                                "be updated."
                            )
                    except Exception as e:
                        st.error(f"Unable to update reminder: {e}")

    except Exception as e:
        st.error(f"Unable to load Appointment Reminders: {e}")


# ============================================================
# 18. SMART APPOINTMENT RESCHEDULING
# ============================================================

elif page == "Smart Appointment Rescheduling":
    st.subheader("📅 Smart Appointment Rescheduling")
    st.write(
        "Identify patients affected by recorded doctor schedule delays "
        "and generate alternative appointment slots."
    )

    st.info(
        "Alternative slots are suggestions for administrator review. "
        "The appointment is changed only after the suggestion is accepted."
    )

    st.divider()
    st.subheader("1. Affected Patients")

    try:
        affected_df = get_affected_appointments()

        if affected_df.empty:
            st.info(
                "No future patients are currently eligible for "
                "rescheduling suggestions."
            )

        else:
            st.dataframe(
                affected_df[[
                    "appointment_id",
                    "patient_name",
                    "doctor_name",
                    "appointment_date",
                    "appointment_time",
                    "queue_status"
                ]],
                use_container_width=True,
                hide_index=True
            )

            st.divider()
            st.subheader("2. Generate Rescheduling Suggestions")

            if st.button(
                "Generate Alternative Slots",
                use_container_width=True
            ):
                suggestions_created = 0
                no_slot_count = 0

                for _, patient in affected_df.iterrows():
                    doctor_id = int(patient["doctor_id"])
                    appointment_id = int(patient["appointment_id"])

                    delay = get_doctor_delay_minutes(doctor_id)

                    if delay <= 10:
                        continue

                    appointment_date = pd.to_datetime(
                        patient["appointment_date"]
                    ).date()

                    # MySQL TIME values can be returned by pandas as
                    # datetime.time, timedelta, or text. Handle all three.
                    appointment_time_value = patient["appointment_time"]

                    if isinstance(appointment_time_value, time):
                        appointment_clock = appointment_time_value
                    elif isinstance(appointment_time_value, timedelta):
                        total_seconds = int(
                            appointment_time_value.total_seconds()
                        )
                        appointment_clock = (
                            datetime.min + timedelta(seconds=total_seconds)
                        ).time()
                    else:
                        appointment_clock = pd.to_datetime(
                            str(appointment_time_value)
                        ).time()

                    original_datetime = datetime.combine(
                        appointment_date,
                        appointment_clock
                    )

                    suggested_datetime = find_available_reschedule_slot(
                        doctor_id,
                        appointment_id,
                        original_datetime,
                        delay
                    )

                    if suggested_datetime is None:
                        no_slot_count += 1
                        continue

                    reason = (
                        "Doctor's average recorded schedule deviation "
                        f"is {delay} minutes."
                    )

                    result = save_rescheduling_suggestion(
                        appointment_id,
                        original_datetime,
                        suggested_datetime,
                        reason
                    )

                    if result is not None:
                        suggestions_created += 1

                st.success(
                    f"Rescheduling suggestions created: "
                    f"{suggestions_created}"
                )

                if no_slot_count:
                    st.warning(
                        f"No available alternative slot was found for "
                        f"{no_slot_count} affected appointment(s)."
                    )

                st.rerun()

    except Exception as e:
        st.error(f"Unable to generate rescheduling suggestions: {e}")

    st.divider()
    st.subheader("3. Pending Rescheduling Suggestions")

    try:
        suggestions_df = get_pending_rescheduling_suggestions()

        if suggestions_df.empty:
            st.info("No pending rescheduling suggestions.")

        else:
            st.dataframe(
                suggestions_df,
                use_container_width=True,
                hide_index=True
            )

            st.divider()
            st.subheader("4. Administrator Decision")

            selected_id = st.selectbox(
                "Select a suggestion",
                options=suggestions_df["suggestion_id"].tolist()
            )

            selected_row = suggestions_df[
                suggestions_df["suggestion_id"] == selected_id
            ].iloc[0]

            st.write("**Patient:**", selected_row["patient_name"])
            st.write("**Doctor:**", selected_row["doctor_name"])
            st.write(
                "**Original appointment:**",
                selected_row["original_appointment_datetime"]
            )
            st.write(
                "**Suggested appointment:**",
                selected_row["suggested_appointment_datetime"]
            )
            st.write(
                "**Reason:**",
                selected_row["rescheduling_reason"]
            )

            col1, col2 = st.columns(2)

            with col1:
                if st.button(
                    "Accept Suggestion",
                    type="primary",
                    use_container_width=True
                ):
                    try:
                        result = respond_to_rescheduling_suggestion(
                            int(selected_id),
                            "ACCEPT"
                        )

                        if "successfully" in result:
                            st.success(result)
                            get_appointments.clear()
                        else:
                            st.warning(result)

                        st.rerun()

                    except Exception as e:
                        st.error(f"Unable to accept suggestion: {e}")

            with col2:
                if st.button(
                    "Reject Suggestion",
                    use_container_width=True
                ):
                    try:
                        result = respond_to_rescheduling_suggestion(
                            int(selected_id),
                            "REJECT"
                        )

                        if "successfully" in result:
                            st.success(result)
                        else:
                            st.warning(result)

                        st.rerun()

                    except Exception as e:
                        st.error(f"Unable to reject suggestion: {e}")

    except Exception as e:
        st.error(f"Unable to load pending suggestions: {e}")


# ============================================================
# 19 Reports and Data Export
# ============================================================

elif page == "Reports and Data Export":

    st.title("📊 Reports and Data Export")

    st.write(
        "Generate and download OPD management reports "
        "for selected date ranges."
    )

    # DATE RANGE FILTER

    col1, col2 = st.columns(2)

    with col1:
        start_date = st.date_input(
            "Start Date",
            value=datetime.today().date(),
            key="report_start_date"
        )

    with col2:
        end_date = st.date_input(
            "End Date",
            value=datetime.today().date(),
            key="report_end_date"
        )

    if start_date > end_date:

        st.error("Start date cannot be after end date.")

    else:

        # CREATE REPORT TABS

        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📅 Appointments",
            "⏱️ Waiting Time",
            "👨‍⚕️ Doctor Performance",
            "📊 Daily Summary",
            "🏥 Analytics"
        ])

        # ==================================================
        # TAB 1: APPOINTMENT REPORT
        # ==================================================

        with tab1:

            st.subheader("📅 Appointment Report")

            report_df = get_appointment_report(
                start_date,
                end_date
            )

            st.metric(
                "Total Appointments",
                len(report_df)
            )

            if report_df.empty:

                st.info(
                    "No appointments found for the selected dates."
                )

            else:

                st.dataframe(
                    report_df,
                    use_container_width=True
                )

                csv_data = report_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    label="📥 Download Appointment Report (CSV)",
                    data=csv_data,
                    file_name="appointment_report.csv",
                    mime="text/csv"
                )

        # ==================================================
        # TAB 2: PATIENT WAITING-TIME REPORT
        # ==================================================

        with tab2:

            st.subheader("⏱️ Patient Waiting-Time Report")

            waiting_df = get_waiting_time_report(
                start_date,
                end_date
            )

            if waiting_df.empty:

                st.info(
                    "No waiting-time records found for the selected dates."
                )

            else:

                st.metric(
                    "Total Patients",
                    len(waiting_df)
                )

                completed_waiting = waiting_df[
                    waiting_df["waiting_time_minutes"].notna()
                ]

                if not completed_waiting.empty:

                    average_waiting = completed_waiting[
                        "waiting_time_minutes"
                    ].mean()

                    st.metric(
                        "Average Patient Waiting Time",
                        f"{average_waiting:.2f} minutes"
                    )

                st.dataframe(
                    waiting_df,
                    use_container_width=True
                )

                waiting_csv = waiting_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    label="📥 Download Waiting-Time Report (CSV)",
                    data=waiting_csv,
                    file_name="patient_waiting_time_report.csv",
                    mime="text/csv"
                )

        # ==================================================
        # TAB 3: DOCTOR PERFORMANCE REPORT
        # ==================================================

        with tab3:

            st.subheader("👨‍⚕️ Doctor Performance Report")

            doctor_df = get_doctor_performance_report(
                start_date,
                end_date
            )

            if doctor_df.empty:

                st.info(
                    "No doctor performance records found."
                )

            else:

                st.dataframe(
                    doctor_df,
                    use_container_width=True
                )

                doctor_csv = doctor_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    label="📥 Download Doctor Performance Report (CSV)",
                    data=doctor_csv,
                    file_name="doctor_performance_report.csv",
                    mime="text/csv"
                )

        # ==================================================
        # TAB 4: DAILY OPD SUMMARY
        # ==================================================

        with tab4:

            st.subheader("📊 Daily OPD Summary Report")

            report_date = st.date_input(
                "Select Report Date",
                value=datetime.today().date(),
                key="daily_opd_report_date"
            )

            daily_df = get_daily_opd_summary(
                report_date
            )

            if not daily_df.empty:

                summary = daily_df.iloc[0]

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Total Appointments",
                    int(summary["total_appointments"] or 0)
                )

                col2.metric(
                    "Booked Appointments",
                    int(summary["booked_appointments"] or 0)
                )

                col3.metric(
                    "Completed Consultations",
                    int(summary["completed_consultations"] or 0)
                )

                col4, col5, col6 = st.columns(3)

                col4.metric(
                    "Waiting Patients",
                    int(summary["waiting_patients"] or 0)
                )

                col5.metric(
                    "In Consultation",
                    int(summary["patients_in_consultation"] or 0)
                )

                average_wait = summary["average_waiting_time"]

                col6.metric(
                    "Average Waiting Time",
                    f"{average_wait:.2f} min"
                    if pd.notna(average_wait)
                    else "N/A"
                )

                st.divider()

                st.write("Daily Summary Details")

                st.dataframe(
                    daily_df,
                    use_container_width=True
                )

                daily_csv = daily_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    label="📥 Download Daily OPD Summary (CSV)",
                    data=daily_csv,
                    file_name="daily_opd_summary.csv",
                    mime="text/csv"
                )

        # ==================================================
        # TAB 5: DEPARTMENT ANALYTICS
        # ==================================================

        with tab5:

            st.subheader(
                "🏥 Department-wise Appointment Distribution"
            )

            department_df = get_department_appointment_report(
                start_date,
                end_date
            )

            if department_df.empty:

                st.info("No department data available.")

            else:

                fig = px.bar(
                    department_df,
                    x="department_name",
                    y="total_appointments",
                    title="Appointments by Department",
                    text="total_appointments",
                    labels={
                        "department_name": "Department",
                        "total_appointments": "Total Appointments"
                    }
                )

                fig.update_layout(
                    xaxis_title="Department",
                    yaxis_title="Number of Appointments",
                    xaxis_tickangle=-30
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                department_csv = department_df.to_csv(
                    index=False
                ).encode("utf-8")

                st.download_button(
                    label="📥 Download Department Analytics (CSV)",
                    data=department_csv,
                    file_name="department_appointment_report.csv",
                    mime="text/csv"
                )
                

# ==================================================
# USER MANAGEMENT
# ==================================================

elif page == "User Management":

    st.title("👥 User Management")

    st.write(
        "Create and manage Smart OPD Manager user accounts."
    )

    st.subheader("Create New User")

    with st.form("create_user_form"):

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password"
        )

        role = st.selectbox(
            "Select User Role",
            [
                "RECEPTIONIST",
                "DOCTOR",
                "IT_SUPPORT"
            ]
        )

        doctor_id = None

        # Show doctor dropdown only when creating a DOCTOR account
        if role == "DOCTOR":

            doctors = get_doctors()

            if doctors:

                doctor_options = {
                    f"{doctor['doctor_code']} - {doctor['doctor_name']}":
                    doctor["doctor_id"]
                    for doctor in doctors
                }

                selected_doctor = st.selectbox(
                    "Select Doctor",
                    options=list(doctor_options.keys())
                )

                doctor_id = doctor_options[selected_doctor]

            else:

                st.warning(
                    "No doctors found. Please add doctors first."
                )

        submit_user = st.form_submit_button(
            "Create User"
        )

        if submit_user:

            if not username or not password:
                st.warning(
                    "Please fill in all required fields."
                )

            elif password != confirm_password:
                st.error("Passwords do not match.")

            elif role == "DOCTOR" and doctor_id is None:
                st.error("Please select a doctor.")

            else:

                success, message = create_user(
                    username,
                    password,
                    role,
                    doctor_id
                )

                if success:
                    st.success(message)

                else:
                    st.error(message)


# ============================================================
# END OF APPLICATION
# ============================================================
