
import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import datetime

from services.appointment_service import (
    get_appointment_report
)

from services.reporting_service import (
    get_waiting_time_report,
    get_doctor_performance_report,
    get_daily_opd_summary,
    get_department_appointment_report
)


# ============================================================
# REPORTS AND DATA EXPORT
# ============================================================

def render_reports():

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
