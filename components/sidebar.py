
import streamlit as st


def render_sidebar(user):

    # ==========================================
    # SIDEBAR PREMIUM STYLING
    # ==========================================

    st.markdown(
        """
        <style>

        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                #111B2E 0%,
                #0B1220 100%
            );
            border-right: 1px solid #293951;
        }

        [data-testid="stSidebar"] .block-container {
            padding-top: 1.5rem;
        }

        /* BRANDING */

        .sidebar-brand {
            padding: 12px 8px 22px 8px;
            border-bottom: 1px solid #293951;
            margin-bottom: 20px;
        }

        .sidebar-brand h2 {
            color: #F0CF82;
            font-size: 21px;
            margin: 0;
            font-weight: 700;
        }

        .sidebar-brand p {
            color: #A7B4C8;
            font-size: 12px;
            margin-top: 6px;
        }

        /* USER PROFILE */

        .profile-card {
            background: #17243A;
            border: 1px solid #293951;
            border-radius: 12px;
            padding: 14px;
            margin-bottom: 20px;
        }

        .profile-name {
            color: #F5F7FA;
            font-size: 15px;
            font-weight: 600;
        }

        .profile-role {
            color: #D6AE55;
            font-size: 12px;
            margin-top: 5px;
            font-weight: 600;
        }

        /* NAVIGATION TEXT */

        [data-testid="stSidebar"] [data-testid="stRadio"] label {
            color: #D5DCE8;
            font-size: 14px;
        }

        [data-testid="stSidebar"] [data-testid="stRadio"] > label {
            color: #A7B4C8;
        }

        /* GOLD ACTIVE NAVIGATION INDICATOR */

        [data-testid="stSidebar"] [data-testid="stRadio"]
        label:has(input[type="radio"]:checked) > div:first-child {
            background-color: #D6AE55 !important;
            border-color: #D6AE55 !important;
        }

        [data-testid="stSidebar"] [data-testid="stRadio"]
        input[type="radio"] {
            accent-color: #D6AE55 !important;
        }

        /* LOGOUT BUTTON */

        [data-testid="stSidebar"] .stButton button {
            background: transparent;
            color: #F0CF82;
            border: 1px solid #D6AE55;
            border-radius: 9px;
            width: 100%;
        }

        [data-testid="stSidebar"] .stButton button:hover {
            background: #D6AE55;
            color: #111827;
        }

        </style>
        """,
        unsafe_allow_html=True
    )

    # ==========================================
    # HOSPITAL BRANDING
    # ==========================================

    st.sidebar.markdown(
        """
        <div class="sidebar-brand">
            <h2>🏥 Smart OPD</h2>
            <p>INTELLIGENT HOSPITAL MANAGEMENT</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # ==========================================
    # USER PROFILE
    # ==========================================

    st.sidebar.markdown(
        f"""
        <div class="profile-card">
            <div class="profile-name">
                👤 {user['username']}
            </div>
            <div class="profile-role">
                ● {user['role']}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # ==========================================
    # ROLE-BASED PERMISSIONS
    # ==========================================

    role_permissions = {

        "ADMIN": [
            "Dashboard",
            "Patient Registration & Appointment Booking",
            "Appointment Details",
            "AI Waiting Time Prediction",
            "Live Queue Management",
            "Doctor Delay Detection",
            "Appointment Reminder System",
            "Smart Appointment Rescheduling",
            "Reports and Data Export",
            "User Management",
        ],

        "RECEPTIONIST": [
            "Dashboard",
            "Patient Registration & Appointment Booking",
            "Appointment Details",
            "AI Waiting Time Prediction",
            "Live Queue Management",
            "Appointment Reminder System",
            "Smart Appointment Rescheduling",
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

    user_role = user["role"]
    allowed_pages = role_permissions.get(user_role, [])

    # ==========================================
    # NAVIGATION
    # ==========================================

    st.sidebar.markdown("### Navigation")

    page_icons = {
        "Dashboard": "🏠",
        "Patient Registration & Appointment Booking": "📝",
        "Appointment Details": "📋",
        "AI Waiting Time Prediction": "🤖",
        "Live Queue Management": "👥",
        "Doctor Delay Detection": "⏱️",
        "Appointment Reminder System": "🔔",
        "Smart Appointment Rescheduling": "📅",
        "Reports and Data Export": "📊",
        "User Management": "🔐"
    }

    selected_page = st.sidebar.radio(
        "Select Module",
        allowed_pages,
        format_func=lambda page: (
            f"{page_icons.get(page, '•')}  {page}"
        ),
        key="main_navigation",
        label_visibility="collapsed"
    )

    # ==========================================
    # LOGOUT
    # ==========================================

    st.sidebar.divider()

    if st.sidebar.button(
        "↪ Logout",
        use_container_width=True
    ):
        st.session_state.clear()
        st.rerun()

    st.sidebar.caption(
        "Smart OPD Manager | Enterprise Edition"
    )

    return selected_page
