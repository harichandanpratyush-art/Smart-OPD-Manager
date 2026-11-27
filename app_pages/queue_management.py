
import streamlit as st

from services.queue_service import (
    get_live_queue,
    update_patient_status
)

from services.appointment_service import get_appointments


# ============================================================
# LIVE QUEUE MANAGEMENT
# ============================================================

def render_live_queue(logged_in_user):

    st.subheader("🏥 Live OPD Queue Management")

    try:

        # ----------------------------------------------------
        # 1. IDENTIFY LOGGED-IN DOCTOR
        # ----------------------------------------------------

        current_doctor_id = None

        if logged_in_user["role"] == "DOCTOR":

            current_doctor_id = logged_in_user["doctor_id"]

            st.caption(
                "Showing queue patients assigned to your doctor account."
            )

        # ----------------------------------------------------
        # 2. FETCH LIVE QUEUE
        # ----------------------------------------------------

        queue_df = get_live_queue(
            doctor_id=current_doctor_id
        )

        if queue_df.empty:

            st.info("No patients found in the queue.")

        else:

            # ------------------------------------------------
            # 3. QUEUE STATISTICS
            # ------------------------------------------------

            st.subheader("📊 Queue Statistics")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Not Arrived",
                int(
                    (queue_df["queue_status"] == "NOT_ARRIVED").sum()
                )
            )

            col2.metric(
                "Waiting",
                int(
                    (queue_df["queue_status"] == "WAITING").sum()
                )
            )

            col3.metric(
                "In Progress",
                int(
                    (queue_df["queue_status"] == "IN_PROGRESS").sum()
                )
            )

            col4, col5 = st.columns(2)

            col4.metric(
                "Completed",
                int(
                    (queue_df["queue_status"] == "COMPLETED").sum()
                )
            )

            col5.metric(
                "Total Patients",
                len(queue_df)
            )

            # ------------------------------------------------
            # 4. DISPLAY PATIENT QUEUE
            # ------------------------------------------------

            st.divider()

            st.subheader("📋 Patient Queue")

            st.dataframe(
                queue_df,
                use_container_width=True,
                hide_index=True
            )

            # ------------------------------------------------
            # 5. UPDATE PATIENT STATUS
            # ------------------------------------------------

            st.divider()

            st.subheader("🔄 Update Patient Status")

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

            # ------------------------------------------------
            # 6. CHECK IN PATIENT
            # ------------------------------------------------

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

            # ------------------------------------------------
            # 7. START CONSULTATION
            # ------------------------------------------------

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

            # ------------------------------------------------
            # 8. COMPLETE CONSULTATION
            # ------------------------------------------------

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

            # ------------------------------------------------
            # 9. COMPLETED PATIENT
            # ------------------------------------------------

            elif patient["queue_status"] == "COMPLETED":

                st.success(
                    "This patient's consultation is already completed."
                )

            # ------------------------------------------------
            # 10. OTHER STATUSES
            # ------------------------------------------------

            else:

                st.warning(
                    "No action is available for this patient status."
                )

    except Exception as e:

        st.error(
            f"Unable to load Live Queue Management: {e}"
        )
