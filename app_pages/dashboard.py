
import streamlit as st
import pandas as pd

from services.analytics_service import (
    get_opd_summary,
    get_department_analytics,
    get_doctor_analytics,
    get_waiting_time_analytics,
    get_queue_analytics,
    get_patient_analytics
)

from services.appointment_service import get_appointments


def render_dashboard():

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
            st.dataframe(
                department_df,
                use_container_width=True,
                hide_index=True
            )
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
            st.dataframe(
                doctor_df,
                use_container_width=True,
                hide_index=True
            )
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
            st.dataframe(
                queue_df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No queue records available.")

        st.divider()

        # Waiting time analytics
        st.subheader("⏱️ Patient Waiting Time Analytics")
        waiting_df = get_waiting_time_analytics()

        if not waiting_df.empty:
            total_waiting_patients = waiting_df[
                "patients_with_waiting_time"
            ].sum()

            if total_waiting_patients > 0:
                avg_wait = (
                    waiting_df["average_waiting_time"]
                    * waiting_df["patients_with_waiting_time"]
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
            st.dataframe(
                waiting_df,
                use_container_width=True,
                hide_index=True
            )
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

            gender_df = patient_df[
                ["gender", "total_patients"]
            ].set_index("gender")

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
            st.dataframe(
                patient_df,
                use_container_width=True,
                hide_index=True
            )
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
