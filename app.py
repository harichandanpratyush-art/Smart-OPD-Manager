
import streamlit as st
import pandas as pd

# ============================================================
# 1. PAGE MODULE IMPORTS
# ============================================================

from app_pages.login import render_login
from app_pages.dashboard import render_dashboard
from app_pages.appointment_details import render_appointment_details
from app_pages.ai_prediction import render_ai_prediction
from app_pages.queue_management import render_live_queue
from app_pages.doctor_delay import render_doctor_delay
from app_pages.appointment_reminders import render_appointment_reminders
from app_pages.rescheduling import render_rescheduling
from app_pages.reports import render_reports
from app_pages.user_management import render_user_management
from app_pages.appointment_registration import render_appointment_registration

# ============================================================
# 2. COMPONENT IMPORTS
# ============================================================

from components.sidebar import render_sidebar
from components.theme import apply_premium_theme
# ============================================================
# 3. AI MODEL IMPORTS
# ============================================================

from services.prediction_service import load_model, load_data

# ============================================================
# 4. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Smart OPD Manager",
    page_icon="🏥",
    layout="wide"
)
apply_premium_theme()
# ============================================================
# 5. APPLICATION HEADER
# ============================================================

st.title("🏥 Smart OPD Manager")

st.caption(
    "AI-powered OPD Appointment and Waiting Time Management"
)

# ============================================================
# 6. USER LOGIN AND AUTHENTICATION
# ============================================================

render_login()

if (
    "authenticated" not in st.session_state
    or not st.session_state.authenticated
    or "user" not in st.session_state
    or st.session_state.user is None
):
    st.stop()

# ============================================================
# 7. LOGGED-IN USER INFORMATION
# ============================================================

logged_in_user = st.session_state.user

# ============================================================
# 8. ROLE-BASED PAGE PERMISSIONS
# ============================================================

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
        "Doctor Delay Detection",
    ],

    "IT_SUPPORT": [
        "Dashboard",
    ]
}

user_role = logged_in_user.get("role")
allowed_pages = role_permissions.get(user_role, [])

if not allowed_pages:
    st.error("Your account does not have valid page permissions.")
    st.session_state.clear()
    st.stop()

# ============================================================
# 9. SIDEBAR NAVIGATION
# ============================================================

page = render_sidebar(logged_in_user)

# ============================================================
# 10. SERVER-SIDE PAGE ACCESS VALIDATION
# ============================================================

if page not in allowed_pages:
    st.error("Access denied. You are not authorized to access this module.")
    st.stop()

# ============================================================
# 11. LOAD AI MODEL WHEN REQUIRED
# ============================================================

model = None
model_error = None
training_data = pd.DataFrame()
data_error = None

if page == "AI Waiting Time Prediction":

    try:
        model = load_model()

    except Exception as e:
        model_error = str(e)

    try:
        training_data = load_data()

    except Exception as e:
        data_error = str(e)

# ============================================================
# 12. DASHBOARD
# ============================================================

if page == "Dashboard":

    render_dashboard()

# ============================================================
# 13. APPOINTMENT DETAILS
# ============================================================

elif page == "Appointment Details":

    render_appointment_details(logged_in_user)

# ============================================================
# 14. AI WAITING TIME PREDICTION
# ============================================================

elif page == "AI Waiting Time Prediction":

    render_ai_prediction(
        model,
        model_error,
        training_data,
        data_error
    )

# ============================================================
# 15. LIVE QUEUE MANAGEMENT
# ============================================================

elif page == "Live Queue Management":

    render_live_queue(logged_in_user)

# ============================================================
# 16. DOCTOR DELAY DETECTION
# ============================================================

elif page == "Doctor Delay Detection":

    render_doctor_delay(logged_in_user)

# ============================================================
# 17. APPOINTMENT REMINDER SYSTEM
# ============================================================

elif page == "Appointment Reminder System":

    render_appointment_reminders()

# ============================================================
# 18. SMART APPOINTMENT RESCHEDULING
# ============================================================

elif page == "Smart Appointment Rescheduling":

    render_rescheduling(logged_in_user)

# ============================================================
# 19. REPORTS AND DATA EXPORT
# ============================================================

elif page == "Reports and Data Export":

    render_reports()

# ============================================================
# 20. USER MANAGEMENT
# ============================================================

elif page == "User Management":

    render_user_management()

# ============================================================
# 21. PATIENT REGISTRATION AND APPOINTMENT BOOKING
# ============================================================

elif page == "Patient Registration & Appointment Booking":

    render_appointment_registration()

# ============================================================
# END OF APPLICATION
# ============================================================
