
from getpass import getpass
from database import get_connection
from services.auth_service import hash_password


def create_admin():

    username = input("Enter Admin username: ").strip()

    if not username:
        print("Username cannot be empty.")
        return

    password = getpass("Enter Admin password: ")
    confirm_password = getpass("Confirm Admin password: ")

    if len(password) < 5:
        print("Password must contain at least 5 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT user_id FROM users WHERE username = %s",
            (username,)
        )

        if cursor.fetchone():
            print("This username already exists.")
            return

        password_hash = hash_password(password)

        query = """
            INSERT INTO users
            (username, password_hash, role, is_active)
            VALUES (%s, %s, 'ADMIN', TRUE)
        """

        cursor.execute(query, (username, password_hash))
        conn.commit()

        print("Admin account created successfully!")

    except Exception as e:
        if conn:
            conn.rollback()
        print("Error creating Admin account:", e)

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    create_admin()
