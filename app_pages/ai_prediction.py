
import streamlit as st
import pandas as pd

from datetime import datetime

from services.appointment_service import get_appointments

from services.prediction_service import (
    predict_waiting_time
)

from services.prediction_input_service import (
    get_prediction_inputs
)


def render_ai_prediction(model, model_error, training_data, data_error):

    st.subheader("🤖 AI Patient Waiting Time Predictor")

    st.write(
        "Select an appointment to automatically estimate "
        "the patient's waiting time using AI."
    )

    if model is None:

        st.error(f"Unable to load AI model: {model_error}")

    elif training_data.empty:

        st.error(f"Unable to load training data: {data_error}")

    else:

        try:

            # 1. LOAD APPOINTMENTS FROM DATABASE
            appointments = get_appointments()

            if appointments.empty:

                st.info("No appointments found.")

            else:

                # 2. EXCLUDE COMPLETED, CANCELLED AND
                # IN-PROGRESS APPOINTMENTS
                active_appointments = appointments[
                    ~appointments["appointment_status"]
                    .astype(str)
                    .str.upper()
                    .isin(["COMPLETED", "CANCELLED"])
                    &
                    ~appointments["queue_status"]
                    .fillna("")
                    .astype(str)
                    .str.upper()
                    .eq("IN_PROGRESS")
                ].copy()

                if active_appointments.empty:

                    st.info(
                        "No active appointments available for prediction."
                    )

                else:

                    # 3. FORMAT APPOINTMENT DROPDOWN
                    def format_appointment(appointment_id):

                        row = active_appointments[
                            active_appointments["appointment_id"]
                            == appointment_id
                        ].iloc[0]

                        appointment_date = pd.to_datetime(
                            row["appointment_date"]
                        ).strftime("%d %b %Y")

                        time_text = str(
                            row["appointment_time"]
                        ).split()[-1]

                        formatted_time = datetime.strptime(
                            time_text,
                            "%H:%M:%S"
                        ).strftime("%I:%M %p")

                        return (
                            f"#{appointment_id} | "
                            f"{row['patient_name']} | "
                            f"{row['doctor_name']} | "
                            f"{appointment_date} | "
                            f"{formatted_time}"
                        )

                    # 4. APPOINTMENT SELECTION FORM
                    with st.form("ai_prediction_form"):

                        selected_appointment_id = st.selectbox(
                            "Select Appointment",

                            options=active_appointments[
                                "appointment_id"
                            ].tolist(),

                            format_func=format_appointment
                        )

                        submitted = st.form_submit_button(
                            "Predict Waiting Time",
                            use_container_width=True
                        )

                    # 5. GENERATE AI PREDICTION
                    if submitted:

                        with st.spinner(
                            "Calculating predicted waiting time..."
                        ):

                            prediction_inputs = get_prediction_inputs(
                                selected_appointment_id
                            )

                            new_patient = pd.DataFrame([
                                prediction_inputs
                            ])

                            waiting_time = predict_waiting_time(
                                model,
                                new_patient
                            )

                        # 6. DISPLAY APPOINTMENT DETAILS
                        selected_row = active_appointments[
                            active_appointments["appointment_id"]
                            == selected_appointment_id
                        ].iloc[0]

                        st.success(
                            "Waiting Time Prediction Completed!"
                        )

                        col1, col2 = st.columns(2)

                        with col1:

                            st.metric(
                                "Estimated Patient Waiting Time",
                                f"{waiting_time} minutes"
                            )

                        with col2:

                            st.metric(
                                "Patients Ahead",
                                prediction_inputs["patients_ahead"]
                            )

                        st.write("### Appointment Details")

                        st.write(
                            f"**Patient:** "
                            f"{selected_row['patient_name']}"
                        )

                        st.write(
                            f"**Doctor:** "
                            f"{selected_row['doctor_name']}"
                        )

                        st.write(
                            f"**Department:** "
                            f"{prediction_inputs['department']}"
                        )

                        st.write(
                            f"**Appointment ID:** "
                            f"{selected_appointment_id}"
                        )

                        # 7. DISPLAY AI INPUT FEATURES
                        st.write("### AI Prediction Inputs")

                        st.dataframe(
                            new_patient,
                            use_container_width=True,
                            hide_index=True
                        )

                        st.info(
                            "This is an AI-generated estimate, "
                            "not a guaranteed consultation time."
                        )

        except Exception as e:

            st.error(f"Prediction error: {e}")
