import tkinter as tk
from tkinter import ttk, messagebox
from modules.cover_manager import set_cover_on_label

from modules.admin_model import (
    get_admin_categories,
    get_admin_books,
    get_admin_book_details,
    add_book,
    update_book,
    delete_book
)

from modules.book_model import (
    get_active_borrowings,
    return_book,
    get_ready_reservations,
    collect_waiting_book,
    get_library_report,
    check_inventory_consistency,
    process_expired_reservations
)


# ================= COLORS =================

NAVY = "#172B4D"
TEAL = "#2D8C87"
LIGHT_TEAL = "#E8F5F4"
BACKGROUND = "#F5F7FA"
WHITE = "#FFFFFF"
TEXT = "#263238"
GRAY = "#7A8793"
BORDER = "#E1E7ED"
RED = "#C0392B"
ORANGE = "#C58A22"


# ================= ADMIN DASHBOARD =================

def open_admin_dashboard(user):

    # ================= SESSION VALIDATION =================

    if (
        not isinstance(user, dict)
        or type(user.get("User_ID")) is not int
        or user["User_ID"] <= 0
        or not user.get("Name")
        or user.get("Role") != "Administrator"
    ):
        raise ValueError(
            "Access denied. A valid administrator account is required."
        )

    admin_id = user["User_ID"]
    admin_name = user["Name"]

    current_page = "Dashboard"
    session_active = True
    logout_requested = False

    # ================= MAIN WINDOW =================

    root = tk.Tk()

    root.title("MIDAD | Administrator Dashboard")
    root.geometry("1200x780")
    root.minsize(1050, 700)
    root.configure(bg=BACKGROUND)

    # ================= TABLE STYLE =================

    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(
        "Treeview",
        background=WHITE,
        fieldbackground=WHITE,
        foreground=TEXT,
        rowheight=30,
        font=("Arial", 10),
        borderwidth=0
    )

    style.configure(
        "Treeview.Heading",
        background=NAVY,
        foreground=WHITE,
        font=("Arial", 10, "bold"),
        padding=10
    )

    style.map(
        "Treeview",
        background=[("selected", TEAL)],
        foreground=[("selected", WHITE)]
    )

    # ================= SIDEBAR =================

    sidebar = tk.Frame(
        root,
        bg=NAVY,
        width=235
    )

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
    ).pack(pady=(0, 20))

    # ================= MAIN CONTENT =================

    main_content = tk.Frame(root, bg=BACKGROUND)

    main_content.pack(
        side="left",
        fill="both",
        expand=True
    )

    # ================= HEADER =================

    header = tk.Frame(
        main_content,
        bg=WHITE,
        height=76
    )

    header.pack(fill="x")
    header.pack_propagate(False)

    tk.Label(
        header,
        text="Library Administration",
        font=("Arial", 18, "bold"),
        bg=WHITE,
        fg=NAVY
    ).pack(side="left", padx=30)

    user_frame = tk.Frame(header, bg=WHITE)
    user_frame.pack(side="right", padx=30)

    tk.Label(
        user_frame,
        text=f"Welcome, {admin_name}",
        font=("Arial", 11, "bold"),
        bg=WHITE,
        fg=NAVY
    ).pack(anchor="e")

    tk.Label(
        user_frame,
        text="Administrator Account",
        font=("Arial", 9),
        bg=WHITE,
        fg=GRAY
    ).pack(anchor="e", pady=(4, 0))

    # ================= PAGE CONTENT =================

    content = tk.Frame(main_content, bg=BACKGROUND)

    content.pack(
        fill="both",
        expand=True,
        padx=35,
        pady=16
    )

    navigation_buttons = {}

    # ================= GENERAL HELPERS =================

    def clear_content():

        for widget in content.winfo_children():
            widget.destroy()

    def page_heading(title, subtitle):

        tk.Label(
            content,
            text=title,
            font=("Arial", 24, "bold"),
            bg=BACKGROUND,
            fg=NAVY
        ).pack(anchor="w")

        tk.Label(
            content,
            text=subtitle,
            font=("Arial", 11),
            bg=BACKGROUND,
            fg=GRAY,
            wraplength=750,
            justify="left"
        ).pack(anchor="w", pady=(5, 20))

    def create_button(
        parent,
        text,
        command,
        color=TEAL
    ):

        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Arial", 10, "bold"),
            bg=color,
            fg=WHITE,
            activebackground=color,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            padx=16,
            pady=10,
            cursor="hand2"
        )

    def show_notice(parent, text, color=GRAY):

        tk.Label(
            parent,
            text=text,
            font=("Arial", 11),
            bg=BACKGROUND,
            fg=color,
            wraplength=750,
            justify="left"
        ).pack(anchor="w", pady=12)

    def format_value(value):

        if value is None:
            return "-"

        return str(value)

    def refresh_reservations():

        result = process_expired_reservations()

        if result != "success":

            messagebox.showwarning(
                "Refresh Warning",
                "Unable to refresh library reservations.",
                parent=root
            )

            return False

        return True

    # ================= TABLE HELPER =================

    def create_table(parent, columns):

        container = tk.Frame(
            parent,
            bg=WHITE,
            highlightbackground=BORDER,
            highlightthickness=1
        )

        container.pack(
            fill="both",
            expand=True,
            pady=(10, 5)
        )

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        column_ids = [
            column[0] for column in columns
        ]

        tree = ttk.Treeview(
            container,
            columns=column_ids,
            show="headings",
            selectmode="browse",
            height=7
        )

        for key, heading, width in columns:

            tree.heading(key, text=heading)

            tree.column(
                key,
                width=width,
                minwidth=60,
                anchor="center",
                stretch=False
            )

        vertical_scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=tree.yview
        )

        horizontal_scrollbar = ttk.Scrollbar(
            container,
            orient="horizontal",
            command=tree.xview
        )

        tree.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set
        )

        tree.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        vertical_scrollbar.grid(
            row=0,
            column=1,
            sticky="ns"
        )

        horizontal_scrollbar.grid(
            row=1,
            column=0,
            sticky="ew"
        )

        tree.tag_configure(
            "even",
            background=WHITE
        )

        tree.tag_configure(
            "odd",
            background=BACKGROUND
        )

        tree.tag_configure(
            "overdue",
            foreground=RED
        )

        return tree

    def selected_id(tree):

        selection = tree.selection()

        if not selection:

            messagebox.showwarning(
                "Selection Required",
                "Please select a record first.",
                parent=root
            )

            return None

        return int(selection[0])

    # ================= STATISTIC CARDS =================

    def create_stat_cards(parent, items):

        cards = tk.Frame(
            parent,
            bg=BACKGROUND
        )

        cards.pack(fill="x", pady=5)

        for column in range(3):
            cards.grid_columnconfigure(
                column,
                weight=1,
                uniform="statistics"
            )

        for index, (label, value, color) in enumerate(items):

            card = tk.Frame(
                cards,
                bg=WHITE,
                highlightbackground=BORDER,
                highlightthickness=1
            )

            card.grid(
                row=index // 3,
                column=index % 3,
                sticky="nsew",
                padx=6,
                pady=6
            )

            tk.Label(
                card,
                text=label,
                font=("Arial", 11),
                bg=WHITE,
                fg=GRAY
            ).pack(pady=(10, 4))

            tk.Label(
                card,
                text=format_value(value),
                font=("Arial", 26, "bold"),
                bg=WHITE,
                fg=color
            ).pack(pady=(0, 10))

    # ================= DASHBOARD =================

    def show_dashboard():

        page_heading(
            "Administrator Dashboard",
            "Manage library resources, borrowing operations "
            "and reservations."
        )

        report = get_library_report(admin_id)

        if report is None:

            show_notice(
                content,
                "Unable to load library statistics.",
                RED
            )

        else:

            create_stat_cards(
                content,
                [
                    (
                        "Total Titles",
                        report["Total_Titles"],
                        NAVY
                    ),
                    (
                        "Total Copies",
                        report["Total_Copies"],
                        NAVY
                    ),
                    (
                        "Available Copies",
                        report["Available_Copies"],
                        TEAL
                    ),
                    (
                        "Borrowed Copies",
                        report["Borrowed_Copies"],
                        ORANGE
                    ),
                    (
                        "Reserved Copies",
                        report["Reserved_Copies"],
                        TEAL
                    ),
                    (
                        "Overdue Books",
                        report["Overdue_Books"],
                        RED
                    )
                ]
            )

            show_notice(
                content,
                f"Waiting requests: {report['Waiting_Requests']}"
            )

        tk.Label(
            content,
            text="Quick Actions",
            font=("Arial", 16, "bold"),
            bg=BACKGROUND,
            fg=NAVY
        ).pack(anchor="w", pady=(15, 10))

        actions = tk.Frame(content, bg=BACKGROUND)
        actions.pack(fill="x")

        for page in (
            "Manage Books",
            "Manage Test Banks",
            "Manage Returns",
            "Manage Reservations"
        ):

            create_button(
                actions,
                page,
                lambda p=page: navigate(p)
            ).pack(side="left", padx=(0, 8))

        create_button(
            content,
            "Refresh Dashboard",
            lambda: navigate("Dashboard"),
            NAVY
        ).pack(anchor="w", pady=20)

    # ================= RESULT MESSAGES =================

    result_messages = {
        "access_denied":
            "You do not have permission to perform this operation.",

        "invalid_user":
            "The administrator account is invalid.",

        "invalid_data":
            "Please enter valid information in all required fields.",

        "invalid_category":
            "The selected category does not exist.",

        "not_found":
            "The selected record could not be found.",

        "insufficient_copies":
            "Total copies cannot be less than the number "
            "of borrowed and reserved copies.",

        "inventory_error":
            "An inventory inconsistency was detected.",

        "active_borrowings":
            "This book cannot be deleted because it has "
            "active borrowings.",

        "active_waiting_list":
            "This book cannot be deleted because it has "
            "active waiting requests or reservations.",

        "borrowing_history_exists":
            "This book cannot be deleted because its "
            "borrowing history must be preserved.",

        "waiting_history_exists":
            "This book cannot be deleted because its "
            "waiting list history must be preserved.",

        "not_ready":
            "This reservation is no longer ready for pickup "
            "or has expired.",

        "already_borrowed":
            "The member already has an active borrowing "
            "for this book.",

        "error":
            "An unexpected error occurred. Please try again."
    }

    def show_operation_error(result, parent=None):

        messagebox.showerror(
            "Operation Failed",
            result_messages.get(
                result,
                "The operation could not be completed."
            ),
            parent=parent or root
        )

    # ================= ADD / EDIT BOOK FORM =================

    def open_book_form(
        is_test_bank=False,
        book_id=None,
        on_saved=None
    ):

        if not session_active:
            return

        editing = book_id is not None

        book = {}

        if editing:

            book = get_admin_book_details(
                admin_id,
                book_id
            )

            if book is None:

                show_operation_error("not_found")
                return

            is_test_bank = bool(
                book["Is_Test_Bank"]
            )

        categories = get_admin_categories(admin_id)

        if not categories:

            messagebox.showerror(
                "Categories",
                "Unable to load book categories.",
                parent=root
            )

            return

        category_map = {
            category["Category_Name"]:
                category["Category_ID"]
            for category in categories
        }

        item_name = (
            "Test Bank"
            if is_test_bank
            else "Book"
        )

        action_name = (
            "Edit"
            if editing
            else "Add"
        )

        window = tk.Toplevel(root)

        window.title(
            f"MIDAD | {action_name} {item_name}"
        )

        window.geometry("780x700")
        window.minsize(700, 680)
        window.configure(bg=BACKGROUND)
        window.transient(root)
        window.grab_set()

        preview = tk.Frame(window, bg=BACKGROUND)
        preview.pack(side="right", fill="y", padx=(0, 24), pady=30)
        tk.Label(preview, text="Cover Preview", bg=BACKGROUND,
                 fg=NAVY, font=("Arial", 11, "bold")).pack(pady=(0, 12))
        cover_label = tk.Label(preview, bg=BACKGROUND)
        cover_label.pack()

        form = tk.Frame(
            window,
            bg=BACKGROUND
        )

        form.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=20
        )

        tk.Label(
            form,
            text=f"{action_name} {item_name}",
            font=("Arial", 22, "bold"),
            bg=BACKGROUND,
            fg=NAVY
        ).pack(anchor="w", pady=(0, 15))

        def field_label(text):

            tk.Label(
                form,
                text=text,
                font=("Arial", 10, "bold"),
                bg=BACKGROUND,
                fg=TEXT
            ).pack(anchor="w", pady=(5, 3))

        def entry_field(text, initial=""):

            field_label(text)

            entry = tk.Entry(
                form,
                font=("Arial", 11),
                relief="solid",
                bd=1
            )

            entry.pack(fill="x", ipady=3)
            entry.insert(0, initial)

            return entry

        title_entry = entry_field(
            "Title *",
            book.get("Title", "")
        )

        author_entry = entry_field(
            "Author *",
            book.get("Author", "")
        )

        field_label("Category *")

        category_box = ttk.Combobox(
            form,
            values=list(category_map),
            state="readonly",
            font=("Arial", 11)
        )

        category_box.pack(fill="x", ipady=4)

        if editing:

            category_box.set(
                book.get("Category_Name", "")
            )

        else:

            category_box.current(0)

        field_label("Description")

        description_entry = tk.Text(
            form,
            height=3,
            font=("Arial", 11),
            relief="solid",
            bd=1,
            wrap="word"
        )

        description_entry.pack(fill="x")

        description_entry.insert(
            "1.0",
            book.get("Description") or ""
        )

        copies_entry = entry_field(
            "Total Copies *",
            str(book.get("Total_Copies", 1))
        )

        cover_entry = entry_field(
            "Cover Image Path (Optional)",
            book.get("Cover_Image") or ""
        )

        def refresh_cover_preview(event=None):
            set_cover_on_label(cover_label, {
                "Title": title_entry.get(),
                "Category_ID": category_map.get(category_box.get()),
                "Category_Name": category_box.get(),
                "Cover_Image": cover_entry.get().strip() or None,
                "Is_Test_Bank": int(is_test_bank)
            }, size=(120, 160))

        category_box.bind("<<ComboboxSelected>>", refresh_cover_preview)
        cover_entry.bind("<FocusOut>", refresh_cover_preview)
        create_button(preview, "Refresh Preview", refresh_cover_preview).pack(pady=12)
        refresh_cover_preview()

        academic_var = tk.BooleanVar(
            value=(
                is_test_bank
                or bool(book.get("Is_Academic", 0))
            )
        )

        academic_check = tk.Checkbutton(
            form,
            text="Academic Book",
            variable=academic_var,
            bg=BACKGROUND,
            fg=TEXT,
            font=("Arial", 10),
            activebackground=BACKGROUND
        )

        academic_check.pack(
            anchor="w",
            pady=10
        )

        if is_test_bank:

            academic_check.configure(
                state="disabled"
            )

            tk.Label(
                form,
                text="Test Banks are visible only to "
                     "instructors and administrators.",
                bg=BACKGROUND,
                fg=TEAL,
                font=("Arial", 9),
                wraplength=470
            ).pack(anchor="w")

        def save_book():

            if not session_active:
                return

            title = title_entry.get().strip()
            author = author_entry.get().strip()

            description = description_entry.get(
                "1.0",
                "end-1c"
            ).strip()

            category_id = category_map.get(
                category_box.get()
            )

            cover_image = (
                cover_entry.get().strip()
                or None
            )

            try:

                total_copies = int(
                    copies_entry.get().strip()
                )

            except ValueError:

                messagebox.showwarning(
                    "Invalid Copies",
                    "Total copies must be a whole number.",
                    parent=window
                )

                return

            if (
                not title
                or len(title) > 200
                or not author
                or len(author) > 150
                or category_id is None
                or total_copies < 0
                or total_copies > 2147483647
                or len(description.encode("utf-8")) > 65535
                or (
                    cover_image is not None
                    and len(cover_image) > 255
                )
            ):

                show_operation_error(
                    "invalid_data",
                    window
                )

                return

            if editing:

                result = update_book(
                    admin_id,
                    book_id,
                    title,
                    author,
                    description,
                    category_id,
                    total_copies,
                    cover_image,
                    academic_var.get()
                )

            else:

                result = add_book(
                    admin_id,
                    title,
                    author,
                    description,
                    category_id,
                    total_copies,
                    cover_image,
                    academic_var.get(),
                    is_test_bank
                )

            if result == "success":

                messagebox.showinfo(
                    "Success",
                    f"{item_name} "
                    f"{'updated' if editing else 'added'} "
                    "successfully.",
                    parent=window
                )

            elif result == "updated_refresh_failed":

                messagebox.showwarning(
                    "Update Saved",
                    "The book was updated successfully, "
                    "but reservation refresh failed. "
                    "Please refresh the library data.",
                    parent=window
                )

            else:

                show_operation_error(
                    result,
                    window
                )

                return

            window.destroy()

            if on_saved is not None:
                on_saved()

        buttons = tk.Frame(
            form,
            bg=BACKGROUND
        )

        buttons.pack(side="bottom", fill="x", pady=8, before=form.winfo_children()[0])

        create_button(
            buttons,
            "Save Changes" if editing else "Add",
            save_book
        ).pack(side="right", padx=5)

        create_button(
            buttons,
            "Cancel",
            window.destroy,
            GRAY
        ).pack(side="right")

        title_entry.focus_set()

    # ================= VIEW BOOK DETAILS =================

    def view_book_details(book_id):

        book = get_admin_book_details(
            admin_id,
            book_id
        )

        if book is None:

            show_operation_error("not_found")
            return

        window = tk.Toplevel(root)

        window.title("MIDAD | Book Details")
        window.geometry("780x600")
        window.configure(bg=BACKGROUND)
        window.transient(root)

        panel = tk.Frame(
            window,
            bg=WHITE
        )

        panel.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=25
        )

        cover_panel = tk.Frame(panel, bg=WHITE)
        cover_panel.pack(side="right", anchor="n", padx=20, pady=20)
        cover_label = tk.Label(cover_panel, bg=WHITE)
        cover_label.pack()
        set_cover_on_label(cover_label, book, size=(120, 160))

        tk.Label(
            panel,
            text=book["Title"],
            font=("Arial", 20, "bold"),
            bg=WHITE,
            fg=NAVY,
            wraplength=490
        ).pack(anchor="w", padx=20, pady=15)

        details = [
            ("Book ID", book["Book_ID"]),
            ("Author", book["Author"]),
            ("Category", book["Category_Name"]),
            ("Total Copies", book["Total_Copies"]),
            ("Available Copies", book["Available_Copies"]),
            (
                "Academic",
                "Yes" if book["Is_Academic"] else "No"
            ),
            (
                "Type",
                "Test Bank" if book["Is_Test_Bank"]
                else "Regular Book"
            ),
            ("Cover Image", book.get("Cover_Image"))
        ]

        for label, value in details:

            tk.Label(
                panel,
                text=f"{label}: {format_value(value)}",
                font=("Arial", 11),
                bg=WHITE,
                fg=TEXT,
                wraplength=490,
                justify="left"
            ).pack(anchor="w", padx=20, pady=4)

        tk.Label(
            panel,
            text="Description",
            font=("Arial", 11, "bold"),
            bg=WHITE,
            fg=NAVY
        ).pack(anchor="w", padx=20, pady=(12, 5))

        description = tk.Text(
            panel,
            height=5,
            wrap="word",
            font=("Arial", 10),
            relief="flat",
            bg=BACKGROUND,
            fg=TEXT
        )

        description.pack(
            fill="both",
            expand=True,
            padx=20
        )

        description.insert(
            "1.0",
            book.get("Description")
            or "No description available."
        )

        description.configure(state="disabled")

        create_button(
            panel,
            "Close",
            window.destroy,
            NAVY
        ).pack(side="bottom", pady=15, before=description)

    # ================= MANAGE BOOKS / TEST BANKS =================

    def show_manage_books(test_banks_only=False):

        item_name = (
            "Test Bank"
            if test_banks_only
            else "Book"
        )

        page_heading(
            "Manage Test Banks"
            if test_banks_only
            else "Manage Books",

            "Add, search, update and delete "
            + (
                "physical test banks."
                if test_banks_only
                else "library books."
            )
        )

        toolbar = tk.Frame(
            content,
            bg=BACKGROUND
        )

        toolbar.pack(fill="x")

        search_var = tk.StringVar()

        search_entry = tk.Entry(
            toolbar,
            textvariable=search_var,
            font=("Arial", 11),
            relief="solid",
            bd=1
        )

        search_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=8,
            padx=(0, 8)
        )

        status_var = tk.StringVar()

        columns = [
            ("Book_ID", "ID", 65),
            ("Title", "Title", 250),
            ("Author", "Author", 180),
            ("Category_Name", "Category", 180),
            ("Total_Copies", "Total", 75),
            ("Available_Copies", "Available", 85)
        ]

        tree = create_table(
            content,
            columns
        )

        # Keep the existing table and preview only the selected record.
        preview = tk.Frame(content, bg=WHITE, highlightbackground=BORDER,
                           highlightthickness=1)
        preview.pack(fill="x", pady=5)
        cover_label = tk.Label(preview, bg=WHITE)
        cover_label.pack(side="left", padx=12, pady=6)
        preview_text = tk.Label(preview, text="Select a book to preview its cover.",
                                bg=WHITE, fg=NAVY, font=("Arial", 11),
                                wraplength=520, justify="left")
        preview_text.pack(side="left", padx=10)
        records_by_id = {}

        def show_selected_cover(event=None):
            selection = tree.selection()
            book = records_by_id.get(selection[0]) if selection else None
            if book is None:
                cover_label.configure(image="")
                cover_label.image = None
                preview_text.configure(text="Select a book to preview its cover.")
                return
            set_cover_on_label(cover_label, book, size=(60, 80))
            preview_text.configure(text=book["Title"])

        tree.bind("<<TreeviewSelect>>", show_selected_cover)

        def load_books():

            if not session_active:
                return

            if not refresh_reservations():
                return

            records = get_admin_books(
                admin_id,
                search_var.get(),
                test_banks_only=test_banks_only
            )

            if not test_banks_only:

                records = [
                    book for book in records
                    if not book["Is_Test_Bank"]
                ]

            tree.delete(*tree.get_children())
            records_by_id.clear()
            records_by_id.update((str(book["Book_ID"]), book) for book in records)
            show_selected_cover()

            for index, book in enumerate(records):

                tree.insert(
                    "",
                    "end",
                    iid=str(book["Book_ID"]),
                    values=[
                        format_value(book.get(key))
                        for key, _, _ in columns
                    ],
                    tags=(
                        "even" if index % 2 == 0
                        else "odd",
                    )
                )

            if records:

                status_var.set(
                    f"{len(records)} record(s) found."
                )

            else:

                status_var.set(
                    "No matching records returned."
                )

        def clear_search():

            search_var.set("")
            load_books()

        create_button(
            toolbar,
            "Search",
            load_books
        ).pack(side="left", padx=3)

        create_button(
            toolbar,
            "Clear",
            clear_search,
            GRAY
        ).pack(side="left", padx=3)

        create_button(
            toolbar,
            "Refresh",
            load_books,
            NAVY
        ).pack(side="left", padx=3)

        search_entry.bind(
            "<Return>",
            lambda event: load_books()
        )

        tk.Label(
            content,
            textvariable=status_var,
            font=("Arial", 10),
            bg=BACKGROUND,
            fg=GRAY
        ).pack(anchor="w", pady=5)

        actions = tk.Frame(
            content,
            bg=BACKGROUND
        )

        actions.pack(fill="x", pady=10)

        def add_selected():

            open_book_form(
                is_test_bank=test_banks_only,
                on_saved=load_books
            )

        def edit_selected():

            book_id = selected_id(tree)

            if book_id is not None:

                open_book_form(
                    book_id=book_id,
                    on_saved=load_books
                )

        def view_selected():

            book_id = selected_id(tree)

            if book_id is not None:
                view_book_details(book_id)

        def delete_selected():

            book_id = selected_id(tree)

            if book_id is None:
                return

            book = get_admin_book_details(
                admin_id,
                book_id
            )

            if book is None:

                show_operation_error("not_found")
                load_books()
                return

            confirmed = messagebox.askyesno(
                f"Delete {item_name}",
                f"Are you sure you want to delete:\n\n"
                f"{book['Title']}?\n\n"
                "This action cannot be undone. "
                "Favorite references will also be removed.",
                parent=root
            )

            if not confirmed:
                return

            result = delete_book(
                admin_id,
                book_id
            )

            if result == "success":

                messagebox.showinfo(
                    "Success",
                    f"{item_name} deleted successfully.",
                    parent=root
                )

            else:

                show_operation_error(result)

            load_books()

        create_button(
            actions,
            f"Add {item_name}",
            add_selected
        ).pack(side="left", padx=(0, 8))

        create_button(
            actions,
            "View Details",
            view_selected,
            NAVY
        ).pack(side="left", padx=4)

        create_button(
            actions,
            f"Edit {item_name}",
            edit_selected
        ).pack(side="left", padx=4)

        create_button(
            actions,
            f"Delete {item_name}",
            delete_selected,
            RED
        ).pack(side="left", padx=4)

        tree.bind(
            "<Double-1>",
            lambda event: (
                view_book_details(int(tree.identify_row(event.y)))
                if tree.identify_row(event.y)
                else None
            )
        )

        # Allocate space to controls before the expandable table.
        table_frame = tree.master
        table_frame.pack_forget()
        table_frame.pack(fill="both", expand=True, pady=(10, 5))

        load_books()

    # ================= MANAGE RETURNS =================

    def show_manage_returns():

        page_heading(
            "Manage Returns",
            "Confirm the physical return of borrowed books."
        )

        toolbar = tk.Frame(
            content,
            bg=BACKGROUND
        )

        toolbar.pack(fill="x")

        search_var = tk.StringVar()

        search_entry = tk.Entry(
            toolbar,
            textvariable=search_var,
            font=("Arial", 11),
            relief="solid",
            bd=1
        )

        search_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=8,
            padx=(0, 8)
        )

        columns = [
            ("Borrowing_ID", "Loan ID", 75),
            ("Name", "Member", 155),
            ("Email", "Email", 210),
            ("Role", "Role", 100),
            ("Title", "Book Title", 220),
            ("Borrow_Date", "Borrow Date", 110),
            ("Due_Date", "Due Date", 110),
            ("Display_Status", "Status", 100)
        ]

        tree = create_table(
            content,
            columns
        )

        status_var = tk.StringVar()

        def load_returns():

            records = get_active_borrowings(
                admin_id
            )

            query = search_var.get().strip().lower()

            tree.delete(*tree.get_children())

            count = 0

            for record in records:

                searchable = " ".join(
                    str(record.get(key, ""))
                    for key in (
                        "Borrowing_ID",
                        "Name",
                        "Email",
                        "Title"
                    )
                ).lower()

                if query and query not in searchable:
                    continue

                tags = [
                    "even" if count % 2 == 0
                    else "odd"
                ]

                if record["Display_Status"] == "Overdue":
                    tags.append("overdue")

                tree.insert(
                    "",
                    "end",
                    iid=str(record["Borrowing_ID"]),
                    values=[
                        format_value(record.get(key))
                        for key, _, _ in columns
                    ],
                    tags=tuple(tags)
                )

                count += 1

            status_var.set(
                f"{count} active borrowing(s) returned by search."
            )

        def clear_search():

            search_var.set("")
            load_returns()

        create_button(
            toolbar,
            "Search",
            load_returns
        ).pack(side="left", padx=3)

        create_button(
            toolbar,
            "Clear",
            clear_search,
            GRAY
        ).pack(side="left", padx=3)

        create_button(
            toolbar,
            "Refresh",
            load_returns,
            NAVY
        ).pack(side="left", padx=3)

        search_entry.bind(
            "<Return>",
            lambda event: load_returns()
        )

        tk.Label(
            content,
            textvariable=status_var,
            bg=BACKGROUND,
            fg=GRAY,
            font=("Arial", 10)
        ).pack(anchor="w", pady=5)

        def confirm_return():

            borrowing_id = selected_id(tree)

            if borrowing_id is None:
                return

            values = tree.item(
                str(borrowing_id),
                "values"
            )

            confirmed = messagebox.askyesno(
                "Confirm Physical Return",
                f"Member: {values[1]}\n"
                f"Book: {values[4]}\n\n"
                "Has the physical book been returned "
                "to the library?",
                parent=root
            )

            if not confirmed:
                return

            result = return_book(
                admin_id,
                borrowing_id
            )

            if result == "success":

                messagebox.showinfo(
                    "Return Successful",
                    "The book return has been recorded. "
                    "Inventory and waiting requests "
                    "have been updated.",
                    parent=root
                )

            else:

                show_operation_error(result)

            load_returns()

        create_button(
            content,
            "Confirm Return",
            confirm_return
        ).pack(anchor="w", pady=10)

        # Allocate space to controls before the expandable table.
        table_frame = tree.master
        table_frame.pack_forget()
        table_frame.pack(fill="both", expand=True, pady=(10, 5))

        load_returns()

    # ================= MANAGE RESERVATIONS =================

    def show_manage_reservations():

        page_heading(
            "Manage Reservations",
            "Confirm collection of reserved physical books "
            "within the three-day pickup period."
        )

        toolbar = tk.Frame(
            content,
            bg=BACKGROUND
        )

        toolbar.pack(fill="x")

        search_var = tk.StringVar()

        search_entry = tk.Entry(
            toolbar,
            textvariable=search_var,
            font=("Arial", 11),
            relief="solid",
            bd=1
        )

        search_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=8,
            padx=(0, 8)
        )

        columns = [
            ("Waiting_ID", "Reservation ID", 110),
            ("Name", "Member", 155),
            ("Email", "Email", 210),
            ("Role", "Role", 100),
            ("Title", "Book Title", 220),
            ("Request_Date", "Request Date", 160),
            ("Pickup_Deadline", "Pickup Deadline", 160),
            ("Status", "Status", 140)
        ]

        tree = create_table(
            content,
            columns
        )

        status_var = tk.StringVar()

        def load_reservations():

            records = get_ready_reservations(
                admin_id
            )

            query = search_var.get().strip().lower()

            tree.delete(*tree.get_children())

            count = 0

            for record in records:

                searchable = " ".join(
                    str(record.get(key, ""))
                    for key in (
                        "Waiting_ID",
                        "Name",
                        "Email",
                        "Title"
                    )
                ).lower()

                if query and query not in searchable:
                    continue

                tree.insert(
                    "",
                    "end",
                    iid=str(record["Waiting_ID"]),
                    values=[
                        format_value(record.get(key))
                        for key, _, _ in columns
                    ],
                    tags=(
                        "even" if count % 2 == 0
                        else "odd",
                    )
                )

                count += 1

            status_var.set(
                f"{count} reservation(s) ready for pickup."
            )

        def clear_search():

            search_var.set("")
            load_reservations()

        create_button(
            toolbar,
            "Search",
            load_reservations
        ).pack(side="left", padx=3)

        create_button(
            toolbar,
            "Clear",
            clear_search,
            GRAY
        ).pack(side="left", padx=3)

        create_button(
            toolbar,
            "Refresh",
            load_reservations,
            NAVY
        ).pack(side="left", padx=3)

        search_entry.bind(
            "<Return>",
            lambda event: load_reservations()
        )

        tk.Label(
            content,
            textvariable=status_var,
            font=("Arial", 10),
            bg=BACKGROUND,
            fg=GRAY
        ).pack(anchor="w", pady=5)

        def confirm_collection():

            waiting_id = selected_id(tree)

            if waiting_id is None:
                return

            values = tree.item(
                str(waiting_id),
                "values"
            )

            confirmed = messagebox.askyesno(
                "Confirm Collection",
                f"Member: {values[1]}\n"
                f"Book: {values[4]}\n\n"
                "Has the member physically collected "
                "the reserved book?",
                parent=root
            )

            if not confirmed:
                return

            result = collect_waiting_book(
                admin_id,
                waiting_id
            )

            if result == "success":

                messagebox.showinfo(
                    "Collection Successful",
                    "The reserved book has been collected. "
                    "The seven-day borrowing period "
                    "starts today.",
                    parent=root
                )

            else:

                show_operation_error(result)

            load_reservations()

        create_button(
            content,
            "Confirm Collection",
            confirm_collection
        ).pack(anchor="w", pady=10)

        # Allocate space to controls before the expandable table.
        table_frame = tree.master
        table_frame.pack_forget()
        table_frame.pack(fill="both", expand=True, pady=(10, 5))

        load_reservations()

    # ================= REPORTS AND STATISTICS =================

    def show_reports():

        page_heading(
            "Reports & Statistics",
            "View current library statistics "
            "and inventory consistency."
        )

        report = get_library_report(admin_id)

        if report is None:

            show_notice(
                content,
                "Unable to generate the library report.",
                RED
            )

            create_button(
                content,
                "Refresh Report",
                lambda: navigate("Reports & Statistics")
            ).pack(anchor="w")

            return

        create_stat_cards(
            content,
            [
                (
                    "Total Titles",
                    report["Total_Titles"],
                    NAVY
                ),
                (
                    "Total Copies",
                    report["Total_Copies"],
                    NAVY
                ),
                (
                    "Available Copies",
                    report["Available_Copies"],
                    TEAL
                ),
                (
                    "Borrowed Copies",
                    report["Borrowed_Copies"],
                    ORANGE
                ),
                (
                    "Reserved Copies",
                    report["Reserved_Copies"],
                    TEAL
                ),
                (
                    "Overdue Books",
                    report["Overdue_Books"],
                    RED
                ),
                (
                    "Waiting Requests",
                    report["Waiting_Requests"],
                    ORANGE
                )
            ]
        )

        # ================= INVENTORY DISTRIBUTION =================

        tk.Label(
            content,
            text="Inventory Distribution",
            font=("Arial", 15, "bold"),
            bg=BACKGROUND,
            fg=NAVY
        ).pack(anchor="w", pady=(12, 5))

        total = int(report["Total_Copies"])

        distribution = [
            (
                "Available",
                int(report["Available_Copies"]),
                TEAL
            ),
            (
                "Borrowed",
                int(report["Borrowed_Copies"]),
                ORANGE
            ),
            (
                "Reserved",
                int(report["Reserved_Copies"]),
                NAVY
            )
        ]

        chart = tk.Canvas(
            content,
            bg=BACKGROUND,
            height=30,
            highlightthickness=0
        )

        chart.pack(fill="x", pady=5)

        def draw_distribution(event=None):

            chart.delete("all")

            width = chart.winfo_width()

            chart.create_rectangle(
                0, 0, width, 28,
                fill=BORDER,
                outline=""
            )

            if total <= 0:
                return

            start = 0

            for _, value, color in distribution:

                segment = width * value / total

                if segment > 0:

                    chart.create_rectangle(
                        start,
                        0,
                        start + segment,
                        28,
                        fill=color,
                        outline=""
                    )

                start += segment

        chart.bind(
            "<Configure>",
            draw_distribution
        )

        legend = tk.Frame(
            content,
            bg=BACKGROUND
        )

        legend.pack(fill="x")

        for label, value, color in distribution:

            tk.Label(
                legend,
                text=f"{label}: {value}",
                font=("Arial", 10, "bold"),
                bg=BACKGROUND,
                fg=color
            ).pack(side="left", padx=(0, 20))

        # ================= INVENTORY CHECK =================

        issues = check_inventory_consistency(
            admin_id
        )

        if issues is None:

            show_notice(
                content,
                "Inventory consistency could not be verified.",
                RED
            )

        elif not issues:

            show_notice(
                content,
                "Inventory Check: Consistent. "
                "No inventory issues detected.",
                TEAL
            )

        else:

            show_notice(
                content,
                f"Inventory Check: {len(issues)} "
                "inconsistency issue(s) detected.",
                RED
            )

            def view_inventory_issues():

                window = tk.Toplevel(root)

                window.title(
                    "MIDAD | Inventory Issues"
                )

                window.geometry("900x450")
                window.configure(bg=BACKGROUND)
                window.transient(root)

                columns = [
                    ("Book_ID", "ID", 65),
                    ("Title", "Title", 220),
                    ("Total_Copies", "Total", 90),
                    ("Available_Copies", "Available", 90),
                    ("Borrowed_Copies", "Borrowed", 90),
                    ("Reserved_Copies", "Reserved", 90)
                ]

                tree = create_table(
                    window,
                    columns
                )

                for issue in issues:

                    tree.insert(
                        "",
                        "end",
                        values=[
                            format_value(issue.get(key))
                            for key, _, _ in columns
                        ]
                    )

                create_button(
                    window,
                    "Close",
                    window.destroy,
                    NAVY
                ).pack(side="bottom", pady=10, before=tree.master)

            create_button(
                content,
                "View Inventory Issues",
                view_inventory_issues,
                RED
            ).pack(anchor="w", pady=5)

        create_button(
            content,
            "Refresh Report",
            lambda: navigate("Reports & Statistics"),
            NAVY
        ).pack(anchor="w", pady=5)

    # ================= NAVIGATION =================

    def navigate(page):

        nonlocal current_page

        if not session_active:
            return

        current_page = page

        clear_content()

        for name, button in navigation_buttons.items():

            button.configure(
                bg=TEAL if name == page else NAVY
            )

        if page == "Dashboard":

            show_dashboard()

        elif page == "Manage Books":

            show_manage_books(
                test_banks_only=False
            )

        elif page == "Manage Test Banks":

            show_manage_books(
                test_banks_only=True
            )

        elif page == "Manage Returns":

            show_manage_returns()

        elif page == "Manage Reservations":

            show_manage_reservations()

        elif page == "Reports & Statistics":

            show_reports()

    # ================= LOGOUT =================

    def logout():

        nonlocal session_active
        nonlocal logout_requested

        confirmed = messagebox.askyesno(
            "Logout",
            "Are you sure you want to log out?",
            parent=root
        )

        if not confirmed:
            return

        session_active = False
        logout_requested = True

        root.destroy()

    def close_window():

        nonlocal session_active

        confirmed = messagebox.askyesno(
            "Exit MIDAD",
            "Are you sure you want to close MIDAD?",
            parent=root
        )

        if confirmed:

            session_active = False
            root.destroy()

    # ================= SIDEBAR BUTTONS =================

    pages = [
        "Dashboard",
        "Manage Books",
        "Manage Test Banks",
        "Manage Returns",
        "Manage Reservations",
        "Reports & Statistics"
    ]

    for page in pages:

        button = tk.Button(
            sidebar,
            text=page,
            command=lambda p=page: navigate(p),
            font=("Arial", 11, "bold"),
            bg=NAVY,
            fg=WHITE,
            activebackground=TEAL,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            anchor="w",
            padx=22,
            pady=15,
            cursor="hand2"
        )

        button.pack(fill="x", pady=2)

        navigation_buttons[page] = button

    tk.Button(
        sidebar,
        text="Logout",
        command=logout,
        font=("Arial", 11, "bold"),
        bg=NAVY,
        fg=WHITE,
        activebackground=RED,
        activeforeground=WHITE,
        relief="flat",
        bd=0,
        anchor="w",
        padx=22,
        pady=15,
        cursor="hand2"
    ).pack(
        side="bottom",
        fill="x",
        pady=12,
        before=sidebar.winfo_children()[0]
    )

    # ================= START APPLICATION =================

    root.protocol(
        "WM_DELETE_WINDOW",
        close_window
    )

    navigate("Dashboard")

    root.mainloop()

    # Return to login only after logout.

    if logout_requested:

        from gui.login_window import open_login_window

        open_login_window()
