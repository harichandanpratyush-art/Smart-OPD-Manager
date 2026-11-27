
import smtplib
import ssl
import streamlit as st
from email.message import EmailMessage


def send_email(recipient, subject, body):
    stage = "Reading Gmail credentials"

    try:
        sender = st.secrets["email"]["sender"]
        app_password = st.secrets["email"]["app_password"].replace(" ", "")

        message = EmailMessage()
        message["From"] = sender
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)

        context = ssl.create_default_context()

        stage = "Connecting to Gmail"

        with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as server:

            stage = "Starting secure connection"
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()

            stage = "Gmail authentication"
            server.login(sender, app_password)

            stage = "Sending email"
            server.send_message(message)

        return True, "Email sent successfully."

    except Exception as error:
        return False, f"Stage: {stage} | {type(error).__name__}: {error}"
