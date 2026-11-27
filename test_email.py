
from services.email_service import send_email

recipient = "shadow12ranger@gmail.com@"

success, message = send_email(
    recipient,
    "Smart OPD Manager - Email Test",
    "Hello! This is a test email sent successfully from Smart OPD Manager."
)

if success:
    print("SUCCESS:", message)
else:
    print("FAILED:", message)
