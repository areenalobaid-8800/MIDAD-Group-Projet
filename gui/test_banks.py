import tkinter as tk
from tkinter import ttk, messagebox
import os
import webbrowser

from database.connection import create_connection


def get_test_banks():
    connection = create_connection()

    if not connection:
        return []

    try:
        cursor = connection.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM Test_Banks
            ORDER BY Test_Bank_ID
        """)

        return cursor.fetchall()

    except Exception as e:
        print("Error:", e)
        return []

    finally:
        if connection.is_connected():
            cursor.close()
            connection.close()


def open_pdf(file_path):
    if not file_path:
        messagebox.showerror(
            "Error",
            "PDF path not found."
        )
        return

    if not os.path.exists(file_path):
        messagebox.showerror(
            "Error",
            f"PDF file not found:\n{file_path}"
        )
        return

    webbrowser.open(file_path)


def open_test_banks(user):
    
    role = user.get("Role")

    if role not in ["Instructor", "Administrator"]:
        messagebox.showerror(
            "Access Denied",
            "You are not allowed to access Test Banks."
        )
        return

    window = tk.Toplevel()
    window.title("Test Banks")
    window.geometry("1000x700")

    title = tk.Label(
        window,
        text="Test Banks",
        font=("Arial", 18, "bold")
    )
    title.pack(pady=15)

    data = get_test_banks()
    print(data)
    if not data:
        tk.Label(
            window,
            text="No Test Banks Available"
        ).pack(pady=20)
        return
    columns = (
        "ID",
        "Book ID",
        "File Name",
        "Description"
    )

    tree = ttk.Treeview(
        window,
        columns=columns,
        show="headings"
    )

    tree.heading("ID", text="ID")
    tree.heading("Book ID", text="Book ID")
    tree.heading("File Name", text="File Name")
    tree.heading("Description", text="Description")

    tree.column("ID", width=80)
    tree.column("Book ID", width=120)
    tree.column("File Name", width=350)
    tree.column("Description", width=450)

    tree.pack(fill="both", expand=True, padx=10, pady=10)

    for row in data:
        tree.insert(
            "",
            tk.END,
            values=(
                row["Test_Bank_ID"],
                row["Book_ID"],
                row["File_Name"],
                row["Description"]
            )
        ) 
        def open_selected_pdf():
         selected = tree.selection()

         if not selected:
            messagebox.showwarning(
                "Warning",
                "Please select a Test Bank."
            )
            return

         item = tree.item(selected[0])
         test_bank_id = item["values"][0]

         selected_row = next(
            (
              row for row in data
              if row["Test_Bank_ID"] == test_bank_id
            ),
            None
        )

         if not selected_row:
            return

         pdf_path = selected_row["File_Path"]

         if not os.path.exists(pdf_path):
            messagebox.showerror(
                "File Not Found",
                f"PDF file not found:\n{pdf_path}"
            )
            return

         webbrowser.open(pdf_path)

    ttk.Button(
        window,
        text="Open PDF",
        command=open_selected_pdf
    ).pack(pady=10)