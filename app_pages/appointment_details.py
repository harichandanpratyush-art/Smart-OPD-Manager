
import streamlit as st

from services.appointment_service import get_appointments


def render_appointment_details(logged_in_user):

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
