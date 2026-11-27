
import streamlit as st
import pandas as pd

from services.doctor_delay_service import get_doctor_delay_data


# ============================================================
# DOCTOR DELAY DETECTION
# ============================================================

def render_doctor_delay(logged_in_user):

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

            # PREPARE DATA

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

            # DELAY CLASSIFICATION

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

            # TODAY'S OPD OVERVIEW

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

            # DOCTOR-WISE PERFORMANCE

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

            # CONSULTATION START-TIME ALERTS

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

            # WAITING PATIENT MONITORING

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

            # COMPLETE APPOINTMENT DELAY REPORT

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
