from mysql.connector import Error
from database.connection import create_connection
from modules.book_model import collect_waiting_book, return_book


def _is_admin(admin_user):
    return isinstance(admin_user, dict) and admin_user.get("Role") == "Administrator"


def _connection_or_none(admin_user):
    if not _is_admin(admin_user):
        return None
    return create_connection()


# ================= BOOK MANAGEMENT =================

def get_admin_books(admin_user, search_text=""):
    connection = _connection_or_none(admin_user)
    if connection is None:
        return []
    cursor = connection.cursor(dictionary=True)
    try:
        term = f"%{search_text.strip()}%"
        cursor.execute("""
            SELECT b.Book_ID, b.Title, b.Author, b.Description,
                   b.Category_ID, c.Category_Name,
                   b.Total_Copies, b.Available_Copies,
                   b.Cover_Image, b.Is_Academic
            FROM Books b
            LEFT JOIN Categories c ON c.Category_ID = b.Category_ID
            WHERE b.Title LIKE %s OR b.Author LIKE %s
                  OR c.Category_Name LIKE %s
            ORDER BY b.Title
        """, (term, term, term))
        return cursor.fetchall()
    except Error as exc:
        print("Admin get books error:", exc)
        return []
    finally:
        cursor.close()
        connection.close()


def get_categories(admin_user):
    connection = _connection_or_none(admin_user)
    if connection is None:
        return []
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT Category_ID, Category_Name
            FROM Categories
            ORDER BY Category_Name
        """)
        return cursor.fetchall()
    except Error as exc:
        print("Admin get categories error:", exc)
        return []
    finally:
        cursor.close()
        connection.close()


def save_book(admin_user, book_id, title, author, description,
              category_id, total_copies, available_copies,
              cover_image="", is_academic=False):
    if not _is_admin(admin_user):
        return False, "Administrator access is required."

    title = title.strip()
    author = author.strip()
    description = description.strip()
    cover_image = cover_image.strip()

    if not title or not author:
        return False, "Title and author are required."

    try:
        category_id = int(category_id)
        total_copies = int(total_copies)
        available_copies = int(available_copies)
    except (TypeError, ValueError):
        return False, "Category and copy counts must be valid numbers."

    if total_copies < 0 or available_copies < 0:
        return False, "Copy counts cannot be negative."

    if available_copies > total_copies:
        return False, "Available copies cannot exceed total copies."

    connection = _connection_or_none(admin_user)
    if connection is None:
        return False, "Could not connect to the database."

    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT Category_ID FROM Categories WHERE Category_ID=%s",
            (category_id,)
        )

        if cursor.fetchone() is None:
            return False, "Please select a valid category."

        if book_id is None:
            cursor.execute("""
                INSERT INTO Books
                    (Title, Author, Description, Category_ID,
                     Total_Copies, Available_Copies, Cover_Image, Is_Academic)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, (
                title, author, description or None, category_id,
                total_copies, available_copies, cover_image or None,
                bool(is_academic)
            ))

        else:
            cursor.execute("""
                SELECT Total_Copies, Available_Copies
                FROM Books
                WHERE Book_ID=%s
                FOR UPDATE
            """, (book_id,))

            if cursor.fetchone() is None:
                return False, "Book not found."

            # Copies currently borrowed or reserved for pickup
            # cannot be removed from the physical inventory.
            cursor.execute("""
                SELECT
                    (SELECT COUNT(*) FROM Borrowings
                     WHERE Book_ID=%s AND Status='Borrowed')
                    +
                    (SELECT COUNT(*) FROM Waiting_List
                     WHERE Book_ID=%s AND Status='Ready for Pickup')
            """, (book_id, book_id))

            held_copies = cursor.fetchone()[0]

            if total_copies < held_copies:
                return False, (
                    f"Total copies cannot be less than {held_copies}; "
                    "some copies are borrowed or reserved for pickup."
                )

            if available_copies + held_copies > total_copies:
                return False, (
                    "Available copies plus borrowed/reserved copies "
                    "cannot exceed total copies."
                )

            cursor.execute("""
                UPDATE Books
                SET Title=%s, Author=%s, Description=%s, Category_ID=%s,
                    Total_Copies=%s, Available_Copies=%s,
                    Cover_Image=%s, Is_Academic=%s
                WHERE Book_ID=%s
            """, (
                title, author, description or None, category_id,
                total_copies, available_copies, cover_image or None,
                bool(is_academic), book_id
            ))

        connection.commit()
        return True, "Book saved successfully."

    except Error as exc:
        connection.rollback()
        return False, str(exc)

    finally:
        cursor.close()
        connection.close()


def delete_book(admin_user, book_id):
    connection = _connection_or_none(admin_user)

    if connection is None:
        return False, (
            "Administrator access is required or database connection failed."
        )

    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM Books WHERE Book_ID=%s",
            (book_id,)
        )

        if cursor.rowcount == 0:
            return False, "Book not found."

        connection.commit()
        return True, "Book deleted successfully."

    except Error as exc:
        connection.rollback()
        return False, (
            "This book cannot be deleted because it may be linked to borrowing, "
            "waiting-list, favorites, or test-bank records. " + str(exc)
        )

    finally:
        cursor.close()
        connection.close()


# ================= WAITING LIST / HANDOVER =================

def get_admin_waiting_list(admin_user):
    connection = _connection_or_none(admin_user)

    if connection is None:
        return []

    cursor = connection.cursor()

    try:
        # The existing book model owns expiry and queue-promotion rules.
        from modules.book_model import _process_expired_reservations

        _process_expired_reservations(cursor)
        connection.commit()

        cursor.close()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT w.Waiting_ID, w.User_ID, u.Name AS User_Name,
                   u.Email, w.Book_ID, b.Title,
                   w.Request_Date, w.Status, w.Pickup_Deadline
            FROM Waiting_List w
            INNER JOIN Users u ON u.User_ID=w.User_ID
            INNER JOIN Books b ON b.Book_ID=w.Book_ID
            ORDER BY
                CASE w.Status
                    WHEN 'Ready for Pickup' THEN 1
                    WHEN 'Waiting' THEN 2
                    ELSE 3
                END,
                w.Request_Date ASC, w.Waiting_ID ASC
        """)

        return cursor.fetchall()

    except Error as exc:
        connection.rollback()
        print("Admin get waiting list error:", exc)
        return []

    finally:
        cursor.close()
        connection.close()


def mark_waiting_book_collected(admin_user, waiting_id, user_id):
    if not _is_admin(admin_user):
        return "forbidden"

    # collect_waiting_book checks Ready for Pickup and deadline,
    # creates the borrowing row, and marks the waiting-list row Collected.
    # It does not decrement stock again because the copy was reserved earlier.
    return collect_waiting_book(user_id, waiting_id)


# ================= RETURNS =================

def get_active_borrowings(admin_user, search_text=""):
    connection = _connection_or_none(admin_user)

    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)

    try:
        term = f"%{search_text.strip()}%"

        cursor.execute("""
            SELECT br.Borrowing_ID, br.User_ID, u.Name AS User_Name,
                   u.Email, br.Book_ID, b.Title,
                   br.Borrow_Date, br.Due_Date,
                   CASE WHEN br.Due_Date < CURDATE()
                        THEN 'Overdue' ELSE 'On time' END AS Due_Status
            FROM Borrowings br
            INNER JOIN Users u ON u.User_ID=br.User_ID
            INNER JOIN Books b ON b.Book_ID=br.Book_ID
            WHERE br.Status='Borrowed'
              AND (u.Name LIKE %s OR u.Email LIKE %s OR b.Title LIKE %s)
            ORDER BY br.Due_Date ASC, br.Borrowing_ID ASC
        """, (term, term, term))

        return cursor.fetchall()

    except Error as exc:
        print("Admin get active borrowings error:", exc)
        return []

    finally:
        cursor.close()
        connection.close()


def confirm_book_return(admin_user, borrowing_id, user_id):
    if not _is_admin(admin_user):
        return "forbidden"

    # Reuse the established transaction:
    # marks Returned, sets Return_Date, increments availability once,
    # and promotes the next waiting user.
    return return_book(user_id, borrowing_id)


# ================= REPORTS =================

def get_admin_statistics(admin_user):
    connection = _connection_or_none(admin_user)

    if connection is None:
        return None

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                COALESCE(SUM(Total_Copies), 0) AS Total_Copies,
                COALESCE(SUM(Available_Copies), 0) AS Available_Copies
            FROM Books
        """)

        inventory = cursor.fetchone()

        cursor.execute("""
            SELECT
                COALESCE(SUM(Status='Borrowed'), 0) AS Borrowed_Records,
                COALESCE(SUM(Status='Returned'), 0) AS Returned_Records,
                COALESCE(SUM(Status='Borrowed' AND Due_Date < CURDATE()), 0)
                    AS Overdue_Records
            FROM Borrowings
        """)

        borrowing = cursor.fetchone()

        cursor.execute("""
            SELECT
                COALESCE(SUM(Status='Waiting'), 0) AS Waiting_Requests,
                COALESCE(SUM(Status='Ready for Pickup'), 0) AS Ready_For_Pickup,
                COALESCE(SUM(Status='Collected'), 0) AS Collected_Requests,
                COALESCE(SUM(Status='Expired'), 0) AS Expired_Requests,
                COALESCE(SUM(Status='Cancelled'), 0) AS Cancelled_Requests
            FROM Waiting_List
        """)

        waiting = cursor.fetchone()

        return {**inventory, **borrowing, **waiting}

    except Error as exc:
        print("Admin statistics error:", exc)
        return None

    finally:
        cursor.close()
        connection.close()


def get_borrowing_report(admin_user):
    connection = _connection_or_none(admin_user)

    if connection is None:
        return []

    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT br.Borrowing_ID, u.Name AS User_Name, b.Title,
                   br.Borrow_Date, br.Due_Date, br.Return_Date, br.Status,
                   CASE WHEN br.Status='Borrowed' AND br.Due_Date < CURDATE()
                        THEN 'Overdue'
                        WHEN br.Status='Borrowed' THEN 'Borrowed'
                        ELSE 'Returned' END AS Report_Status
            FROM Borrowings br
            INNER JOIN Users u ON u.User_ID=br.User_ID
            INNER JOIN Books b ON b.Book_ID=br.Book_ID
            ORDER BY br.Borrow_Date DESC, br.Borrowing_ID DESC
        """)

        return cursor.fetchall()

    except Error as exc:
        print("Admin borrowing report error:", exc)
        return []

    finally:
        cursor.close()
        connection.close()