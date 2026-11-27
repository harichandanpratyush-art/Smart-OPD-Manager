
import streamlit as st
import pandas as pd

from datetime import datetime, timedelta, time

from services.rescheduling_service import (
    get_affected_appointments,
    get_pending_rescheduling_suggestions,
    respond_to_rescheduling_suggestion,
    find_available_reschedule_slot,
    save_rescheduling_suggestion
)

from services.doctor_delay_service import (
    get_doctor_delay_minutes
)

from services.appointment_service import (
    get_appointments
)


# ============================================================
# SMART APPOINTMENT RESCHEDULING
# ============================================================

def render_rescheduling(logged_in_user):

    user_role = logged_in_user.get("role")

    is_admin = user_role == "ADMIN"

    st.subheader("📅 Smart Appointment Rescheduling")

    st.write(
        "Identify patients affected by recorded doctor schedule delays "
        "and generate alternative appointment slots."
    )

    if is_admin:

        st.info(
            "Alternative slots are suggestions for administrator review. "
            "Appointments are changed only after administrator approval."
        )

    else:

        st.info(
            "You can generate and view rescheduling suggestions. "
            "Only administrators can accept or reject suggestions."
        )

    st.divider()

    # ========================================================
    # 1. AFFECTED PATIENTS
    # ========================================================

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

            # ====================================================
            # 2. GENERATE RESCHEDULING SUGGESTIONS
            # ====================================================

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

        st.error(
            f"Unable to generate rescheduling suggestions: {e}"
        )

    st.divider()

    # ========================================================
    # 3. PENDING RESCHEDULING SUGGESTIONS
    # ========================================================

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

            # ====================================================
            # 4. ADMINISTRATOR DECISION
            # ====================================================

            if is_admin:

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

                            st.error(
                                f"Unable to accept suggestion: {e}"
                            )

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

                            st.error(
                                f"Unable to reject suggestion: {e}"
                            )

            else:

                st.info(
                    "Pending suggestions are awaiting administrator "
                    "review. You cannot accept or reject them."
                )

    except Exception as e:

        st.error(
            f"Unable to load pending suggestions: {e}"
        )
