from contextlib import contextmanager
from functools import wraps

from mysql.connector import Error
from database.connection import create_connection


# ==================================================
# CONFIGURATION
# ==================================================

BORROWING_DAYS = 7
PICKUP_DAYS = 3
RECOMMENDATION_LIMIT = 5

MEMBER_ROLES = ("Student", "Instructor")

VALID_ROLES = (
    "Student",
    "Instructor",
    "Administrator"
)


# ==================================================
# DATABASE CONNECTION AND ERROR HANDLING
# ==================================================

@contextmanager
def _database_session():

    connection = None
    cursor = None

    try:

        connection = create_connection()

        if connection is None:
            raise Error("Database connection unavailable.")

        cursor = connection.cursor(dictionary=True)

        yield cursor

        connection.commit()

    except Exception:

        if connection is not None:

            try:
                connection.rollback()

            except Error as e:
                print("Rollback Error:", e)

        raise

    finally:

        if cursor is not None:

            try:
                cursor.close()

            except Error as e:
                print("Cursor Closing Error:", e)

        if connection is not None:

            try:
                connection.close()

            except Error as e:
                print("Connection Closing Error:", e)


def _handle_errors(default_value):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            try:

                return function(*args, **kwargs)

            except (Error, ValueError, TypeError) as e:

                print(f"{function.__name__} Error:", e)

                if isinstance(default_value, list):
                    return []

                return default_value

        return wrapper

    return decorator


# ==================================================
# INPUT VALIDATION
# ==================================================

def _valid_id(value):

    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value > 0
    )


# ==================================================
# USER ROLE AND ACCESS CONTROL
# ==================================================

def _get_user_role(cursor, user_id):

    if not _valid_id(user_id):
        return None

    cursor.execute("""
        SELECT Role
        FROM Users
        WHERE User_ID = %s
    """, (user_id,))

    user = cursor.fetchone()

    if user is None:
        return None

    role = user["Role"]

    if role not in VALID_ROLES:
        return None

    return role


def _is_member(cursor, user_id):

    return _get_user_role(
        cursor,
        user_id
    ) in MEMBER_ROLES


def _is_administrator(cursor, user_id):

    return (
        _get_user_role(cursor, user_id)
        == "Administrator"
    )


def _visibility_condition(role):

    if role in ("Instructor", "Administrator"):

        return "1 = 1"

    return """
        NOT EXISTS (
            SELECT 1
            FROM Test_Banks AS TB
            WHERE TB.Book_ID = B.Book_ID
        )
    """


def _get_book(cursor, book_id, role):

    if not _valid_id(book_id):
        return None

    if role not in VALID_ROLES:
        return None

    visibility = _visibility_condition(role)

    cursor.execute(f"""
        SELECT
            B.Book_ID,
            B.Title,
            B.Author,
            B.Description,
            B.Category_ID,
            B.Total_Copies,
            B.Available_Copies,
            B.Cover_Image,
            B.Is_Academic,
            C.Category_Name
        FROM Books AS B
        LEFT JOIN Categories AS C
            ON B.Category_ID = C.Category_ID
        WHERE B.Book_ID = %s
          AND ({visibility})
    """, (book_id,))

    return cursor.fetchone()


# ==================================================
# INVENTORY LOCKING
# ==================================================

def _lock_inventory(cursor):

    cursor.execute("""
        SELECT Book_ID
        FROM Books
        ORDER BY Book_ID ASC
        FOR UPDATE
    """)

    cursor.fetchall()


# ==================================================
# ACTIVE BORROWING CHECK
# ==================================================

def _has_active_borrowing(cursor, user_id, book_id):

    cursor.execute("""
        SELECT Borrowing_ID
        FROM Borrowings
        WHERE User_ID = %s
          AND Book_ID = %s
          AND Status = 'Borrowed'
        LIMIT 1
        FOR UPDATE
    """, (user_id, book_id))

    return cursor.fetchone() is not None


# ==================================================
# ACTIVE WAITING REQUEST CHECK
# ==================================================

def _get_active_waiting_request(
    cursor,
    user_id,
    book_id
):

    cursor.execute("""
        SELECT
            Waiting_ID,
            Status,
            Pickup_Deadline
        FROM Waiting_List
        WHERE User_ID = %s
          AND Book_ID = %s
          AND Status IN (
              'Waiting',
              'Ready for Pickup'
          )
        LIMIT 1
        FOR UPDATE
    """, (user_id, book_id))

    return cursor.fetchone()


# ==================================================
# PROMOTE WAITING USERS
# ==================================================

def _promote_waiting_users(cursor, book_id):

    while True:

        cursor.execute("""
            SELECT Available_Copies
            FROM Books
            WHERE Book_ID = %s
            FOR UPDATE
        """, (book_id,))

        book = cursor.fetchone()

        if book is None:
            break

        if book["Available_Copies"] <= 0:
            break

        cursor.execute("""
            SELECT
                Waiting_ID,
                User_ID
            FROM Waiting_List
            WHERE Book_ID = %s
              AND Status = 'Waiting'
            ORDER BY
                Request_Date ASC,
                Waiting_ID ASC
            LIMIT 1
            FOR UPDATE
        """, (book_id,))

        request = cursor.fetchone()

        if request is None:
            break

        waiting_id = request["Waiting_ID"]
        user_id = request["User_ID"]

        role = _get_user_role(cursor, user_id)

        # Cancel invalid or unauthorized requests

        if (
            role not in MEMBER_ROLES
            or _get_book(cursor, book_id, role) is None
            or _has_active_borrowing(
                cursor,
                user_id,
                book_id
            )
        ):

            cursor.execute("""
                UPDATE Waiting_List
                SET Status = 'Cancelled'
                WHERE Waiting_ID = %s
                  AND Status = 'Waiting'
            """, (waiting_id,))

            continue

        # Reserve one available copy

        cursor.execute("""
            UPDATE Books
            SET Available_Copies = Available_Copies - 1
            WHERE Book_ID = %s
              AND Available_Copies > 0
        """, (book_id,))

        if cursor.rowcount != 1:
            raise Error("Unable to reserve book copy.")

        # Assign reservation for three days

        cursor.execute("""
            UPDATE Waiting_List
            SET
                Status = 'Ready for Pickup',
                Pickup_Deadline = DATE_ADD(
                    NOW(),
                    INTERVAL %s DAY
                )
            WHERE Waiting_ID = %s
              AND Status = 'Waiting'
        """, (PICKUP_DAYS, waiting_id))

        if cursor.rowcount != 1:
            raise Error("Unable to update waiting request.")


# ==================================================
# PROCESS EXPIRED RESERVATIONS
# ==================================================

def _process_expired_reservations(cursor):

    cursor.execute("""
        SELECT
            Waiting_ID,
            Book_ID
        FROM Waiting_List
        WHERE Status = 'Ready for Pickup'
          AND Pickup_Deadline <= NOW()
        ORDER BY
            Pickup_Deadline ASC,
            Waiting_ID ASC
        FOR UPDATE
    """)

    expired_requests = cursor.fetchall()

    affected_books = set()

    for request in expired_requests:

        waiting_id = request["Waiting_ID"]
        book_id = request["Book_ID"]

        cursor.execute("""
            UPDATE Waiting_List
            SET Status = 'Expired'
            WHERE Waiting_ID = %s
              AND Status = 'Ready for Pickup'
              AND Pickup_Deadline <= NOW()
        """, (waiting_id,))

        if cursor.rowcount == 0:
            continue

        cursor.execute("""
            UPDATE Books
            SET Available_Copies = Available_Copies + 1
            WHERE Book_ID = %s
              AND Available_Copies < Total_Copies
        """, (book_id,))

        if cursor.rowcount != 1:
            raise Error("Unable to release expired copy.")

        affected_books.add(book_id)

    # Assign released copies to the next waiting users

    for book_id in sorted(affected_books):

        _promote_waiting_users(
            cursor,
            book_id
        )


def _refresh_reservations():

    with _database_session() as cursor:

        # Keep inventory updates serialized so that a physical copy
        # cannot be assigned to more than one waiting request.
        _lock_inventory(cursor)

        # First expire reservations whose three-day pickup deadline passed.
        # This releases their reserved copies and promotes the next users.
        _process_expired_reservations(cursor)

        # Also promote waiting requests whenever copies are already available.
        # This handles copies returned or restored to inventory before the
        # next user-facing operation (search, book list, waiting list, etc.).
        cursor.execute("""
            SELECT B.Book_ID
            FROM Books AS B
            WHERE B.Available_Copies > 0
              AND EXISTS (
                  SELECT 1
                  FROM Waiting_List AS W
                  WHERE W.Book_ID = B.Book_ID
                    AND W.Status = 'Waiting'
              )
            ORDER BY B.Book_ID ASC
        """)

        books_with_waiting_requests = cursor.fetchall()

        for book in books_with_waiting_requests:

            _promote_waiting_users(
                cursor,
                book["Book_ID"]
            )


@_handle_errors("error")
def process_expired_reservations():

    _refresh_reservations()

    return "success"


# ==================================================
# SEARCH BOOKS BY TITLE
# ==================================================

@_handle_errors([])
def search_books(search_text, user_id=None):

    if not isinstance(search_text, str):
        return []

    search_text = search_text.strip()

    if not search_text:
        return []

    _refresh_reservations()

    with _database_session() as cursor:

        # Default visibility is Student for compatibility

        role = "Student"

        if user_id is not None:

            role = _get_user_role(cursor, user_id)

            if role is None:
                return []

        visibility = _visibility_condition(role)

        cursor.execute(f"""
            SELECT
                B.Book_ID,
                B.Title,
                B.Author,
                B.Description,
                B.Total_Copies,
                B.Available_Copies,
                B.Cover_Image,
                B.Is_Academic,
                C.Category_Name
            FROM Books AS B
            LEFT JOIN Categories AS C
                ON B.Category_ID = C.Category_ID
            WHERE LOCATE(%s, B.Title) > 0
              AND ({visibility})
            ORDER BY B.Title ASC
        """, (search_text,))

        return cursor.fetchall()


# ==================================================
# GET ALL BOOKS
# ==================================================

@_handle_errors([])
def get_all_books(user_id=None):

    _refresh_reservations()

    with _database_session() as cursor:

        role = "Student"

        if user_id is not None:

            role = _get_user_role(cursor, user_id)

            if role is None:
                return []

        visibility = _visibility_condition(role)

        cursor.execute(f"""
            SELECT
                B.Book_ID,
                B.Title,
                B.Author,
                B.Description,
                B.Total_Copies,
                B.Available_Copies,
                B.Cover_Image,
                B.Is_Academic,
                C.Category_Name
            FROM Books AS B
            LEFT JOIN Categories AS C
                ON B.Category_ID = C.Category_ID
            WHERE ({visibility})
            ORDER BY B.Title ASC
        """)

        return cursor.fetchall()


# ==================================================
# GET BOOK DETAILS
# ==================================================

@_handle_errors(None)
def get_book_details(book_id, user_id=None):

    if not _valid_id(book_id):
        return None

    _refresh_reservations()

    with _database_session() as cursor:

        role = "Student"

        if user_id is not None:

            role = _get_user_role(cursor, user_id)

            if role is None:
                return None

        return _get_book(
            cursor,
            book_id,
            role
        )


# ==================================================
# CHECK WAITING LIST ELIGIBILITY
# ==================================================

@_handle_errors("error")
def can_join_waiting_list(user_id, book_id):

    if not _valid_id(user_id):
        return "invalid_user"

    if not _valid_id(book_id):
        return "not_found"

    _refresh_reservations()

    with _database_session() as cursor:

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return "access_denied"

        book = _get_book(
            cursor,
            book_id,
            role
        )

        if book is None:
            return "not_found"

        if _has_active_borrowing(
            cursor,
            user_id,
            book_id
        ):

            return "borrowed"

        if _get_active_waiting_request(
            cursor,
            user_id,
            book_id
        ):

            return "exists"

        if book["Available_Copies"] > 0:
            return "available"

        return "allowed"


# ==================================================
# MOST BORROWED BOOKS - RECOMMENDATIONS
# ==================================================

@_handle_errors([])
def get_most_borrowed_books(user_id=None):

    _refresh_reservations()

    with _database_session() as cursor:

        role = "Student"

        if user_id is not None:

            role = _get_user_role(cursor, user_id)

            if role not in MEMBER_ROLES:
                return []

        visibility = _visibility_condition(role)

        cursor.execute(f"""
            SELECT
                B.Book_ID,
                B.Title,
                B.Author,
                B.Description,
                B.Cover_Image,
                B.Available_Copies,
                B.Total_Copies,
                C.Category_Name,
                COUNT(BR.Borrowing_ID) AS Borrowing_Count
            FROM Books AS B
            INNER JOIN Borrowings AS BR
                ON B.Book_ID = BR.Book_ID
            LEFT JOIN Categories AS C
                ON B.Category_ID = C.Category_ID
            WHERE ({visibility})
            GROUP BY
                B.Book_ID,
                B.Title,
                B.Author,
                B.Description,
                B.Cover_Image,
                B.Available_Copies,
                B.Total_Copies,
                C.Category_Name
            ORDER BY
                Borrowing_Count DESC,
                B.Book_ID ASC
            LIMIT %s
        """, (RECOMMENDATION_LIMIT,))

        return cursor.fetchall()


# ==================================================
# ADD TO FAVORITES
# ==================================================

@_handle_errors("error")
def add_to_favorites(user_id, book_id):

    if not _valid_id(user_id):
        return "invalid_user"

    if not _valid_id(book_id):
        return "not_found"

    with _database_session() as cursor:

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return "access_denied"

        book = _get_book(
            cursor,
            book_id,
            role
        )

        if book is None:
            return "not_found"

        try:

            cursor.execute("""
                INSERT INTO Favorites (
                    User_ID,
                    Book_ID
                )
                VALUES (%s, %s)
            """, (user_id, book_id))

        except Error as e:

            if e.errno == 1062:
                return "exists"

            raise

        return "added"


# ==================================================
# GET USER FAVORITES
# ==================================================

@_handle_errors([])
def get_student_favorites(user_id):

    if not _valid_id(user_id):
        return []

    _refresh_reservations()

    with _database_session() as cursor:

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return []

        visibility = _visibility_condition(role)

        cursor.execute(f"""
            SELECT
                B.Book_ID,
                B.Title,
                B.Author,
                B.Description,
                B.Cover_Image,
                B.Total_Copies,
                B.Available_Copies,
                C.Category_Name
            FROM Favorites AS F
            INNER JOIN Books AS B
                ON F.Book_ID = B.Book_ID
            LEFT JOIN Categories AS C
                ON B.Category_ID = C.Category_ID
            WHERE F.User_ID = %s
              AND ({visibility})
            ORDER BY B.Title ASC
        """, (user_id,))

        return cursor.fetchall()


# ==================================================
# REMOVE FROM FAVORITES
# ==================================================

@_handle_errors("error")
def remove_from_favorites(user_id, book_id):

    if not _valid_id(user_id):
        return "invalid_user"

    if not _valid_id(book_id):
        return "not_found"

    with _database_session() as cursor:

        if not _is_member(cursor, user_id):
            return "access_denied"

        cursor.execute("""
            DELETE FROM Favorites
            WHERE User_ID = %s
              AND Book_ID = %s
        """, (user_id, book_id))

        if cursor.rowcount == 0:
            return "not_found"

        return "removed"


# ==================================================
# BORROW BOOK
# ==================================================

@_handle_errors("error")
def borrow_book(user_id, book_id):

    if not _valid_id(user_id):
        return "invalid_user"

    if not _valid_id(book_id):
        return "not_found"

    _refresh_reservations()

    with _database_session() as cursor:

        _lock_inventory(cursor)

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return "access_denied"

        book = _get_book(
            cursor,
            book_id,
            role
        )

        if book is None:
            return "not_found"

        # Prevent duplicate active borrowing

        if _has_active_borrowing(
            cursor,
            user_id,
            book_id
        ):

            return "already_borrowed"

        # Give priority to existing waiting requests

        _promote_waiting_users(
            cursor,
            book_id
        )

        waiting_request = _get_active_waiting_request(
            cursor,
            user_id,
            book_id
        )

        if waiting_request is not None:

            if (
                waiting_request["Status"]
                == "Ready for Pickup"
            ):

                return "reserved"

            return "waiting"

        # Check availability again after reservations

        book = _get_book(
            cursor,
            book_id,
            role
        )

        if book["Available_Copies"] <= 0:
            return "unavailable"

        # Deduct one available copy

        cursor.execute("""
            UPDATE Books
            SET Available_Copies = Available_Copies - 1
            WHERE Book_ID = %s
              AND Available_Copies > 0
        """, (book_id,))

        if cursor.rowcount != 1:
            raise Error("Unable to update availability.")

        # Create borrowing record

        cursor.execute("""
            INSERT INTO Borrowings (
                User_ID,
                Book_ID,
                Borrow_Date,
                Due_Date,
                Status
            )
            VALUES (
                %s,
                %s,
                CURDATE(),
                DATE_ADD(
                    CURDATE(),
                    INTERVAL %s DAY
                ),
                'Borrowed'
            )
        """, (
            user_id,
            book_id,
            BORROWING_DAYS
        ))

        return "success"


# ==================================================
# GET USER BORROWINGS
# ==================================================

@_handle_errors([])
def get_student_borrowings(user_id):

    if not _valid_id(user_id):
        return []

    with _database_session() as cursor:

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return []

        visibility = _visibility_condition(role)

        cursor.execute(f"""
            SELECT
                BR.Borrowing_ID,
                B.Book_ID,
                B.Title,
                B.Author,
                BR.Borrow_Date,
                BR.Due_Date,
                BR.Return_Date,
                BR.Status,

                CASE
                    WHEN BR.Status = 'Borrowed'
                     AND BR.Due_Date < CURDATE()
                    THEN 'Overdue'
                    ELSE BR.Status
                END AS Display_Status

            FROM Borrowings AS BR

            INNER JOIN Books AS B
                ON BR.Book_ID = B.Book_ID

            WHERE BR.User_ID = %s
              AND ({visibility})

            ORDER BY
                BR.Borrow_Date DESC,
                BR.Borrowing_ID DESC
        """, (user_id,))

        return cursor.fetchall()


# ==================================================
# GET ACTIVE BORROWINGS FOR ADMINISTRATOR
# ==================================================

@_handle_errors([])
def get_active_borrowings(admin_id):

    if not _valid_id(admin_id):
        return []

    with _database_session() as cursor:

        if not _is_administrator(cursor, admin_id):
            return []

        cursor.execute("""
            SELECT
                BR.Borrowing_ID,
                BR.User_ID,
                BR.Book_ID,
                U.Name,
                U.Email,
                U.Role,
                B.Title,
                B.Author,
                BR.Borrow_Date,
                BR.Due_Date,
                BR.Return_Date,
                BR.Status,

                CASE
                    WHEN BR.Due_Date < CURDATE()
                    THEN 'Overdue'
                    ELSE 'Borrowed'
                END AS Display_Status

            FROM Borrowings AS BR

            INNER JOIN Users AS U
                ON BR.User_ID = U.User_ID

            INNER JOIN Books AS B
                ON BR.Book_ID = B.Book_ID

            WHERE BR.Status = 'Borrowed'

            ORDER BY
                BR.Due_Date ASC,
                BR.Borrowing_ID ASC
        """)

        return cursor.fetchall()


# ==================================================
# RETURN BOOK - ADMINISTRATOR ONLY
# ==================================================

@_handle_errors("error")
def return_book(admin_id, borrowing_id):

    if not _valid_id(admin_id):
        return "invalid_user"

    if not _valid_id(borrowing_id):
        return "not_found"

    _refresh_reservations()

    with _database_session() as cursor:

        _lock_inventory(cursor)

        if not _is_administrator(cursor, admin_id):
            return "access_denied"

        cursor.execute("""
            SELECT
                Borrowing_ID,
                Book_ID,
                Status
            FROM Borrowings
            WHERE Borrowing_ID = %s
              AND Status = 'Borrowed'
            FOR UPDATE
        """, (borrowing_id,))

        borrowing = cursor.fetchone()

        if borrowing is None:
            return "not_found"

        book_id = borrowing["Book_ID"]

        # Record physical return

        cursor.execute("""
            UPDATE Borrowings
            SET
                Status = 'Returned',
                Return_Date = CURDATE()
            WHERE Borrowing_ID = %s
              AND Status = 'Borrowed'
        """, (borrowing_id,))

        if cursor.rowcount != 1:
            raise Error("Unable to update borrowing.")

        # Release returned copy

        cursor.execute("""
            UPDATE Books
            SET Available_Copies = Available_Copies + 1
            WHERE Book_ID = %s
              AND Available_Copies < Total_Copies
        """, (book_id,))

        if cursor.rowcount != 1:
            raise Error("Unable to release returned copy.")

        # Reserve the copy for the next waiting user

        _promote_waiting_users(
            cursor,
            book_id
        )

        return "success"


# ==================================================
# JOIN WAITING LIST
# ==================================================

@_handle_errors("error")
def join_waiting_list(user_id, book_id):

    if not _valid_id(user_id):
        return "invalid_user"

    if not _valid_id(book_id):
        return "not_found"

    _refresh_reservations()

    with _database_session() as cursor:

        _lock_inventory(cursor)

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return "access_denied"

        book = _get_book(
            cursor,
            book_id,
            role
        )

        if book is None:
            return "not_found"

        # Existing waiting users have priority

        _promote_waiting_users(
            cursor,
            book_id
        )

        # Prevent waiting for an already borrowed book

        if _has_active_borrowing(
            cursor,
            user_id,
            book_id
        ):

            return "borrowed"

        # Prevent duplicate waiting requests

        if _get_active_waiting_request(
            cursor,
            user_id,
            book_id
        ):

            return "exists"

        # Recheck availability

        book = _get_book(
            cursor,
            book_id,
            role
        )

        if book["Available_Copies"] > 0:
            return "available"

        cursor.execute("""
            INSERT INTO Waiting_List (
                User_ID,
                Book_ID,
                Request_Date,
                Status
            )
            VALUES (
                %s,
                %s,
                NOW(),
                'Waiting'
            )
        """, (user_id, book_id))

        return "joined"


# ==================================================
# GET USER WAITING LIST
# ==================================================

@_handle_errors([])
def get_student_waiting_list(user_id):

    if not _valid_id(user_id):
        return []

    _refresh_reservations()

    with _database_session() as cursor:

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return []

        visibility = _visibility_condition(role)

        cursor.execute(f"""
            SELECT
                W.Waiting_ID,
                W.Book_ID,
                B.Title,
                B.Author,
                W.Request_Date,
                W.Status,
                W.Pickup_Deadline,

                CASE

                    WHEN W.Status = 'Waiting'

                    THEN (

                        SELECT COUNT(*) + 1

                        FROM Waiting_List AS Earlier

                        WHERE Earlier.Book_ID = W.Book_ID

                          AND Earlier.Status = 'Waiting'

                          AND (

                              Earlier.Request_Date
                                  < W.Request_Date

                              OR (

                                  Earlier.Request_Date
                                      = W.Request_Date

                                  AND Earlier.Waiting_ID
                                      < W.Waiting_ID
                              )
                          )
                    )

                    ELSE NULL

                END AS Queue_Position

            FROM Waiting_List AS W

            INNER JOIN Books AS B
                ON W.Book_ID = B.Book_ID

            WHERE W.User_ID = %s

              AND W.Status IN (
                  'Waiting',
                  'Ready for Pickup'
              )

              AND ({visibility})

            ORDER BY
                W.Request_Date DESC,
                W.Waiting_ID DESC
        """, (user_id,))

        return cursor.fetchall()


# ==================================================
# LEAVE WAITING LIST
# ==================================================

@_handle_errors("error")
def leave_waiting_list(user_id, waiting_id):

    if not _valid_id(user_id):
        return "invalid_user"

    if not _valid_id(waiting_id):
        return "not_found"

    _refresh_reservations()

    with _database_session() as cursor:

        _lock_inventory(cursor)

        if not _is_member(cursor, user_id):
            return "access_denied"

        cursor.execute("""
            SELECT
                Book_ID,
                Status
            FROM Waiting_List
            WHERE Waiting_ID = %s
              AND User_ID = %s
              AND Status IN (
                  'Waiting',
                  'Ready for Pickup'
              )
            FOR UPDATE
        """, (waiting_id, user_id))

        request = cursor.fetchone()

        if request is None:
            return "not_found"

        book_id = request["Book_ID"]
        previous_status = request["Status"]

        cursor.execute("""
            UPDATE Waiting_List
            SET Status = 'Cancelled'
            WHERE Waiting_ID = %s
              AND User_ID = %s
              AND Status IN (
                  'Waiting',
                  'Ready for Pickup'
              )
        """, (waiting_id, user_id))

        if cursor.rowcount != 1:
            raise Error("Unable to cancel waiting request.")

        # Release a reserved copy when cancelled

        if previous_status == "Ready for Pickup":

            cursor.execute("""
                UPDATE Books
                SET Available_Copies = Available_Copies + 1
                WHERE Book_ID = %s
                  AND Available_Copies < Total_Copies
            """, (book_id,))

            if cursor.rowcount != 1:
                raise Error("Unable to release reserved copy.")

        # Reassign any available copy to the next user

        _promote_waiting_users(
            cursor,
            book_id
        )

        return "cancelled"


# ==================================================
# GET READY RESERVATIONS - ADMINISTRATOR ONLY
# ==================================================

@_handle_errors([])
def get_ready_reservations(admin_id):

    if not _valid_id(admin_id):
        return []

    _refresh_reservations()

    with _database_session() as cursor:

        if not _is_administrator(cursor, admin_id):
            return []

        cursor.execute("""
            SELECT
                W.Waiting_ID,
                W.User_ID,
                W.Book_ID,
                U.Name,
                U.Email,
                U.Role,
                B.Title,
                B.Author,
                W.Request_Date,
                W.Pickup_Deadline,
                W.Status

            FROM Waiting_List AS W

            INNER JOIN Users AS U
                ON W.User_ID = U.User_ID

            INNER JOIN Books AS B
                ON W.Book_ID = B.Book_ID

            WHERE W.Status = 'Ready for Pickup'
              AND W.Pickup_Deadline > NOW()

            ORDER BY
                W.Pickup_Deadline ASC,
                W.Waiting_ID ASC
        """)

        return cursor.fetchall()


# ==================================================
# COLLECT RESERVED BOOK - ADMINISTRATOR ONLY
# ==================================================

@_handle_errors("error")
def collect_waiting_book(admin_id, waiting_id):

    if not _valid_id(admin_id):
        return "invalid_user"

    if not _valid_id(waiting_id):
        return "not_found"

    _refresh_reservations()

    with _database_session() as cursor:

        _lock_inventory(cursor)

        if not _is_administrator(cursor, admin_id):
            return "access_denied"

        cursor.execute("""
            SELECT
                Waiting_ID,
                User_ID,
                Book_ID,
                Status,
                Pickup_Deadline
            FROM Waiting_List
            WHERE Waiting_ID = %s
              AND Status = 'Ready for Pickup'
              AND Pickup_Deadline > NOW()
            FOR UPDATE
        """, (waiting_id,))

        request = cursor.fetchone()

        if request is None:
            return "not_ready"

        user_id = request["User_ID"]
        book_id = request["Book_ID"]

        role = _get_user_role(cursor, user_id)

        if role not in MEMBER_ROLES:
            return "access_denied"

        if _get_book(
            cursor,
            book_id,
            role
        ) is None:

            return "not_found"

        if _has_active_borrowing(
            cursor,
            user_id,
            book_id
        ):

            return "already_borrowed"

        # Confirm physical collection

        cursor.execute("""
            UPDATE Waiting_List
            SET Status = 'Collected'
            WHERE Waiting_ID = %s
              AND Status = 'Ready for Pickup'
              AND Pickup_Deadline > NOW()
        """, (waiting_id,))

        if cursor.rowcount != 1:
            return "not_ready"

        # Create borrowing record for seven days

        cursor.execute("""
            INSERT INTO Borrowings (
                User_ID,
                Book_ID,
                Borrow_Date,
                Due_Date,
                Status
            )
            VALUES (
                %s,
                %s,
                CURDATE(),
                DATE_ADD(
                    CURDATE(),
                    INTERVAL %s DAY
                ),
                'Borrowed'
            )
        """, (
            user_id,
            book_id,
            BORROWING_DAYS
        ))

        # The reserved copy was already deducted
        # from Available_Copies during reservation.
        # Do not deduct it again.

        return "success"


# ==================================================
# GET BOOK CATEGORIES
# ==================================================

@_handle_errors([])
def get_book_categories():

    with _database_session() as cursor:

        cursor.execute("""
            SELECT
                Category_ID,
                Category_Name
            FROM Categories
            ORDER BY Category_Name ASC
        """)

        return cursor.fetchall()


# ==================================================
# MYSTERY BORROW
# ==================================================

@_handle_errors(None)
def get_random_book_by_category(
    category_id=None,
    user_id=None
):

    if (
        category_id is not None
        and not _valid_id(category_id)
    ):

        return None

    _refresh_reservations()

    with _database_session() as cursor:

        role = "Student"

        if user_id is not None:

            role = _get_user_role(cursor, user_id)

            if role not in MEMBER_ROLES:
                return None

        visibility = _visibility_condition(role)

        query = f"""
            SELECT
                B.Book_ID,
                B.Title,
                B.Author,
                B.Description,
                B.Total_Copies,
                B.Available_Copies,
                B.Cover_Image,
                C.Category_Name

            FROM Books AS B

            INNER JOIN Categories AS C
                ON B.Category_ID = C.Category_ID

            WHERE B.Available_Copies > 0
              AND ({visibility})
        """

        parameters = []

        # Optional category selection

        if category_id is not None:

            query += """
                AND B.Category_ID = %s
            """

            parameters.append(category_id)

        # Exclude books already borrowed by the user

        if user_id is not None:

            query += """
                AND NOT EXISTS (

                    SELECT 1

                    FROM Borrowings AS BR

                    WHERE BR.Book_ID = B.Book_ID
                      AND BR.User_ID = %s
                      AND BR.Status = 'Borrowed'
                )

                AND NOT EXISTS (

                    SELECT 1

                    FROM Waiting_List AS W

                    WHERE W.Book_ID = B.Book_ID
                      AND W.User_ID = %s

                      AND W.Status IN (
                          'Waiting',
                          'Ready for Pickup'
                      )
                )
            """

            parameters.extend([
                user_id,
                user_id
            ])

        query += """
            ORDER BY RAND()
            LIMIT 1
        """

        cursor.execute(
            query,
            tuple(parameters)
        )

        return cursor.fetchone()


# ==================================================
# GENERAL MYSTERY BORROW
# ==================================================

def get_random_book(user_id):

    return get_random_book_by_category(
        category_id=None,
        user_id=user_id
    )


# ==================================================
# ADMINISTRATOR LIBRARY REPORT
# ==================================================

@_handle_errors(None)
def get_library_report(admin_id):

    if not _valid_id(admin_id):
        return None

    _refresh_reservations()

    with _database_session() as cursor:

        if not _is_administrator(cursor, admin_id):
            return None

        cursor.execute("""
            SELECT

                (
                    SELECT COUNT(*)
                    FROM Books
                ) AS Total_Titles,

                (
                    SELECT COALESCE(
                        SUM(Total_Copies),
                        0
                    )
                    FROM Books
                ) AS Total_Copies,

                (
                    SELECT COALESCE(
                        SUM(Available_Copies),
                        0
                    )
                    FROM Books
                ) AS Available_Copies,

                (
                    SELECT COUNT(*)
                    FROM Borrowings
                    WHERE Status = 'Borrowed'
                ) AS Borrowed_Copies,

                (
                    SELECT COUNT(*)
                    FROM Borrowings
                    WHERE Status = 'Borrowed'
                      AND Due_Date < CURDATE()
                ) AS Overdue_Books,

                (
                    SELECT COUNT(*)
                    FROM Waiting_List
                    WHERE Status = 'Ready for Pickup'
                ) AS Reserved_Copies,

                (
                    SELECT COUNT(*)
                    FROM Waiting_List
                    WHERE Status = 'Waiting'
                ) AS Waiting_Requests
        """)

        return cursor.fetchone()


# ==================================================
# INVENTORY CONSISTENCY CHECK
# ==================================================

@_handle_errors(None)
def check_inventory_consistency(admin_id):

    if not _valid_id(admin_id):
        return None

    _refresh_reservations()

    with _database_session() as cursor:

        if not _is_administrator(cursor, admin_id):
            return None

        cursor.execute("""
            SELECT
                B.Book_ID,
                B.Title,
                B.Total_Copies,
                B.Available_Copies,

                (
                    SELECT COUNT(*)
                    FROM Borrowings AS BR
                    WHERE BR.Book_ID = B.Book_ID
                      AND BR.Status = 'Borrowed'
                ) AS Borrowed_Copies,

                (
                    SELECT COUNT(*)
                    FROM Waiting_List AS W
                    WHERE W.Book_ID = B.Book_ID
                      AND W.Status = 'Ready for Pickup'
                ) AS Reserved_Copies

            FROM Books AS B

            HAVING Total_Copies <> (
                Available_Copies
                + Borrowed_Copies
                + Reserved_Copies
            )
        """)

        return cursor.fetchall()