
import streamlit as st

from services.auth_service import (
    create_user,
    get_doctors,
    get_password_requirements
)


def render_user_management():

    st.title("👥 User Management")

    st.write(
        "Create and manage Smart OPD Manager user accounts."
    )

    st.subheader("Create New User")

    # ========================================================
    # 1. USER DETAILS
    # ========================================================

    username = st.text_input("Username")

    password = st.text_input(
        "Password",
        type="password"
    )

    # ========================================================
    # 2. LIVE PASSWORD REQUIREMENT INDICATORS
    # ========================================================

    st.markdown("**Password Security Requirements**")

    requirements = get_password_requirements(password)

    for requirement, satisfied in requirements.items():

        if satisfied:
            st.markdown(f"✅ {requirement}")
        else:
            st.markdown(f"⬜ {requirement}")

    password_valid = all(requirements.values())

    # ========================================================
    # 3. CONFIRM PASSWORD
    # ========================================================

    confirm_password = st.text_input(
        "Confirm Password",
        type="password"
    )

    passwords_match = (
        bool(confirm_password)
        and password == confirm_password
    )

    if confirm_password:

        if passwords_match:
            st.success("Passwords match.")
        else:
            st.error("Passwords do not match.")

    # ========================================================
    # 4. SELECT USER ROLE
    # ========================================================

    role = st.selectbox(
        "Select User Role",
        [
            "RECEPTIONIST",
            "DOCTOR",
            "IT_SUPPORT"
        ]
    )

    doctor_id = None
    doctor_available = True

    # ========================================================
    # 5. SELECT DOCTOR
    # ========================================================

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

            doctor_available = False

    # ========================================================
    # 6. CREATE USER BUTTON
    # ========================================================

    can_create_user = (
        bool(username.strip())
        and password_valid
        and passwords_match
        and doctor_available
    )

    if st.button(
        "Create User",
        disabled=not can_create_user
    ):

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
