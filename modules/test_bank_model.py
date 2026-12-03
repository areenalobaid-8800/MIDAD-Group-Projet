import json
import os
import platform
import subprocess
from mysql.connector import Error
from database.connection import create_connection


ALLOWED_VIEW_ROLES = ("Student", "Instructor", "Administrator")
ALLOWED_MANAGE_ROLES = ("Instructor", "Administrator")
ALLOWED_PUBLISH_ROLES = ("Instructor",)

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PUBLISH_STATE_FILE = os.path.join(PROJECT_ROOT, "database", ".published_test_banks.json")


def can_view_test_banks(user):
    """Verify role inside model logic."""
    return isinstance(user, dict) and user.get("Role") in ALLOWED_VIEW_ROLES

def can_access_test_banks(user):
    """Backward-compatible wrapper for test bank access checks."""
    return can_view_test_banks(user)

def can_manage_all_test_banks(user):
    """Instructors and Administrators can view all academic Test Banks."""
    return isinstance(user, dict) and user.get("Role") in ALLOWED_MANAGE_ROLES


def can_publish_test_banks(user):
    """Only Instructors can publish Test Banks."""
    return isinstance(user, dict) and user.get("Role") in ALLOWED_PUBLISH_ROLES


def resolve_test_bank_path(file_path):
    """Resolve relative paths safely against the project root."""
    if not file_path or not str(file_path).strip():
        return None

    clean_path = str(file_path).strip()
    if os.path.isabs(clean_path):
        return clean_path

    return os.path.join(PROJECT_ROOT, clean_path)


def _load_local_published_ids():
    if not os.path.isfile(PUBLISH_STATE_FILE):
        return set()
    try:
        with open(PUBLISH_STATE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {int(x) for x in data if str(x).isdigit()}
    except Exception:
        return set()


def _save_local_published_ids(ids_set):
    os.makedirs(os.path.dirname(PUBLISH_STATE_FILE), exist_ok=True)
    with open(PUBLISH_STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(int(x) for x in ids_set), f)


def _has_is_published_column(cursor):
    cursor.execute("SHOW COLUMNS FROM Test_Banks LIKE %s", ("Is_Published",))
    return cursor.fetchone() is not None


def get_published_test_bank_ids():
    """Return set of published Test_Bank_IDs from DB column if present, else local fallback."""
    published_ids = _load_local_published_ids()
    connection = create_connection()
    if connection is None:
        return published_ids

    cursor = connection.cursor(dictionary=True)
    try:
        if _has_is_published_column(cursor):
            cursor.execute(
                "SELECT Test_Bank_ID FROM Test_Banks WHERE Is_Published = %s",
                (True,)
            )
            db_ids = {int(r["Test_Bank_ID"]) for r in cursor.fetchall()}
            return db_ids
        return published_ids
    except Error:
        return published_ids
    finally:
        cursor.close()
        connection.close()


def get_academic_test_banks(user):
    """
    Fetch Test Banks linked to academic books using parameterized SQL.
    - Student: sees ONLY published Test Banks.
    - Instructor / Administrator: sees all academic Test Banks with publish status.
    """
    if not can_view_test_banks(user):
        return None, "Access denied: Unauthorized role."

    role = user.get("Role")
    published_ids = get_published_test_bank_ids()

    connection = create_connection()
    if connection is None:
        return None, "Database connection failed."

    cursor = connection.cursor(dictionary=True)
    try:
        has_db_col = _has_is_published_column(cursor)
        select_pub = ", tb.Is_Published" if has_db_col else ""

        query = f"""
            SELECT
                tb.Test_Bank_ID,
                tb.Book_ID,
                b.Title AS Book_Title,
                b.Author AS Book_Author,
                tb.File_Name,
                tb.File_Path,
                tb.Description,
                tb.Upload_Date
                {select_pub}
            FROM Test_Banks AS tb
            INNER JOIN Books AS b
                ON tb.Book_ID = b.Book_ID
            WHERE b.Is_Academic = %s
        """
        params = [True]

        if role == "Student":
            if has_db_col:
                query += " AND tb.Is_Published = %s"
                params.append(True)
            else:
                if not published_ids:
                    return [], None
                placeholders = ", ".join(["%s"] * len(published_ids))
                query += f" AND tb.Test_Bank_ID IN ({placeholders})"
                params.extend(sorted(published_ids))

        query += " ORDER BY b.Title ASC, tb.Test_Bank_ID ASC"
        cursor.execute(query, tuple(params))
        rows = cursor.fetchall()

        for row in rows:
            tb_id = int(row["Test_Bank_ID"])
            if has_db_col:
                row["Is_Published"] = bool(row.get("Is_Published"))
            else:
                row["Is_Published"] = tb_id in published_ids

        return rows, None
    except Error as err:
        print("Get Academic Test Banks Error:", err)
        return None, "An error occurred while loading Test Banks."
    finally:
        cursor.close()
        connection.close()


def open_test_bank_file(user, file_path):
    """Validate permissions and file existence before opening."""
    if not can_view_test_banks(user):
        return False, "Access denied: You do not have permission to open Test Bank files."

    full_path = resolve_test_bank_path(file_path)
    if not full_path:
        return False, "File path is missing or invalid."

    if not os.path.isfile(full_path):
        return False, f"PDF file not found: {file_path}"

    try:
        system = platform.system()
        if system == "Windows":
            os.startfile(full_path)
        elif system == "Darwin":
            subprocess.Popen(["open", full_path])
        else:
            subprocess.Popen(["xdg-open", full_path])
        return True, f"Opened file: {os.path.basename(full_path)}"
    except Exception as err:
        print("Open Test Bank File Error:", err)
        return False, f"Unable to open file:\n{err}"


def publish_test_bank(user, test_bank_id):
    """Publish a Test Bank (updates DB Is_Published column if present, else saves state)."""
    if not can_publish_test_banks(user):
        return False, "Access denied: Only instructors can publish Test Banks."

    if not test_bank_id:
        return False, "Please select a valid Test Bank."

    tb_id = int(test_bank_id)
    connection = create_connection()

    if connection is not None:
        cursor = connection.cursor()
        try:
            if _has_is_published_column(cursor):
                cursor.execute(
                    "UPDATE Test_Banks SET Is_Published = %s WHERE Test_Bank_ID = %s",
                    (True, tb_id)
                )
                connection.commit()
                return True, f"Test Bank #{tb_id} published in database."
        except Error as err:
            print("Publish Test Bank DB Error:", err)
        finally:
            cursor.close()
            connection.close()

    ids_set = _load_local_published_ids()
    ids_set.add(tb_id)
    _save_local_published_ids(ids_set)
    return True, f"Test Bank #{tb_id} published."