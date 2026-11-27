
import streamlit as st
import mysql.connector


def get_connection():

    connection = mysql.connector.connect(
        host=st.secrets["database"]["host"],
        user=st.secrets["database"]["user"],
        password=st.secrets["database"]["password"],
        database=st.secrets["database"]["name"]
    )

    return connection


# Test database connection

try:

    conn = get_connection()

    print("MySQL Database Connected Successfully!")

    conn.close()

except mysql.connector.Error as error:

    print("Database Connection Failed:", error)
