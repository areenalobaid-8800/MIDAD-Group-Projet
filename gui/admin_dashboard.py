import tkinter as tk
from tkinter import ttk, messagebox

from modules.admin_model import (
    get_admin_books, get_categories, save_book, delete_book,
    get_admin_waiting_list, mark_waiting_book_collected,
    get_active_borrowings, confirm_book_return,
    get_admin_statistics, get_borrowing_report
)
from modules.user_model import (
    get_all_users, get_user_counts, add_user, update_user, delete_user
)


NAVY = "#172B4D"
TEAL = "#2D8C87"
LIGHT_TEAL = "#E8F5F4"
BG = "#F5F7FA"
WHITE = "#FFFFFF"
TEXT = "#263238"
GRAY = "#7A8793"
BORDER = "#E1E7ED"


def open_admin_dashboard(user):
    if not isinstance(user, dict) or user.get("Role") != "Administrator":
        messagebox.showerror("Access Denied", "Administrator access is required.")
        return
    root = tk.Tk()
    root.title("MIDAD | Administrator Dashboard")
    root.geometry("1200x780")
    root.minsize(1050, 700)
    root.configure(bg=BG)

    style = ttk.Style()

    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.layout("Hidden.TNotebook", [])

    style.configure(
        "Treeview",
        rowheight=30,
        font=("Arial", 9),
        background=WHITE,
        fieldbackground=WHITE,
        foreground=TEXT
    )

    style.configure(
        "Treeview.Heading",
        font=("Arial", 9, "bold"),
        background=LIGHT_TEAL,
        foreground=NAVY
    )

    # ================= SIDEBAR =================

    sidebar = tk.Frame(root, bg=NAVY, width=235)
    sidebar.pack(side="left", fill="y")
    sidebar.pack_propagate(False)

    tk.Label(
        sidebar,
        text="MIDAD",
        font=("Arial", 25, "bold"),
        bg=NAVY,
        fg=WHITE
    ).pack(pady=(35, 5))

    tk.Label(
        sidebar,
        text="SMART UNIVERSITY LIBRARY",
        font=("Arial", 8),
        bg=NAVY,
        fg="#B8C7D9"
    ).pack(pady=(0, 30))

    tk.Label(
        sidebar,
        text="ADMINISTRATION",
        font=("Arial", 9, "bold"),
        bg=NAVY,
        fg="#B8C7D9"
    ).pack(anchor="w", padx=22, pady=(5, 12))

    # ================= MAIN CONTENT =================

    main_content = tk.Frame(root, bg=BG)
    main_content.pack(side="left", fill="both", expand=True)

    # ================= HEADER =================

    header = tk.Frame(main_content, bg=WHITE, height=90)
    header.pack(fill="x")
    header.pack_propagate(False)

    tk.Label(
        header,
        text="Administrator Dashboard",
        font=("Arial", 17, "bold"),
        bg=WHITE,
        fg=NAVY
    ).pack(side="left", padx=30)

    tk.Label(
        header,
        text=f"Welcome, {user.get('Name', 'Administrator')}",
        font=("Arial", 11, "bold"),
        bg=WHITE,
        fg=NAVY
    ).pack(side="right", padx=30)

    # ================= PAGE AREA =================

    page_area = tk.Frame(main_content, bg=BG)
    page_area.pack(fill="both", expand=True, padx=35, pady=25)

    dashboard_page = tk.Frame(page_area, bg=BG)

    notebook = ttk.Notebook(
        page_area,
        style="Hidden.TNotebook"
    )

    # ---------- Shared helpers ----------

    def make_table(parent, columns, headings, widths=None):
        frame = tk.Frame(parent, bg=BG)
        frame.pack(fill="both", expand=True, padx=12, pady=10)

        tree = ttk.Treeview(
            frame, columns=columns, show="headings", selectmode="browse"
        )

        for index, (column, heading) in enumerate(zip(columns, headings)):
            tree.heading(column, text=heading)
            width = widths[index] if widths else 130
            tree.column(column, width=width, minwidth=70, anchor="w")

        yscroll = ttk.Scrollbar(
            frame, orient="vertical", command=tree.yview
        )
        xscroll = ttk.Scrollbar(
            frame, orient="horizontal", command=tree.xview
        )

        tree.configure(
            yscrollcommand=yscroll.set,
            xscrollcommand=xscroll.set
        )

        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")

        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        return tree

    def clear_tree(tree):
        for item in tree.get_children():
            tree.delete(item)

    def button(parent, text, command, primary=False):
        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=TEAL if primary else WHITE,
            fg=WHITE if primary else TEXT,
            activebackground=TEAL,
            activeforeground=WHITE,
            relief="flat",
            padx=13,
            pady=7,
            font=("Arial", 9, "bold"),
            cursor="hand2"
        )

    # ================= BOOKS TAB =================

    books_tab = tk.Frame(notebook, bg=BG)
    notebook.add(books_tab, text="Book Management")

    books_toolbar = tk.Frame(books_tab, bg=BG)
    books_toolbar.pack(fill="x", padx=12, pady=(12, 0))

    tk.Label(
        books_toolbar, text="Search books:", bg=BG, fg=TEXT
    ).pack(side="left")

    book_search = tk.StringVar()

    search_entry = ttk.Entry(
        books_toolbar, textvariable=book_search, width=32
    )
    search_entry.pack(side="left", padx=8)

    books_tree = make_table(
        books_tab,
        ("id", "title", "author", "category", "total", "available", "academic"),
        ("ID", "Title", "Author", "Category", "Total Copies", "Available", "Academic"),
        (55, 260, 170, 140, 100, 100, 90)
    )

    def refresh_books():
        clear_tree(books_tree)

        for book in get_admin_books(user, book_search.get()):
            books_tree.insert("", "end", values=(
                book["Book_ID"],
                book["Title"],
                book["Author"],
                book.get("Category_Name") or "",
                book["Total_Copies"],
                book["Available_Copies"],
                "Yes" if book.get("Is_Academic") else "No"
            ))

    def open_book_form(book=None):
        categories = get_categories(user)

        if not categories:
            messagebox.showerror(
                "Categories Unavailable",
                "No categories were found or the database is unavailable."
            )
            return

        dialog = tk.Toplevel(root)
        dialog.title("Edit Book" if book else "Add Book")
        dialog.configure(bg=BG)
        dialog.resizable(False, False)
        dialog.transient(root)
        dialog.grab_set()

        body = tk.Frame(dialog, bg=BG, padx=20, pady=18)
        body.pack(fill="both", expand=True)

        fields = {}

        labels = [
            ("Title", "Title"),
            ("Author", "Author"),
            ("Description", "Description"),
            ("Total copies", "Total_Copies"),
            ("Available copies", "Available_Copies"),
            ("Cover image path (optional)", "Cover_Image")
        ]

        initial = {
            "Title": book.get("Title", "") if book else "",
            "Author": book.get("Author", "") if book else "",
            "Description": book.get("Description", "") if book else "",
            "Total_Copies": book.get("Total_Copies", 0) if book else 0,
            "Available_Copies": book.get("Available_Copies", 0) if book else 0,
            "Cover_Image": book.get("Cover_Image", "") if book else ""
        }

        for row, (label, key) in enumerate(labels):
            tk.Label(
                body, text=label, bg=BG, fg=TEXT
            ).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=6)

            entry = ttk.Entry(body, width=42)
            entry.grid(row=row, column=1, pady=6)
            entry.insert(0, str(initial[key] or ""))
            fields[key] = entry

        category_names = [c["Category_Name"] for c in categories]
        category_map = {
            c["Category_Name"]: c["Category_ID"] for c in categories
        }

        category_label = tk.Label(
            body, text="Category", bg=BG, fg=TEXT
        )
        category_label.grid(
            row=len(labels), column=0, sticky="w", pady=6
        )

        category_box = ttk.Combobox(
            body,
            values=category_names,
            state="readonly",
            width=39
        )
        category_box.grid(row=len(labels), column=1, pady=6)

        selected_category = None

        if book:
            selected_category = next(
                (
                    c["Category_Name"] for c in categories
                    if c["Category_ID"] == book["Category_ID"]
                ),
                None
            )

        category_box.set(selected_category or category_names[0])

        academic_var = tk.BooleanVar(
            value=bool(book.get("Is_Academic")) if book else False
        )

        tk.Checkbutton(
            body,
            text="Academic book",
            variable=academic_var,
            bg=BG,
            fg=TEXT,
            activebackground=BG
        ).grid(
            row=len(labels) + 1, column=1, sticky="w", pady=7
        )

        def save():
            success, message = save_book(
                user,
                book["Book_ID"] if book else None,
                fields["Title"].get(),
                fields["Author"].get(),
                fields["Description"].get(),
                category_map.get(category_box.get()),
                fields["Total_Copies"].get(),
                fields["Available_Copies"].get(),
                fields["Cover_Image"].get(),
                academic_var.get()
            )

            if success:
                messagebox.showinfo("Saved", message, parent=dialog)
                dialog.destroy()
                refresh_books()
                refresh_reports()
            else:
                messagebox.showerror(
                    "Could Not Save", message, parent=dialog
                )

        button(body, "Save Book", save, primary=True).grid(
            row=len(labels) + 2, column=1, sticky="e", pady=(12, 0)
        )

    def selected_book():
        selection = books_tree.selection()

        if not selection:
            messagebox.showwarning(
                "Select a Book", "Please select a book first."
            )
            return None

        book_id = books_tree.item(selection[0], "values")[0]

        return next(
            (
                b for b in get_admin_books(user)
                if str(b["Book_ID"]) == str(book_id)
            ),
            None
        )

    def edit_book():
        book = selected_book()

        if book:
            open_book_form(book)

    def remove_book():
        selection = books_tree.selection()

        if not selection:
            messagebox.showwarning(
                "Select a Book", "Please select a book first."
            )
            return

        values = books_tree.item(selection[0], "values")

        if not messagebox.askyesno(
            "Confirm Deletion",
            f"Delete '{values[1]}'? This is only possible if no records reference it."
        ):
            return

        success, message = delete_book(user, values[0])

        if success:
            messagebox.showinfo("Deleted", message)
            refresh_books()
            refresh_reports()
        else:
            messagebox.showerror("Cannot Delete", message)

    book_actions = tk.Frame(books_tab, bg=BG)
    book_actions.pack(fill="x", padx=12, pady=(0, 12))

    button(
        book_actions, "Add Book",
        lambda: open_book_form(), True
    ).pack(side="left", padx=4)

    button(
        book_actions, "Edit Selected", edit_book
    ).pack(side="left", padx=4)

    button(
        book_actions, "Delete Selected", remove_book
    ).pack(side="left", padx=4)

    button(
        book_actions, "Refresh", refresh_books
    ).pack(side="right", padx=4)

    book_search.trace_add("write", lambda *_: refresh_books())

    # ================= WAITING LIST TAB =================

    waiting_tab = tk.Frame(notebook, bg=BG)
    notebook.add(waiting_tab, text="Waiting List")

    tk.Label(
        waiting_tab,
        text=(
            "Ready for Pickup entries have already reserved a copy. "
            "Confirm collection only after the book is physically handed to the student."
        ),
        bg=BG,
        fg=TEXT,
        wraplength=1100,
        justify="left"
    ).pack(anchor="w", padx=14, pady=(14, 0))

    waiting_tree = make_table(
        waiting_tab,
        ("id", "student", "email", "book", "request", "status", "deadline"),
        ("Request ID", "Student", "Email", "Book", "Request Date", "Status", "Pickup Deadline"),
        (85, 160, 190, 230, 150, 145, 160)
    )

    def refresh_waiting():
        clear_tree(waiting_tree)

        for item in get_admin_waiting_list(user):
            waiting_tree.insert("", "end", values=(
                item["Waiting_ID"],
                item["User_Name"],
                item["Email"],
                item["Title"],
                item["Request_Date"],
                item["Status"],
                item["Pickup_Deadline"] or ""
            ))

    def collect_selected():
        selection = waiting_tree.selection()

        if not selection:
            messagebox.showwarning(
                "Select a Request",
                "Please select a waiting-list request."
            )
            return

        values = waiting_tree.item(selection[0], "values")

        if values[5] != "Ready for Pickup":
            messagebox.showwarning(
                "Not Ready",
                "Only requests with status 'Ready for Pickup' can be collected."
            )
            return

        if not messagebox.askyesno(
            "Confirm Handover",
            f"Confirm that '{values[3]}' was physically handed to {values[1]}?"
        ):
            return

        request_id = values[0]
        rows = get_admin_waiting_list(user)

        request = next(
            (
                r for r in rows
                if str(r["Waiting_ID"]) == str(request_id)
            ),
            None
        )

        if request is None:
            messagebox.showerror(
                "Request Not Found",
                "Refresh the waiting list and try again."
            )
            return

        result = mark_waiting_book_collected(
            user, request_id, request["User_ID"]
        )

        if result == "success":
            messagebox.showinfo(
                "Handover Recorded",
                "The request is marked Collected and a borrowing record was created."
            )

        elif result == "not_ready":
            messagebox.showwarning(
                "Request Expired",
                "This request is no longer ready for pickup."
            )

        elif result == "already_borrowed":
            messagebox.showwarning(
                "Already Borrowed",
                "This student already has an active borrowing for this book."
            )

        else:
            messagebox.showerror(
                "Handover Failed",
                f"Could not record the handover. Result: {result}"
            )

        refresh_waiting()
        refresh_returns()
        refresh_reports()

    waiting_actions = tk.Frame(waiting_tab, bg=BG)
    waiting_actions.pack(fill="x", padx=12, pady=(0, 12))

    button(
        waiting_actions, "Confirm Physical Handover",
        collect_selected, True
    ).pack(side="left", padx=4)

    button(
        waiting_actions, "Refresh", refresh_waiting
    ).pack(side="right", padx=4)

    # ================= RETURNS TAB =================

    returns_tab = tk.Frame(notebook, bg=BG)
    notebook.add(returns_tab, text="Borrowings / Returns")

    returns_toolbar = tk.Frame(returns_tab, bg=BG)
    returns_toolbar.pack(fill="x", padx=12, pady=(12, 0))

    tk.Label(
        returns_toolbar, text="Search:", bg=BG, fg=TEXT
    ).pack(side="left")

    return_search = tk.StringVar()

    ttk.Entry(
        returns_toolbar, textvariable=return_search, width=34
    ).pack(side="left", padx=8)

    returns_tree = make_table(
        returns_tab,
        ("id", "student", "email", "book", "borrow", "due", "status"),
        ("Borrowing ID", "Student", "Email", "Book", "Borrow Date", "Due Date", "Due Status"),
        (100, 160, 190, 250, 120, 120, 120)
    )

    def refresh_returns():
        clear_tree(returns_tree)

        for item in get_active_borrowings(user, return_search.get()):
            returns_tree.insert("", "end", values=(
                item["Borrowing_ID"],
                item["User_Name"],
                item["Email"],
                item["Title"],
                item["Borrow_Date"],
                item["Due_Date"],
                item["Due_Status"]
            ))

    def confirm_return():
        selection = returns_tree.selection()

        if not selection:
            messagebox.showwarning(
                "Select a Borrowing",
                "Please select an active borrowing."
            )
            return

        values = returns_tree.item(selection[0], "values")
        borrowing_id = values[0]

        rows = get_active_borrowings(user)

        borrowing = next(
            (
                r for r in rows
                if str(r["Borrowing_ID"]) == str(borrowing_id)
            ),
            None
        )

        if borrowing is None:
            messagebox.showwarning(
                "Already Processed",
                "This borrowing is no longer active."
            )
            refresh_returns()
            return

        if not messagebox.askyesno(
            "Confirm Return",
            f"Confirm that '{values[3]}' was returned by {values[1]}?"
        ):
            return

        result = confirm_book_return(
            user, borrowing_id, borrowing["User_ID"]
        )

        if result == "success":
            messagebox.showinfo(
                "Return Recorded",
                "The book return was recorded successfully."
            )

        elif result == "not_found":
            messagebox.showwarning(
                "Not Active",
                "This borrowing was already returned or not found."
            )

        else:
            messagebox.showerror(
                "Return Failed",
                f"Could not process the return. Result: {result}"
            )

        refresh_returns()
        refresh_waiting()
        refresh_reports()
        refresh_books()

    return_actions = tk.Frame(returns_tab, bg=BG)
    return_actions.pack(fill="x", padx=12, pady=(0, 12))

    button(
        return_actions, "Confirm Book Return",
        confirm_return, True
    ).pack(side="left", padx=4)

    button(
        return_actions, "Refresh", refresh_returns
    ).pack(side="right", padx=4)

    return_search.trace_add("write", lambda *_: refresh_returns())

    # ================= REPORTS TAB =================

    reports_tab = tk.Frame(notebook, bg=BG)
    notebook.add(reports_tab, text="Reports & Statistics")

    stats_frame = tk.Frame(reports_tab, bg=BG)
    stats_frame.pack(fill="x", padx=12, pady=14)

    stat_labels = [
        ("Total inventory copies", "Total_Copies"),
        ("Available copies", "Available_Copies"),
        ("Active borrowings", "Borrowed_Records"),
        ("Returned records", "Returned_Records"),
        ("Overdue records", "Overdue_Records"),
        ("Waiting requests", "Waiting_Requests"),
        ("Ready for pickup", "Ready_For_Pickup"),
        ("Collected requests", "Collected_Requests"),
    ]

    stat_values = {}

    for index, (caption, key) in enumerate(stat_labels):
        card = tk.Frame(
            stats_frame,
            bg=WHITE,
            highlightbackground="#E5EAEE",
            highlightthickness=1,
            padx=12,
            pady=10
        )

        card.grid(
            row=index // 4,
            column=index % 4,
            sticky="nsew",
            padx=5,
            pady=5
        )

        tk.Label(
            card,
            text=caption.upper(),
            bg=WHITE,
            fg=GRAY,
            font=("Arial", 8, "bold")
        ).pack(anchor="w")

        value_label = tk.Label(
            card,
            text="—",
            bg=WHITE,
            fg=NAVY,
            font=("Arial", 21, "bold")
        )
        value_label.pack(anchor="w", pady=(5, 0))

        stat_values[key] = value_label

    for column in range(4):
        stats_frame.columnconfigure(column, weight=1)

    tk.Label(
        reports_tab,
        text="Borrowing report",
        bg=BG,
        fg=TEXT,
        font=("Arial", 11, "bold")
    ).pack(anchor="w", padx=16, pady=(8, 0))

    report_tree = make_table(
        reports_tab,
        ("id", "student", "book", "borrow", "due", "return", "status"),
        ("ID", "Student", "Book", "Borrow Date", "Due Date", "Return Date", "Status"),
        (65, 160, 250, 120, 120, 120, 120)
    )

    def refresh_reports():
        stats = get_admin_statistics(user)

        if stats is not None:
            for key, label in stat_values.items():
                label.config(text=str(stats.get(key, 0)))

        clear_tree(report_tree)

        for item in get_borrowing_report(user):
            report_tree.insert("", "end", values=(
                item["Borrowing_ID"],
                item["User_Name"],
                item["Title"],
                item["Borrow_Date"],
                item["Due_Date"],
                item["Return_Date"] or "",
                item["Report_Status"]
            ))

    reports_actions = tk.Frame(reports_tab, bg=BG)
    reports_actions.pack(fill="x", padx=12, pady=(0, 10))

    button(
        reports_actions, "Refresh Reports",
        refresh_reports, True
    ).pack(side="right")

    # ================= USER MANAGEMENT TAB =================

    users_tab = tk.Frame(notebook, bg=BG)
    notebook.add(users_tab, text="User Management")

    user_toolbar = tk.Frame(users_tab, bg=BG)
    user_toolbar.pack(fill="x", padx=12, pady=(12, 0))

    tk.Label(
        user_toolbar, text="Search users:", bg=BG, fg=TEXT
    ).pack(side="left")

    user_search = tk.StringVar()

    ttk.Entry(
        user_toolbar, textvariable=user_search, width=34
    ).pack(side="left", padx=8)

    user_tree = make_table(
        users_tab,
        ("id", "name", "email", "role"),
        ("User ID", "Name", "Email", "Role"),
        (90, 240, 300, 150)
    )

    def refresh_users():
        clear_tree(user_tree)

        for item in get_all_users(user, user_search.get()):
            user_tree.insert("", "end", values=(
                item["User_ID"],
                item["Name"],
                item["Email"],
                item["Role"]
            ))

    def open_user_form(row=None):
        dialog = tk.Toplevel(root)
        dialog.title("Edit User" if row else "Add User")
        dialog.configure(bg=BG)
        dialog.resizable(False, False)
        dialog.transient(root)
        dialog.grab_set()

        body = tk.Frame(dialog, bg=BG, padx=20, pady=18)
        body.pack(fill="both", expand=True)

        existing = {
            "Name": row["Name"] if row else "",
            "Email": row["Email"] if row else "",
            "Role": row["Role"] if row else "Student"
        }

        entries = {}

        for index, (caption, key) in enumerate((
            ("Name", "Name"),
            ("Email", "Email"),
            ("Password", "Password")
        )):
            tk.Label(
                body, text=caption, bg=BG, fg=TEXT
            ).grid(
                row=index, column=0, sticky="w",
                padx=(0, 12), pady=7
            )

            entry = ttk.Entry(
                body, width=36,
                show="*" if key == "Password" else ""
            )
            entry.grid(row=index, column=1, pady=7)

            if key != "Password":
                entry.insert(0, existing[key])

            entries[key] = entry

        tk.Label(
            body, text="Role", bg=BG, fg=TEXT
        ).grid(
            row=3, column=0, sticky="w",
            padx=(0, 12), pady=7
        )

        role_box = ttk.Combobox(
            body,
            values=("Student", "Instructor", "Administrator"),
            state="readonly",
            width=33
        )
        role_box.grid(row=3, column=1, pady=7)
        role_box.set(existing["Role"])

        tk.Label(
            body,
            text="Leave password blank when editing to keep the current password.",
            bg=BG,
            fg=GRAY,
            wraplength=330,
            justify="left"
        ).grid(
            row=4, column=0, columnspan=2,
            sticky="w", pady=(4, 10)
        )

        def save_user():
            if row:
                success, message = update_user(
                    user,
                    row["User_ID"],
                    entries["Name"].get(),
                    entries["Email"].get(),
                    role_box.get(),
                    entries["Password"].get() or None
                )
            else:
                success, message = add_user(
                    user,
                    entries["Name"].get(),
                    entries["Email"].get(),
                    entries["Password"].get(),
                    role_box.get()
                )

            if success:
                messagebox.showinfo(
                    "Saved", message, parent=dialog
                )
                dialog.destroy()
                refresh_users()
            else:
                messagebox.showerror(
                    "Could Not Save", message, parent=dialog
                )

        button(
            body, "Save User", save_user, True
        ).grid(row=5, column=1, sticky="e", pady=(5, 0))

    def selected_user():
        selection = user_tree.selection()

        if not selection:
            messagebox.showwarning(
                "Select a User", "Please select a user first."
            )
            return None

        values = user_tree.item(selection[0], "values")

        return {
            "User_ID": values[0],
            "Name": values[1],
            "Email": values[2],
            "Role": values[3]
        }

    def edit_user():
        row = selected_user()

        if row:
            open_user_form(row)

    def remove_user():
        row = selected_user()

        if not row:
            return

        if not messagebox.askyesno(
            "Confirm Deletion",
            f"Delete user '{row['Name']}'? Users linked to library records cannot be deleted."
        ):
            return

        success, message = delete_user(user, row["User_ID"])

        if success:
            messagebox.showinfo("Deleted", message)
            refresh_users()
        else:
            messagebox.showerror("Cannot Delete", message)

    user_actions = tk.Frame(users_tab, bg=BG)
    user_actions.pack(fill="x", padx=12, pady=(0, 12))

    button(
        user_actions, "Add User",
        lambda: open_user_form(), True
    ).pack(side="left", padx=4)

    button(
        user_actions, "Edit Selected", edit_user
    ).pack(side="left", padx=4)

    button(
        user_actions, "Delete Selected", remove_user
    ).pack(side="left", padx=4)

    button(
        user_actions, "Refresh", refresh_users
    ).pack(side="right", padx=4)

    user_search.trace_add("write", lambda *_: refresh_users())
 # ================= DASHBOARD HOME PAGE =================

    tk.Label(
        dashboard_page,
        text="Welcome to MIDAD Administration",
        font=("Arial", 23, "bold"),
        bg=BG,
        fg=NAVY
    ).pack(anchor="w", pady=(0, 8))

    tk.Label(
        dashboard_page,
        text="Manage books, users, borrowing activities, and library records.",
        font=("Arial", 11),
        bg=BG,
        fg=GRAY
    ).pack(anchor="w", pady=(0, 25))

    # ================= WELCOME BANNER =================

    banner = tk.Frame(
        dashboard_page,
        bg=NAVY,
        height=190
    )
    banner.pack(fill="x", pady=(0, 30))
    banner.pack_propagate(False)

    tk.Label(
        banner,
        text="Manage Your Library Efficiently",
        font=("Arial", 23, "bold"),
        bg=NAVY,
        fg=WHITE
    ).pack(anchor="w", padx=30, pady=(35, 8))

    tk.Label(
        banner,
        text="Oversee library resources and keep MIDAD running smoothly.",
        font=("Arial", 11),
        bg=NAVY,
        fg="#D5E0EC"
    ).pack(anchor="w", padx=30)

    # ================= QUICK ACCESS =================

    tk.Label(
        dashboard_page,
        text="Quick Access",
        font=("Arial", 17, "bold"),
        bg=BG,
        fg=NAVY
    ).pack(anchor="w", pady=(0, 15))

    quick_frame = tk.Frame(dashboard_page, bg=BG)
    quick_frame.pack(fill="x")

    def open_section(tab):
        dashboard_page.pack_forget()
        notebook.pack(fill="both", expand=True)
        notebook.select(tab)

    quick_items = [
        ("▤", "Book Management", books_tab),
        ("☷", "Waiting List", waiting_tab),
        ("↩", "Borrowings / Returns", returns_tab),
        ("▥", "Reports & Statistics", reports_tab),
        ("♙", "User Management", users_tab)
    ]

    for icon, name, tab in quick_items:
        tk.Button(
            quick_frame,
            text=f"{icon}\n\n{name}",
            font=("Arial", 10, "bold"),
            bg=WHITE,
            fg=NAVY,
            activebackground=LIGHT_TEAL,
            activeforeground=NAVY,
            relief="flat",
            highlightbackground=BORDER,
            highlightthickness=1,
            pady=18,
            cursor="hand2",
            command=lambda selected_tab=tab: open_section(selected_tab)
        ).pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 10)
        )

    # ================= FOOTER =================

    tk.Label(
        dashboard_page,
        text="MIDAD | Smart University Library Management System",
        font=("Arial", 8),
        bg=BG,
        fg=GRAY
    ).pack(side="bottom", pady=15)

    # ================= NAVIGATION =================

    def show_dashboard():
        notebook.pack_forget()
        dashboard_page.pack(fill="both", expand=True)

    navigation = [
        ("⌂", "Dashboard", None),
        ("▤", "Book Management", books_tab),
        ("☷", "Waiting List", waiting_tab),
        ("↩", "Borrowings / Returns", returns_tab),
        ("▥", "Reports & Statistics", reports_tab),
        ("♙", "User Management", users_tab)
    ]

    for icon, name, tab in navigation:

        if tab is None:
            command = show_dashboard
        else:
            command = lambda selected_tab=tab: open_section(selected_tab)

        tk.Button(
            sidebar,
            text=f"  {icon}     {name}",
            font=("Arial", 10),
            bg=NAVY,
            fg=WHITE,
            activebackground=TEAL,
            activeforeground=WHITE,
            relief="flat",
            anchor="w",
            padx=20,
            pady=13,
            cursor="hand2",
            command=command
        ).pack(fill="x", padx=12, pady=3)

    # ================= LOGOUT =================

    def logout():
        confirm = messagebox.askyesno(
            "Logout",
            "Are you sure you want to log out?"
        )

        if confirm:
            root.destroy()

    tk.Button(
        sidebar,
        text="  ⇦     Logout",
        font=("Arial", 11),
        bg=NAVY,
        fg="#F2B8B5",
        activebackground="#263D5F",
        activeforeground=WHITE,
        relief="flat",
        anchor="w",
        padx=20,
        pady=13,
        cursor="hand2",
        command=logout
    ).pack(side="bottom", fill="x", padx=12, pady=25)

    # ================= INITIAL PAGE =================

    show_dashboard()
    
    # Initial data
    refresh_books()
    refresh_waiting()
    refresh_returns()
    refresh_reports()
    refresh_users()

    root.mainloop()