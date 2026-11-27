
import streamlit as st

from services.reminder_service import (
    generate_appointment_reminders,
    get_appointment_reminders,
    mark_reminder_as_sent
)


# ============================================================
# APPOINTMENT REMINDER SYSTEM
# ============================================================

def render_appointment_reminders():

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

                        st.write(
                            "**Patient:**",
                            reminder["patient_name"]
                        )

                        st.write(
                            "**Doctor:**",
                            reminder["doctor_name"]
                        )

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

                        st.error(
                            f"Unable to update reminder: {e}"
                        )

    except Exception as e:

        st.error(
            f"Unable to load Appointment Reminders: {e}"
        )
