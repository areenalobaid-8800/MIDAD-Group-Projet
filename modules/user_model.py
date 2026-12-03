import bcrypt
from mysql.connector import Error
from database.connection import create_connection


def authenticate_user(email, password):
    """
    Authenticate a user using email and password.

    Supports bcrypt hashed passwords and automatically
    upgrades existing plain-text passwords after a
    successful login.

    Returns:
        dict: Authenticated user information.
        None: Invalid credentials or authentication failure.
    """

    connection = None
    cursor = None

    # Validate input types
    if not isinstance(email, str) or not isinstance(password, str):
        print("Invalid input type.")
        return None

    # Remove unnecessary spaces from the email
    email = email.strip()

    # Validate empty fields
    if not email or not password.strip():
        print("Email and password are required.")
        return None

    # Validate email length
    if len(email) > 100:
        print("Invalid email length.")
        return None

    try:
        # Validate password length for bcrypt
        password_bytes = password.encode("utf-8")

        if len(password_bytes) > 72:
            print("Invalid password length.")
            return None

        # Connect to the database
        connection = create_connection()

        if connection is None:
            print("Database connection unavailable.")
            return None

        cursor = connection.cursor(dictionary=True)

        # Retrieve user information
        query = """
            SELECT User_ID, Name, Email, Password, Role
            FROM Users
            WHERE Email = %s
        """

        cursor.execute(query, (email,))
        user = cursor.fetchone()

        # Check whether the account exists
        if user is None:
            print("Email not found.")
            return None

        # Validate stored password
        stored_password = user["Password"]

        if not isinstance(stored_password, str) or not stored_password:
            print("Invalid stored password.")
            return None

        # Validate user role
        valid_roles = (
            "Student",
            "Instructor",
            "Administrator"
        )

        if user["Role"] not in valid_roles:
            print("Invalid user role.")
            return None

        # Check hashed passwords
        if stored_password.startswith("$2"):
            password_is_valid = bcrypt.checkpw(
                password_bytes,
                stored_password.encode("utf-8")
            )

        # Support existing plain-text passwords
        else:
            password_is_valid = password == stored_password

            # Upgrade plain-text password to a secure hash
            if password_is_valid:
                hashed_password = bcrypt.hashpw(
                    password_bytes,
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

        # Reject incorrect passwords
        if not password_is_valid:
            print("Incorrect password.")
            return None

        # Remove password before returning user information
        user.pop("Password", None)

        print("Login successful!")
        return user

    except Error as e:
        print("Database authentication error:", e)

        if connection is not None:
            try:
                connection.rollback()
            except Error as rollback_error:
                print("Rollback error:", rollback_error)

        return None

    except (ValueError, TypeError) as e:
        print("Authentication validation error:", e)
        return None

    finally:
        # Close cursor safely
        if cursor is not None:
            try:
                cursor.close()
            except Error as e:
                print("Cursor closing error:", e)

        # Close database connection safely
        if connection is not None:
            try:
                connection.close()
            except Error as e:
                print("Connection closing error:", e)