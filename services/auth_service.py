
import bcrypt
from database import get_connection


# ============================================================
# 1. PASSWORD REQUIREMENT VALIDATION
# ============================================================

def get_password_requirements(password):

    password = password or ""

    return {
        "At least 8 characters": len(password) >= 8,
        "At least one uppercase letter": any(
            char.isupper() for char in password
        ),
        "At least one lowercase letter": any(
            char.islower() for char in password
        ),
        "At least one number": any(
            char.isdigit() for char in password
        ),
        "At least one special character": any(
            not char.isalnum() and not char.isspace()
            for char in password
        )
    }


# ============================================================
# 2. HASH PASSWORD
# ============================================================

def hash_password(password):

    password_bytes = password.encode("utf-8")

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")


# ============================================================
# 3. VERIFY PASSWORD
# ============================================================

def verify_password(password, password_hash):

    password_bytes = password.encode("utf-8")
    hashed_bytes = password_hash.encode("utf-8")

    return bcrypt.checkpw(
        password_bytes,
        hashed_bytes
    )


# ============================================================
# 4. AUTHENTICATE USER
# ============================================================

def authenticate_user(username, password):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        query = """
            SELECT
                user_id,
                username,
                password_hash,
                role,
                doctor_id,
                is_active
            FROM users
            WHERE username = %s
        """

        cursor.execute(query, (username,))
        user = cursor.fetchone()

        if not user:
            return None

        if not user["is_active"]:
            return None

        if verify_password(password, user["password_hash"]):

            user.pop("password_hash")

            return user

        return None

    finally:

        cursor.close()
        conn.close()


# ============================================================
# 5. CREATE USER
# ============================================================

def create_user(username, password, role, doctor_id=None):

    allowed_roles = [
        "ADMIN",
        "RECEPTIONIST",
        "DOCTOR",
        "IT_SUPPORT"
    ]

    if role not in allowed_roles:
        return False, "Invalid user role."

    if not username or not username.strip():
        return False, "Username cannot be empty."

    # Backend password validation
    requirements = get_password_requirements(password)

    missing_requirements = [
        requirement
        for requirement, satisfied in requirements.items()
        if not satisfied
    ]

    if missing_requirements:

        return False, (
            "Password does not meet security requirements: "
            + ", ".join(missing_requirements)
        )

    if role == "DOCTOR" and doctor_id is None:
        return False, "Doctor ID is required for a doctor account."

    conn = get_connection()
    cursor = conn.cursor()

    try:

        # Validate doctor ID
        if role == "DOCTOR":

            cursor.execute(
                """
                SELECT doctor_id
                FROM doctors
                WHERE doctor_id = %s
                """,
                (doctor_id,)
            )

            if not cursor.fetchone():
                return False, "Selected doctor does not exist."

        # Check duplicate username
        cursor.execute(
            "SELECT user_id FROM users WHERE username = %s",
            (username.strip(),)
        )

        if cursor.fetchone():
            return False, "Username already exists."

        # Hash password
        password_hash = hash_password(password)

        # Insert user
        query = """
            INSERT INTO users
            (
                username,
                password_hash,
                role,
                doctor_id
            )
            VALUES (%s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (
                username.strip(),
                password_hash,
                role,
                doctor_id
            )
        )

        conn.commit()

        return True, "User created successfully."

    except Exception as e:

        conn.rollback()

        return False, str(e)

    finally:

        cursor.close()
        conn.close()


# ============================================================
# 6. GET DOCTORS
# ============================================================

def get_doctors():

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT
                doctor_id,
                doctor_code,
                doctor_name
            FROM doctors
            ORDER BY doctor_name
        """)

        return cursor.fetchall()

    finally:

        cursor.close()
        conn.close()
