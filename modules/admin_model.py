
"""
MIDAD - Administrator Model

Handles administrator book management operations.
"""

from contextlib import contextmanager

from database.connection import create_connection


# ==================================================
# Database Session
# ==================================================

@contextmanager
def _database_session():
    connection = create_connection()

    if connection is None:
        raise ConnectionError("Database connection failed.")

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)
        connection.start_transaction()

        yield cursor

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()

        connection.close()


# ==================================================
# Administrator Authorization
# ==================================================

def _is_admin(cursor, admin_id):

    if type(admin_id) is not int or admin_id <= 0:
        return False

    cursor.execute(
        """
        SELECT Role
        FROM Users
        WHERE User_ID = %s
        """,
        (admin_id,)
    )

    user = cursor.fetchone()

    return (
        user is not None
        and user["Role"] == "Administrator"
    )


# ==================================================
# Inventory Lock
# ==================================================

def _lock_inventory(cursor):

    cursor.execute(
        """
        SELECT Book_ID
        FROM Books
        ORDER BY Book_ID
        FOR UPDATE
        """
    )

    cursor.fetchall()


# ==================================================
# Validation
# ==================================================

def _valid_id(value):

    return type(value) is int and value > 0


def _validate_book_data(
    title,
    author,
    description,
    category_id,
    total_copies,
    cover_image,
    is_academic,
    is_test_bank
):

    if not isinstance(title, str):
        return False

    if not title.strip() or len(title.strip()) > 200:
        return False

    if not isinstance(author, str):
        return False

    if not author.strip() or len(author.strip()) > 150:
        return False

    if description is not None:

        if not isinstance(description, str):
            return False

        if len(description.encode("utf-8")) > 65535:
            return False

    if not _valid_id(category_id):
        return False

    if type(total_copies) is not int:
        return False

    if not 0 <= total_copies <= 2147483647:
        return False

    if cover_image is not None:

        if not isinstance(cover_image, str):
            return False

        if len(cover_image) > 255:
            return False

    if type(is_academic) not in (bool, int):
        return False

    if is_academic not in (0, 1):
        return False

    if type(is_test_bank) not in (bool, int):
        return False

    if is_test_bank not in (0, 1):
        return False

    return True


def _category_exists(cursor, category_id):

    cursor.execute(
        """
        SELECT Category_ID
        FROM Categories
        WHERE Category_ID = %s
        """,
        (category_id,)
    )

    return cursor.fetchone() is not None


# ==================================================
# Get Administrator Categories
# ==================================================

def get_admin_categories(admin_id):

    try:

        with _database_session() as cursor:

            if not _is_admin(cursor, admin_id):
                return []

            cursor.execute(
                """
                SELECT Category_ID, Category_Name
                FROM Categories
                ORDER BY Category_Name
                """
            )

            return cursor.fetchall()

    except Exception as error:

        print("Get categories error:", error)
        return []


# ==================================================
# Get All Books
# ==================================================

def get_admin_books(
    admin_id,
    search_text="",
    test_banks_only=False
):

    try:

        if not isinstance(search_text, str):
            return []

        with _database_session() as cursor:

            if not _is_admin(cursor, admin_id):
                return []

            query = """
                SELECT
                    B.Book_ID,
                    B.Title,
                    B.Author,
                    B.Description,
                    B.Category_ID,
                    C.Category_Name,
                    B.Total_Copies,
                    B.Available_Copies,
                    B.Cover_Image,
                    B.Is_Academic,
                    CASE
                        WHEN T.Test_Bank_ID IS NOT NULL
                        THEN 1
                        ELSE 0
                    END AS Is_Test_Bank

                FROM Books B

                JOIN Categories C
                    ON B.Category_ID = C.Category_ID

                LEFT JOIN Test_Banks T
                    ON B.Book_ID = T.Book_ID

                WHERE 1 = 1
            """

            parameters = []

            if search_text.strip():

                query += """
                    AND LOCATE(
                        LOWER(%s),
                        LOWER(B.Title)
                    ) > 0
                """

                parameters.append(search_text.strip())

            if test_banks_only:

                query += """
                    AND T.Test_Bank_ID IS NOT NULL
                """

            query += " ORDER BY B.Title, B.Book_ID"

            cursor.execute(
                query,
                tuple(parameters)
            )

            return cursor.fetchall()

    except Exception as error:

        print("Get admin books error:", error)
        return []


# ==================================================
# Get Book Details
# ==================================================

def get_admin_book_details(admin_id, book_id):

    try:

        if not _valid_id(book_id):
            return None

        with _database_session() as cursor:

            if not _is_admin(cursor, admin_id):
                return None

            cursor.execute(
                """
                SELECT
                    B.*,
                    C.Category_Name,
                    CASE
                        WHEN T.Test_Bank_ID IS NOT NULL
                        THEN 1
                        ELSE 0
                    END AS Is_Test_Bank

                FROM Books B

                JOIN Categories C
                    ON B.Category_ID = C.Category_ID

                LEFT JOIN Test_Banks T
                    ON B.Book_ID = T.Book_ID

                WHERE B.Book_ID = %s
                """,
                (book_id,)
            )

            return cursor.fetchone()

    except Exception as error:

        print("Get book details error:", error)
        return None


# ==================================================
# Add Book / Test Bank
# ==================================================

def add_book(
    admin_id,
    title,
    author,
    description,
    category_id,
    total_copies,
    cover_image=None,
    is_academic=False,
    is_test_bank=False
):

    try:

        with _database_session() as cursor:

            if not _is_admin(cursor, admin_id):
                return "access_denied"

            if not _validate_book_data(
                title,
                author,
                description,
                category_id,
                total_copies,
                cover_image,
                is_academic,
                is_test_bank
            ):
                return "invalid_data"

            _lock_inventory(cursor)

            if not _category_exists(
                cursor,
                category_id
            ):
                return "invalid_category"

            if is_test_bank:
                is_academic = True

            cursor.execute(
                """
                INSERT INTO Books (
                    Title,
                    Author,
                    Description,
                    Category_ID,
                    Total_Copies,
                    Available_Copies,
                    Cover_Image,
                    Is_Academic
                )

                VALUES (
                    %s, %s, %s, %s,
                    %s, %s, %s, %s
                )
                """,
                (
                    title.strip(),
                    author.strip(),
                    description,
                    category_id,
                    total_copies,
                    total_copies,
                    cover_image,
                    int(is_academic)
                )
            )

            book_id = cursor.lastrowid

            if is_test_bank:

                cursor.execute(
                    """
                    INSERT INTO Test_Banks (Book_ID)
                    VALUES (%s)
                    """,
                    (book_id,)
                )

            return "success"

    except Exception as error:

        print("Add book error:", error)
        return "error"


# ==================================================
# Update Book / Test Bank
# ==================================================

def update_book(
    admin_id,
    book_id,
    title,
    author,
    description,
    category_id,
    total_copies,
    cover_image=None,
    is_academic=False
):

    try:

        with _database_session() as cursor:

            if not _is_admin(cursor, admin_id):
                return "access_denied"

            if not _valid_id(book_id):
                return "invalid_data"

            if not _validate_book_data(
                title,
                author,
                description,
                category_id,
                total_copies,
                cover_image,
                is_academic,
                False
            ):
                return "invalid_data"

            _lock_inventory(cursor)

            cursor.execute(
                """
                SELECT
                    Book_ID,
                    Total_Copies,
                    Available_Copies

                FROM Books

                WHERE Book_ID = %s

                FOR UPDATE
                """,
                (book_id,)
            )

            book = cursor.fetchone()

            if book is None:
                return "not_found"

            if not _category_exists(
                cursor,
                category_id
            ):
                return "invalid_category"

            # Count active borrowings.

            cursor.execute(
                """
                SELECT COUNT(*) AS Borrowed_Count
                FROM Borrowings
                WHERE Book_ID = %s
                AND Status = 'Borrowed'
                """,
                (book_id,)
            )

            borrowed_count = cursor.fetchone()[
                "Borrowed_Count"
            ]

            # Count reserved copies.

            cursor.execute(
                """
                SELECT COUNT(*) AS Reserved_Count
                FROM Waiting_List
                WHERE Book_ID = %s
                AND Status = 'Ready for Pickup'
                """,
                (book_id,)
            )

            reserved_count = cursor.fetchone()[
                "Reserved_Count"
            ]

            occupied_copies = (
                borrowed_count + reserved_count
            )

            # Verify existing inventory.

            if book["Total_Copies"] != (
                book["Available_Copies"]
                + occupied_copies
            ):
                return "inventory_error"

            # Prevent invalid reduction of stock.

            if total_copies < occupied_copies:
                return "insufficient_copies"

            new_available_copies = (
                total_copies - occupied_copies
            )

            # Check whether this is a Test Bank.

            cursor.execute(
                """
                SELECT Test_Bank_ID
                FROM Test_Banks
                WHERE Book_ID = %s
                """,
                (book_id,)
            )

            is_test_bank = (
                cursor.fetchone() is not None
            )

            if is_test_bank:
                is_academic = True

            cursor.execute(
                """
                UPDATE Books

                SET
                    Title = %s,
                    Author = %s,
                    Description = %s,
                    Category_ID = %s,
                    Total_Copies = %s,
                    Available_Copies = %s,
                    Cover_Image = %s,
                    Is_Academic = %s

                WHERE Book_ID = %s
                """,
                (
                    title.strip(),
                    author.strip(),
                    description,
                    category_id,
                    total_copies,
                    new_available_copies,
                    cover_image,
                    int(is_academic),
                    book_id
                )
            )

        # Refresh waiting reservations after committing
        # the inventory update.

        from modules.book_model import (
            process_expired_reservations
        )

        refresh_result = process_expired_reservations()

        if refresh_result != "success":
            return "updated_refresh_failed"

        return "success"

    except Exception as error:

        print("Update book error:", error)
        return "error"


# ==================================================
# Delete Book / Test Bank
# ==================================================

def delete_book(admin_id, book_id):

    try:

        with _database_session() as cursor:

            if not _is_admin(cursor, admin_id):
                return "access_denied"

            if not _valid_id(book_id):
                return "invalid_data"

            _lock_inventory(cursor)

            cursor.execute(
                """
                SELECT
                    Book_ID,
                    Total_Copies,
                    Available_Copies

                FROM Books

                WHERE Book_ID = %s

                FOR UPDATE
                """,
                (book_id,)
            )

            book = cursor.fetchone()

            if book is None:
                return "not_found"

            # Prevent deletion of borrowed books.

            cursor.execute(
                """
                SELECT COUNT(*) AS Record_Count
                FROM Borrowings
                WHERE Book_ID = %s
                AND Status = 'Borrowed'
                """,
                (book_id,)
            )

            if cursor.fetchone()["Record_Count"] > 0:
                return "active_borrowings"

            # Prevent deletion of waiting or reserved books.

            cursor.execute(
                """
                SELECT COUNT(*) AS Record_Count
                FROM Waiting_List
                WHERE Book_ID = %s
                AND Status IN (
                    'Waiting',
                    'Ready for Pickup'
                )
                """,
                (book_id,)
            )

            if cursor.fetchone()["Record_Count"] > 0:
                return "active_waiting_list"

            # Verify inventory before deletion.

            if (
                book["Total_Copies"]
                != book["Available_Copies"]
            ):
                return "inventory_error"

            # Preserve historical borrowing records.

            cursor.execute(
                """
                SELECT COUNT(*) AS Record_Count
                FROM Borrowings
                WHERE Book_ID = %s
                """,
                (book_id,)
            )

            if cursor.fetchone()["Record_Count"] > 0:
                return "borrowing_history_exists"

            # Preserve historical waiting records.

            cursor.execute(
                """
                SELECT COUNT(*) AS Record_Count
                FROM Waiting_List
                WHERE Book_ID = %s
                """,
                (book_id,)
            )

            if cursor.fetchone()["Record_Count"] > 0:
                return "waiting_history_exists"

            # Remove favorite references to this book.

            cursor.execute(
                """
                DELETE FROM Favorites
                WHERE Book_ID = %s
                """,
                (book_id,)
            )

            # Test Banks are deleted automatically
            # through ON DELETE CASCADE.

            cursor.execute(
                """
                DELETE FROM Books
                WHERE Book_ID = %s
                """,
                (book_id,)
            )

            if cursor.rowcount != 1:
                raise RuntimeError(
                    "Book deletion failed."
                )

            return "success"

    except Exception as error:

        print("Delete book error:", error)
        return "error"
