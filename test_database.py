
import pandas as pd
from database import get_connection

conn = get_connection()

query = """
SELECT
    P.PATIENT_NAME,
    D.DOCTOR_NAME,
    DP.DEPARTMENT_NAME,
    A.APPOINTMENT_DATE,
    A.APPOINTMENT_TIME
FROM APPOINTMENTS A

JOIN PATIENTS P
ON A.PATIENT_ID = P.PATIENT_ID

JOIN DOCTORS D
ON A.DOCTOR_ID = D.DOCTOR_ID

JOIN DEPARTMENTS DP
ON D.DEPARTMENT_ID = DP.DEPARTMENT_ID
"""

df = pd.read_sql(query, conn)

print(df)

conn.close()
