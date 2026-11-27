
import streamlit as st

from services.auth_service import authenticate_user


def render_login():

    # Initialize authentication state
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False

    # Display login page if user is not authenticated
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
