
import bcrypt
from mysql.connector import Error
from database.connection import create_connection


def authenticate_user(email, password):
    connection = create_connection()

    if connection is None:
        return None

    cursor = connection.cursor(dictionary=True)

    try:
        query = """
            SELECT User_ID, Name, Email, Password, Role
            FROM Users
            WHERE Email = %s
        """

        cursor.execute(query, (email,))
        user = cursor.fetchone()

        if user is None:
            print("Email not found.")
            return None

        stored_password = user["Password"]

        # Check hashed passwords
        if stored_password.startswith("$2"):
            password_is_valid = bcrypt.checkpw(
                password.encode("utf-8"),
                stored_password.encode("utf-8")
            )

        # Support existing plain-text passwords
        else:
            password_is_valid = password == stored_password

            # Convert the password to a secure hash after successful login
            if password_is_valid:
                hashed_password = bcrypt.hashpw(
                    password.encode("utf-8"),
                    bcrypt.gensalt()
                ).decode("utf-8")

                update_query = """
                    UPDATE Users
                    SET Password = %s
                    WHERE User_ID = %s
                """

                cursor.execute(
                    update_query,
                    (hashed_password, user["User_ID"])
                )
                connection.commit()

        if password_is_valid:
            user.pop("Password")
            print("Login successful!")
            return user

        print("Incorrect password.")
        return None

    except Error as e:
        print("Login error:", e)
        return None

    finally:
        cursor.close()
        connection.close()
# ================= ADMIN USER MANAGEMENT =================

def _admin_allowed(admin_user):
    return (
        isinstance(admin_user, dict)
        and admin_user.get("Role") == "Administrator"
    )


def get_all_users(admin_user, search_text=""):
    if not _admin_allowed(admin_user):
        return []

    connection = create_connection()

    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)

    try:
        term = f"%{search_text.strip()}%"

        cursor.execute("""
            SELECT User_ID, Name, Email, Role
            FROM Users
            WHERE Name LIKE %s OR Email LIKE %s OR Role LIKE %s
            ORDER BY User_ID DESC
        """, (term, term, term))

        return cursor.fetchall()

    except Error as exc:
        print("Get users error:", exc)
        return []

    finally:
        cursor.close()
        connection.close()


def get_user_counts(admin_user):
    if not _admin_allowed(admin_user):
        return {
            "total": 0,
            "student": 0,
            "instructor": 0,
            "administrator": 0
        }

    connection = create_connection()

    if connection is None:
        return {
            "total": 0,
            "student": 0,
            "instructor": 0,
            "administrator": 0
        }

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT COUNT(*) AS total,
                   SUM(Role='Student') AS student,
                   SUM(Role='Instructor') AS instructor,
                   SUM(Role='Administrator') AS administrator
            FROM Users
        """)

        return cursor.fetchone()

    except Error as exc:
        print("Get user counts error:", exc)
        return {
            "total": 0,
            "student": 0,
            "instructor": 0,
            "administrator": 0
        }

    finally:
        cursor.close()
        connection.close()


def add_user(admin_user, name, email, password, role):
    if not _admin_allowed(admin_user):
        return False, "Administrator access is required."

    if not name.strip() or not email.strip() or not password:
        return False, "Name, email, and password are required."

    if role not in ("Student", "Instructor", "Administrator"):
        return False, "Invalid role."

    connection = create_connection()

    if connection is None:
        return False, "Could not connect to the database."

    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT User_ID FROM Users WHERE Email=%s",
            (email.strip(),)
        )

        if cursor.fetchone():
            return False, "This email is already registered."

        hashed = bcrypt.hashpw(
            password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        cursor.execute("""
            INSERT INTO Users (Name, Email, Password, Role)
            VALUES (%s, %s, %s, %s)
        """, (name.strip(), email.strip(), hashed, role))

        connection.commit()
        return True, "User added successfully."

    except Error as exc:
        connection.rollback()
        return False, str(exc)

    finally:
        cursor.close()
        connection.close()


def update_user(admin_user, user_id, name, email, role, new_password=None):
    if not _admin_allowed(admin_user):
        return False, "Administrator access is required."

    if not name.strip() or not email.strip():
        return False, "Name and email are required."

    if role not in ("Student", "Instructor", "Administrator"):
        return False, "Invalid role."

    connection = create_connection()

    if connection is None:
        return False, "Could not connect to the database."

    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT User_ID FROM Users WHERE Email=%s AND User_ID<>%s",
            (email.strip(), user_id)
        )

        if cursor.fetchone():
            return False, "This email is already used by another account."

        if new_password:
            hashed = bcrypt.hashpw(
                new_password.encode("utf-8"),
                bcrypt.gensalt()
            ).decode("utf-8")

            cursor.execute("""
                UPDATE Users
                SET Name=%s, Email=%s, Role=%s, Password=%s
                WHERE User_ID=%s
            """, (
                name.strip(), email.strip(), role, hashed, user_id
            ))

        else:
            cursor.execute("""
                UPDATE Users
                SET Name=%s, Email=%s, Role=%s
                WHERE User_ID=%s
            """, (name.strip(), email.strip(), role, user_id))

        if cursor.rowcount == 0:
            return False, "User not found or no changes were made."

        connection.commit()
        return True, "User updated successfully."

    except Error as exc:
        connection.rollback()
        return False, str(exc)

    finally:
        cursor.close()
        connection.close()


def delete_user(admin_user, user_id):
    if not _admin_allowed(admin_user):
        return False, "Administrator access is required."

    if int(user_id) == int(admin_user.get("User_ID", -1)):
        return False, "You cannot delete the account currently signed in."

    connection = create_connection()

    if connection is None:
        return False, "Could not connect to the database."

    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM Users WHERE User_ID=%s",
            (user_id,)
        )

        if cursor.rowcount == 0:
            return False, "User not found."

        connection.commit()
        return True, "User deleted successfully."

    except Error as exc:
        connection.rollback()
        return False, (
            "Could not delete this user. They may be linked to borrowing, "
            "waiting-list, or favorites records. Database says: " + str(exc)
        )

    finally:
        cursor.close()
        connection.close()