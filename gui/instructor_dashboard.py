import tkinter as tk
from tkinter import messagebox, ttk

from database.connection import create_connection
from modules.cover_manager import set_cover_on_label

from modules.book_model import (
    search_books,
    get_all_books,
    get_book_details,
    get_most_borrowed_books,
    add_to_favorites,
    get_student_favorites,
    remove_from_favorites,
    borrow_book,
    get_student_borrowings,
    join_waiting_list,
    get_student_waiting_list,
    leave_waiting_list,
    can_join_waiting_list,
    get_book_categories,
    get_random_book_by_category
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


# ================= INSTRUCTOR DASHBOARD =================

def open_instructor_dashboard(user):

    # ================= SESSION VALIDATION =================

    if (
        not isinstance(user, dict)
        or not isinstance(user.get("User_ID"), int)
        or isinstance(user.get("User_ID"), bool)
        or user["User_ID"] <= 0
        or not user.get("Name")
        or user.get("Role") != "Instructor"
    ):
        raise ValueError(
            "Access denied. A valid instructor account is required."
        )

    user_id = user["User_ID"]
    user_name = user["Name"]

    session_active = True
    logout_requested = False

    current_page = "Dashboard"
    search_job = None
    explore_job = None

    explore_query = ""
    mystery_category = "All Categories"
    mystery_book_id = None

    details_window = None
    test_bank_ids = None

    # ================= MAIN WINDOW =================

    root = tk.Tk()

    root.title("MIDAD | Instructor Dashboard")
    root.geometry("1200x780")
    root.minsize(1050, 700)
    root.configure(bg=BACKGROUND)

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
    ).pack(pady=(0, 40))

    # ================= MAIN CONTENT =================

    main_content = tk.Frame(
        root,
        bg=BACKGROUND
    )

    main_content.pack(
        side="left",
        fill="both",
        expand=True
    )

    # ================= HEADER =================

    header = tk.Frame(
        main_content,
        bg=WHITE,
        height=90
    )

    header.pack(fill="x")
    header.pack_propagate(False)

    # ================= SEARCH BAR =================

    search_container = tk.Frame(
        header,
        bg=BACKGROUND,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    search_container.place(
        relx=0.40,
        rely=0.5,
        anchor="center",
        width=410,
        height=44
    )

    search_entry = tk.Entry(
        search_container,
        font=("Arial", 11),
        bg=BACKGROUND,
        fg=GRAY,
        relief="flat",
        borderwidth=0
    )

    search_entry.pack(
        side="left",
        fill="both",
        expand=True,
        padx=15,
        pady=10
    )

    placeholder = "Search by book title"

    search_entry.insert(0, placeholder)

    # ================= USER INFORMATION =================

    user_frame = tk.Frame(
        header,
        bg=WHITE
    )

    user_frame.place(
        relx=0.97,
        rely=0.5,
        anchor="e"
    )

    tk.Label(
        user_frame,
        text=f"Welcome, {user_name}",
        font=("Arial", 11, "bold"),
        bg=WHITE,
        fg=NAVY
    ).pack(anchor="e")

    tk.Label(
        user_frame,
        text="Instructor Account",
        font=("Arial", 9),
        bg=WHITE,
        fg=GRAY
    ).pack(anchor="e", pady=(4, 0))

    # ================= PAGE CONTENT =================

    content = tk.Frame(
        main_content,
        bg=BACKGROUND
    )

    content.pack(
        fill="both",
        expand=True,
        padx=35,
        pady=25
    )

    # ================= SEARCH RESULTS WINDOW =================

    suggestions_frame = tk.Frame(
        main_content,
        bg=BACKGROUND,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    results_canvas = tk.Canvas(
        suggestions_frame,
        bg=BACKGROUND,
        highlightthickness=0
    )

    results_scrollbar = tk.Scrollbar(
        suggestions_frame,
        orient="vertical",
        command=results_canvas.yview
    )

    results_inner_frame = tk.Frame(
        results_canvas,
        bg=BACKGROUND
    )

    results_window = results_canvas.create_window(
        (0, 0),
        window=results_inner_frame,
        anchor="nw"
    )

    results_canvas.configure(
        yscrollcommand=results_scrollbar.set
    )

    results_canvas.pack(
        side="left",
        fill="both",
        expand=True
    )

    results_scrollbar.pack(
        side="right",
        fill="y"
    )

    def update_search_scroll(event=None):

        results_canvas.configure(
            scrollregion=results_canvas.bbox("all")
        )

    def update_search_width(event):

        results_canvas.itemconfig(
            results_window,
            width=event.width
        )

    results_inner_frame.bind(
        "<Configure>",
        update_search_scroll
    )

    results_canvas.bind(
        "<Configure>",
        update_search_width
    )

    # ================= GENERAL UI HELPERS =================

    def clear_widgets(parent):

        for widget in parent.winfo_children():
            widget.destroy()

    def create_label(
        parent,
        text,
        size=10,
        color=TEXT,
        background=WHITE,
        bold=False,
        wraplength=700
    ):

        font = (
            ("Arial", size, "bold")
            if bold
            else ("Arial", size)
        )

        return tk.Label(
            parent,
            text=text,
            font=font,
            bg=background,
            fg=color,
            wraplength=wraplength,
            justify="left"
        )

    def create_button(
        parent,
        text,
        command,
        primary=True
    ):

        return tk.Button(
            parent,
            text=text,
            command=command,
            font=("Arial", 9, "bold"),
            bg=TEAL if primary else LIGHT_TEAL,
            fg=WHITE if primary else NAVY,
            activebackground=(
                "#24736F"
                if primary
                else "#D5ECEA"
            ),
            activeforeground=(
                WHITE if primary else NAVY
            ),
            relief="flat",
            padx=18,
            pady=9,
            cursor="hand2"
        )

    def create_card(parent):

        card = tk.Frame(
            parent,
            bg=WHITE,
            highlightbackground=BORDER,
            highlightthickness=1,
            padx=20,
            pady=18
        )

        card.pack(
            fill="x",
            pady=7
        )

        return card

    def create_scrollable_page(parent):

        canvas = tk.Canvas(
            parent,
            bg=BACKGROUND,
            highlightthickness=0
        )

        scrollbar = tk.Scrollbar(
            parent,
            orient="vertical",
            command=canvas.yview
        )

        inner_frame = tk.Frame(
            canvas,
            bg=BACKGROUND
        )

        window_id = canvas.create_window(
            (0, 0),
            window=inner_frame,
            anchor="nw"
        )

        canvas.configure(
            yscrollcommand=scrollbar.set
        )

        canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        scrollbar.pack(
            side="right",
            fill="y"
        )

        def update_scroll(event=None):

            canvas.configure(
                scrollregion=canvas.bbox("all")
            )

        def update_width(event):

            canvas.itemconfig(
                window_id,
                width=event.width
            )

        inner_frame.bind(
            "<Configure>",
            update_scroll
        )

        canvas.bind(
            "<Configure>",
            update_width
        )

        return inner_frame

    def create_page_heading(
        parent,
        title,
        description,
        refresh_command=None
    ):

        heading_frame = tk.Frame(
            parent,
            bg=BACKGROUND
        )

        heading_frame.pack(
            fill="x",
            pady=(0, 20)
        )

        text_frame = tk.Frame(
            heading_frame,
            bg=BACKGROUND
        )

        text_frame.pack(
            side="left",
            fill="both",
            expand=True
        )

        create_label(
            text_frame,
            title,
            size=23,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w")

        create_label(
            text_frame,
            description,
            size=11,
            color=GRAY,
            background=BACKGROUND
        ).pack(anchor="w", pady=(6, 0))

        if refresh_command is not None:

            create_button(
                heading_frame,
                "Refresh",
                refresh_command,
                primary=False
            ).pack(
                side="right",
                padx=(10, 0)
            )

    def create_empty_state(
        parent,
        title,
        description,
        symbol=None
    ):

        card = create_card(parent)

        if symbol:

            create_label(
                card,
                symbol,
                size=35,
                color=TEAL
            ).pack(pady=(10, 8))

        create_label(
            card,
            title,
            size=15,
            color=NAVY,
            bold=True
        ).pack(pady=(8, 5))

        create_label(
            card,
            description,
            size=10,
            color=GRAY
        ).pack(pady=(5, 12))

    # ================= SESSION CHECK =================

    def check_session():

        if not session_active:
            return False

        return True

    # ================= SEARCH HELPERS =================

    def cancel_search_job():

        nonlocal search_job

        if search_job is not None:

            root.after_cancel(search_job)
            search_job = None

    def cancel_explore_job():

        nonlocal explore_job

        if explore_job is not None:

            root.after_cancel(explore_job)
            explore_job = None

    def hide_search_results():

        cancel_search_job()
        suggestions_frame.place_forget()

    def clear_search():

        hide_search_results()

        search_entry.delete(0, "end")
        search_entry.insert(0, placeholder)
        search_entry.config(fg=GRAY)

    def focus_in(event):

        if search_entry.get() == placeholder:

            search_entry.delete(0, "end")
            search_entry.config(fg=TEXT)

    def focus_out(event):

        if not search_entry.get().strip():

            search_entry.delete(0, "end")
            search_entry.insert(0, placeholder)
            search_entry.config(fg=GRAY)

    search_entry.bind("<FocusIn>", focus_in)
    search_entry.bind("<FocusOut>", focus_out)

    # ================= BOOK DETAILS WINDOW =================

    def close_book_details():

        nonlocal details_window

        if details_window is not None:

            if details_window.winfo_exists():
                details_window.destroy()

            details_window = None

    def show_book_details(book_id):

        nonlocal details_window

        if not check_session():
            return

        book = get_book_details(
            book_id,
            user_id
        )

        if book is None:

            messagebox.showerror(
                "Book Not Found",
                "This book is unavailable or cannot be accessed.",
                parent=root
            )

            return

        close_book_details()

        details_window = tk.Toplevel(root)

        details_window.title(
            "MIDAD | Book Details"
        )

        details_window.geometry("680x560")
        details_window.minsize(600, 480)
        details_window.configure(bg=BACKGROUND)

        details_window.transient(root)

        details_window.protocol(
            "WM_DELETE_WINDOW",
            close_book_details
        )

        details_content = tk.Frame(
            details_window,
            bg=BACKGROUND
        )

        details_content.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=25
        )

        inner = create_scrollable_page(
            details_content
        )

        create_page_heading(
            inner,
            "Book Details",
            "View book information and availability."
        )

        create_book_card(
            inner,
            book,
            show_details=False
        )

        create_button(
            inner,
            "Close",
            close_book_details,
            primary=False
        ).pack(anchor="w", pady=15)

    # ================= PAGE REFRESH =================

    def refresh_current_page():

        if not check_session():
            return

        search_text = search_entry.get().strip()

        search_visible = bool(
            suggestions_frame.winfo_ismapped()
        )

        navigate_page(
            current_page,
            reset_search=False
        )

        if (
            search_visible
            and search_text
            and search_text != placeholder
        ):
            perform_search()

    def refresh_after_action():

        close_book_details()
        refresh_current_page()

    # ================= FAVORITE ACTIONS =================

    def handle_add_favorite(book):

        if not check_session():
            return

        result = add_to_favorites(
            user_id,
            book["Book_ID"]
        )

        if result == "added":

            messagebox.showinfo(
                "My Favorites",
                f"{book['Title']} has been added "
                "to your favorites.",
                parent=root
            )

            refresh_after_action()

        elif result == "exists":

            messagebox.showinfo(
                "My Favorites",
                "This book is already in your favorites.",
                parent=root
            )

        elif result == "not_found":

            messagebox.showerror(
                "Book Not Found",
                "This book is no longer available "
                "or cannot be accessed.",
                parent=root
            )

            refresh_after_action()

        elif result == "access_denied":

            messagebox.showerror(
                "Access Denied",
                "You are not authorized to perform "
                "this action.",
                parent=root
            )

        else:

            messagebox.showerror(
                "Favorites Error",
                "Could not add this book to your favorites. "
                "Please try again.",
                parent=root
            )

    def handle_remove_favorite(book):

        if not check_session():
            return

        confirmed = messagebox.askyesno(
            "Remove Favorite",
            f"Are you sure you want to remove:\n\n"
            f"{book['Title']}\n\n"
            "from your favorites?",
            parent=root
        )

        if not confirmed:
            return

        result = remove_from_favorites(
            user_id,
            book["Book_ID"]
        )

        if result == "removed":

            messagebox.showinfo(
                "My Favorites",
                f"{book['Title']} has been removed "
                "from your favorites.",
                parent=root
            )

            refresh_after_action()

        elif result == "not_found":

            messagebox.showwarning(
                "My Favorites",
                "This book is no longer in your favorites.",
                parent=root
            )

            refresh_after_action()

        elif result == "access_denied":

            messagebox.showerror(
                "Access Denied",
                "You are not authorized to perform "
                "this action.",
                parent=root
            )

        else:

            messagebox.showerror(
                "Favorites Error",
                "Could not remove this book. "
                "Please try again.",
                parent=root
            )

    # ================= BORROW BOOK =================

    def handle_borrow(book):

        if not check_session():
            return

        latest_book = get_book_details(
            book["Book_ID"],
            user_id
        )

        if latest_book is None:

            messagebox.showerror(
                "Book Not Found",
                "This book could not be found "
                "or cannot be accessed.",
                parent=root
            )

            refresh_after_action()
            return

        if latest_book["Available_Copies"] <= 0:

            permission = can_join_waiting_list(
                user_id,
                latest_book["Book_ID"]
            )

            if permission == "borrowed":

                messagebox.showwarning(
                    "Already Borrowed",
                    "You have already borrowed this book.",
                    parent=root
                )

            elif permission == "exists":

                messagebox.showinfo(
                    "Waiting List",
                    "You already have an active waiting "
                    "request or reservation for this book. "
                    "Please check your Waiting List.",
                    parent=root
                )

            elif permission == "allowed":

                join = messagebox.askyesno(
                    "Book Unavailable",
                    "No copies are currently available.\n\n"
                    "Would you like to join the waiting list?",
                    parent=root
                )

                if join:
                    handle_join_waiting(latest_book)

            elif permission == "available":

                messagebox.showinfo(
                    "Book Available",
                    "A copy has become available. "
                    "Please try borrowing again.",
                    parent=root
                )

            else:

                messagebox.showwarning(
                    "Book Unavailable",
                    "Unable to borrow this book at present.",
                    parent=root
                )

            refresh_after_action()
            return

        confirmed = messagebox.askyesno(
            "Confirm Borrowing",
            f"Do you want to borrow:\n\n"
            f"{latest_book['Title']}\n\n"
            "Loan period: 7 days.\n\n"
            "Please visit the university library "
            "to obtain the physical book.",
            parent=root
        )

        if not confirmed:
            return

        result = borrow_book(
            user_id,
            latest_book["Book_ID"]
        )

        if result == "success":

            borrowings = get_student_borrowings(
                user_id
            )

            active_record = next(
                (
                    record
                    for record in borrowings
                    if (
                        record["Book_ID"]
                        == latest_book["Book_ID"]
                        and record["Status"] == "Borrowed"
                    )
                ),
                None
            )

            if active_record:

                date_information = (
                    f"Borrow Date: "
                    f"{active_record['Borrow_Date']}\n"
                    f"Due Date: "
                    f"{active_record['Due_Date']}"
                )

            else:

                date_information = (
                    "Loan period: 7 days.\n"
                    "Check My Borrowings for your due date."
                )

            messagebox.showinfo(
                "Borrowing Successful",
                f"You have successfully borrowed:\n\n"
                f"{latest_book['Title']}\n\n"
                f"{date_information}\n\n"
                "Please obtain the physical book "
                "from the university library.",
                parent=root
            )

            refresh_after_action()

        elif result == "already_borrowed":

            messagebox.showwarning(
                "Already Borrowed",
                "You have already borrowed this book.",
                parent=root
            )

            refresh_after_action()

        elif result == "unavailable":

            join = messagebox.askyesno(
                "Book Unavailable",
                "This book is no longer available.\n\n"
                "Would you like to join the waiting list?",
                parent=root
            )

            if join:
                handle_join_waiting(latest_book)

            refresh_after_action()

        elif result == "reserved":

            messagebox.showinfo(
                "Ready for Pickup",
                "You already have a reservation "
                "for this book.\n\n"
                "Please visit the university library "
                "before the pickup deadline.",
                parent=root
            )

            navigate_page("Waiting List")

        elif result == "waiting":

            messagebox.showinfo(
                "Waiting List",
                "You are already on the waiting list "
                "for this book.",
                parent=root
            )

            navigate_page("Waiting List")

        elif result == "not_found":

            messagebox.showerror(
                "Book Not Found",
                "This book could not be found "
                "or cannot be accessed.",
                parent=root
            )

            refresh_after_action()

        elif result == "access_denied":

            messagebox.showerror(
                "Access Denied",
                "You are not authorized to borrow this book.",
                parent=root
            )

        else:

            messagebox.showerror(
                "Borrowing Error",
                "Unable to borrow this book. "
                "Please try again.",
                parent=root
            )

    # ================= JOIN WAITING LIST =================

    def handle_join_waiting(book):

        if not check_session():
            return

        permission = can_join_waiting_list(
            user_id,
            book["Book_ID"]
        )

        if permission == "borrowed":

            messagebox.showwarning(
                "Waiting List Not Allowed",
                "You cannot join the waiting list because "
                "you already have this book.",
                parent=root
            )

            return

        if permission == "exists":

            messagebox.showinfo(
                "Waiting List",
                "You already have an active waiting "
                "request or reservation for this book.",
                parent=root
            )

            return

        if permission == "available":

            messagebox.showinfo(
                "Book Available",
                "This book is currently available. "
                "You can borrow it directly.",
                parent=root
            )

            refresh_after_action()
            return

        if permission == "not_found":

            messagebox.showerror(
                "Book Not Found",
                "This book could not be found "
                "or cannot be accessed.",
                parent=root
            )

            refresh_after_action()
            return

        if permission in (
            "access_denied",
            "invalid_user"
        ):

            messagebox.showerror(
                "Access Denied",
                "You are not authorized to join "
                "this waiting list.",
                parent=root
            )

            return

        if permission != "allowed":

            messagebox.showerror(
                "Waiting List Error",
                "Could not verify your waiting list "
                "eligibility. Please try again.",
                parent=root
            )

            return

        confirmed = messagebox.askyesno(
            "Join Waiting List",
            f"Would you like to join the waiting list for:\n\n"
            f"{book['Title']}?",
            parent=root
        )

        if not confirmed:
            return

        result = join_waiting_list(
            user_id,
            book["Book_ID"]
        )

        if result == "joined":

            messagebox.showinfo(
                "Waiting List",
                "You have successfully joined "
                "the waiting list for:\n\n"
                f"{book['Title']}\n\n"
                "Check your Waiting List for "
                "your current queue position.",
                parent=root
            )

            refresh_after_action()

        elif result == "borrowed":

            messagebox.showwarning(
                "Waiting List Not Allowed",
                "You have already borrowed this book.",
                parent=root
            )

        elif result == "exists":

            messagebox.showinfo(
                "Waiting List",
                "You are already in the waiting list.",
                parent=root
            )

        elif result == "available":

            messagebox.showinfo(
                "Book Available",
                "This book is now available "
                "for borrowing.",
                parent=root
            )

            refresh_after_action()

        elif result == "not_found":

            messagebox.showerror(
                "Book Not Found",
                "This book could not be found.",
                parent=root
            )

            refresh_after_action()

        elif result in (
            "access_denied",
            "invalid_user"
        ):

            messagebox.showerror(
                "Access Denied",
                "You are not authorized to perform "
                "this action.",
                parent=root
            )

        else:

            messagebox.showerror(
                "Waiting List Error",
                "Could not join the waiting list. "
                "Please try again.",
                parent=root
            )

    # ================= LEAVE WAITING LIST =================

    def handle_leave_waiting(book):

        if not check_session():
            return

        if book["Status"] == "Ready for Pickup":

            confirmation_text = (
                f"Are you sure you want to cancel "
                f"your reservation for:\n\n"
                f"{book['Title']}?\n\n"
                "The reserved copy will be released."
            )

        else:

            confirmation_text = (
                "Are you sure you want to leave "
                "the waiting list for:\n\n"
                f"{book['Title']}?"
            )

        confirmed = messagebox.askyesno(
            "Leave Waiting List",
            confirmation_text,
            parent=root
        )

        if not confirmed:
            return

        result = leave_waiting_list(
            user_id,
            book["Waiting_ID"]
        )

        if result == "cancelled":

            messagebox.showinfo(
                "Waiting List",
                "Your waiting request or reservation "
                "has been cancelled successfully.",
                parent=root
            )

            refresh_after_action()

        elif result == "not_found":

            messagebox.showwarning(
                "Waiting List",
                "This waiting request is no longer active.",
                parent=root
            )

            refresh_after_action()

        elif result == "access_denied":

            messagebox.showerror(
                "Access Denied",
                "You are not authorized to cancel "
                "this request.",
                parent=root
            )

        else:

            messagebox.showerror(
                "Waiting List Error",
                "Could not cancel your waiting request. "
                "Please try again.",
                parent=root
            )

    # ================= USER BOOK STATE =================

    def get_user_book_state():

        borrowings = get_student_borrowings(
            user_id
        )

        waiting_requests = get_student_waiting_list(
            user_id
        )

        active_borrowed_ids = {
            record["Book_ID"]
            for record in borrowings
            if record["Status"] == "Borrowed"
        }

        active_waiting = {
            record["Book_ID"]: record["Status"]
            for record in waiting_requests
        }

        return active_borrowed_ids, active_waiting

    # ================= BOOK CARD =================

    def create_book_card(
        parent,
        book,
        show_actions=True,
        show_details=True,
        favorite_mode=False,
        book_state=None
    ):

        card = create_card(parent)

        info_frame = tk.Frame(
            card,
            bg=WHITE
        )

        info_frame.pack(fill="x")

        cover_book = dict(book)
        if test_bank_ids is not None and "Is_Test_Bank" not in cover_book:
            cover_book["Is_Test_Bank"] = int(
                book["Book_ID"] in test_bank_ids
            )

        cover_label = tk.Label(info_frame, bg=WHITE)
        set_cover_on_label(cover_label, cover_book, size=(90, 120))
        cover_label.pack(side="left", anchor="n", padx=(0, 18))

        details_frame = tk.Frame(
            info_frame,
            bg=WHITE
        )

        details_frame.pack(
            side="left",
            fill="x",
            expand=True
        )


        create_label(
            details_frame,
            book["Title"],
            size=13,
            color=NAVY,
            bold=True
        ).pack(anchor="w")

        create_label(
            details_frame,
            f"Author: {book['Author']}",
            color=GRAY
        ).pack(anchor="w", pady=(5, 3))

        category = (
            book.get("Category_Name")
            or "Not specified"
        )

        create_label(
            details_frame,
            f"Category: {category}",
            size=9,
            color=GRAY
        ).pack(anchor="w")

        description = (
            book.get("Description")
            or "No description available."
        )

        create_label(
            details_frame,
            f"Description: {description}",
            size=9
        ).pack(anchor="w", pady=(7, 5))

        available = book.get(
            "Available_Copies",
            0
        )

        total = book.get(
            "Total_Copies",
            available
        )

        create_label(
            details_frame,
            f"Total Copies: {total}",
            size=9,
            color=GRAY
        ).pack(anchor="w", pady=2)

        if available > 0:

            availability_text = (
                f"Available Copies: {available}"
            )

            availability_color = TEAL

        else:

            availability_text = (
                "Currently Unavailable | Available Copies: 0"
            )

            availability_color = RED

        create_label(
            details_frame,
            availability_text,
            size=9,
            color=availability_color,
            bold=True
        ).pack(anchor="w", pady=(5, 0))

        if "Borrowing_Count" in book:

            create_label(
                details_frame,
                f"Borrowed {book['Borrowing_Count']} times",
                size=9,
                color=TEAL,
                bold=True
            ).pack(anchor="w", pady=(5, 0))

        def adjust_book_text(event):
            for widget in details_frame.winfo_children():
                if isinstance(widget, tk.Label):
                    widget.configure(wraplength=max(80, event.width - 8))

        details_frame.bind("<Configure>", adjust_book_text)

        if not show_actions:
            return card

        buttons_frame = tk.Frame(
            card,
            bg=WHITE
        )

        buttons_frame.pack(
            fill="x",
            pady=(15, 0)
        )

        if show_details:

            create_button(
                buttons_frame,
                "View Details",
                lambda b=book: show_book_details(
                    b["Book_ID"]
                ),
                primary=False
            ).pack(
                side="left",
                padx=(0, 8)
            )

        if favorite_mode:

            create_button(
                buttons_frame,
                "Remove Favorite",
                lambda b=book: handle_remove_favorite(b),
                primary=False
            ).pack(
                side="left",
                padx=(0, 8)
            )

        else:

            create_button(
                buttons_frame,
                "♡ Add to Favorite",
                lambda b=book: handle_add_favorite(b),
                primary=False
            ).pack(
                side="left",
                padx=(0, 8)
            )

        if book_state is None:

            book_state = get_user_book_state()

        borrowed_ids, waiting_statuses = book_state

        book_id = book["Book_ID"]

        if book_id in borrowed_ids:

            create_label(
                buttons_frame,
                "Already Borrowed",
                size=9,
                color=ORANGE,
                bold=True
            ).pack(side="left", padx=5)

        elif book_id in waiting_statuses:

            status = waiting_statuses[book_id]

            if status == "Ready for Pickup":

                create_label(
                    buttons_frame,
                    "Ready for Pickup",
                    size=9,
                    color=TEAL,
                    bold=True
                ).pack(side="left", padx=5)

            else:

                create_label(
                    buttons_frame,
                    "Already in Waiting List",
                    size=9,
                    color=ORANGE,
                    bold=True
                ).pack(side="left", padx=5)

        elif available > 0:

            create_button(
                buttons_frame,
                "Borrow",
                lambda b=book: handle_borrow(b)
            ).pack(side="left")

        else:

            create_button(
                buttons_frame,
                "Join Waiting List",
                lambda b=book: handle_join_waiting(b)
            ).pack(side="left")

        return card

    # ================= SEARCH RESULTS =================

    def display_search_results(books):

        clear_widgets(results_inner_frame)

        top_frame = tk.Frame(
            results_inner_frame,
            bg=BACKGROUND
        )

        top_frame.pack(
            fill="x",
            padx=12,
            pady=10
        )

        create_label(
            top_frame,
            f"Search Results ({len(books)})",
            size=12,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(side="left")

        create_button(
            top_frame,
            "Close",
            hide_search_results,
            primary=False
        ).pack(side="right")

        if not books:

            create_empty_state(
                results_inner_frame,
                "No Books Found",
                "Try searching with another book title."
            )

            return

        book_state = get_user_book_state()

        for book in books:

            create_book_card(
                results_inner_frame,
                book,
                book_state=book_state
            )

        results_canvas.yview_moveto(0)

    def perform_search():

        nonlocal search_job

        search_job = None

        if not check_session():
            return

        search_text = search_entry.get().strip()

        if (
            not search_text
            or search_text == placeholder
        ):

            hide_search_results()
            return

        books = search_books(
            search_text,
            user_id
        )

        refresh_cover_types()
        display_search_results(books)

        suggestions_frame.place(
            relx=0.5,
            y=90,
            anchor="n",
            relwidth=0.94,
            relheight=0.78
        )

        suggestions_frame.lift()

    def search_while_typing(event=None):

        nonlocal search_job

        cancel_search_job()

        search_text = search_entry.get().strip()

        if (
            not search_text
            or search_text == placeholder
        ):

            hide_search_results()
            return

        search_job = root.after(
            350,
            perform_search
        )

    def submit_search(event=None):

        cancel_search_job()

        search_text = search_entry.get().strip()

        if (
            not search_text
            or search_text == placeholder
        ):

            messagebox.showwarning(
                "Empty Search",
                "Please enter a book title.",
                parent=root
            )

            return

        perform_search()

    search_entry.bind(
        "<KeyRelease>",
        search_while_typing
    )

    search_entry.bind(
        "<Return>",
        submit_search
    )

    search_entry.bind(
        "<Escape>",
        lambda event: hide_search_results()
    )

    tk.Button(
        search_container,
        text="Search",
        font=("Arial", 9, "bold"),
        bg=TEAL,
        fg=WHITE,
        activebackground="#24736F",
        activeforeground=WHITE,
        relief="flat",
        padx=12,
        cursor="hand2",
        command=submit_search
    ).pack(
        side="right",
        fill="y"
    )

    # ================= MY FAVORITES PAGE =================

    def show_my_favorites(parent):

        create_page_heading(
            parent,
            "My Favorites",
            "View and manage the books you have "
            "added to your favorites.",
            refresh_current_page
        )

        favorite_books = get_student_favorites(
            user_id
        )

        if not favorite_books:

            create_empty_state(
                parent,
                "Your Favorites List Is Empty",
                "Explore books and add them "
                "to your favorites.",
                "♡"
            )

            return

        create_label(
            parent,
            f"Your Favorite Books ({len(favorite_books)})",
            size=17,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w", pady=(0, 15))

        book_state = get_user_book_state()

        for book in favorite_books:

            create_book_card(
                parent,
                book,
                favorite_mode=True,
                book_state=book_state
            )

    # ================= BORROWING CARD =================

    def create_borrowing_card(
        parent,
        book
    ):

        card = create_card(parent)

        create_label(
            card,
            book["Title"],
            size=13,
            color=NAVY,
            bold=True
        ).pack(anchor="w")

        create_label(
            card,
            f"Author: {book['Author']}",
            color=GRAY
        ).pack(anchor="w", pady=(5, 12))

        create_label(
            card,
            f"Borrow Date: {book['Borrow_Date']}",
            size=9
        ).pack(anchor="w", pady=2)

        create_label(
            card,
            f"Due Date: {book['Due_Date']}",
            size=9
        ).pack(anchor="w", pady=2)

        status = book.get(
            "Display_Status",
            book["Status"]
        )

        if book["Status"] == "Returned":

            create_label(
                card,
                f"Return Date: {book['Return_Date']}",
                size=9
            ).pack(anchor="w", pady=2)

            create_label(
                card,
                "Status: Returned",
                size=10,
                color=TEAL,
                bold=True
            ).pack(anchor="w", pady=(8, 0))

        else:

            status_color = (
                RED if status == "Overdue"
                else TEAL
            )

            create_label(
                card,
                f"Status: {status}",
                size=10,
                color=status_color,
                bold=True
            ).pack(anchor="w", pady=(8, 5))

            if status == "Overdue":

                create_label(
                    card,
                    "This book is overdue. Please return "
                    "it to the university library.",
                    size=9,
                    color=RED,
                    bold=True
                ).pack(anchor="w", pady=(5, 0))

            create_label(
                card,
                "Please return the physical book to "
                "the university library. The administrator "
                "will confirm your return.",
                size=9,
                color=GRAY
            ).pack(anchor="w", pady=(8, 0))

    # ================= MY BORROWINGS PAGE =================

    def show_my_borrowings(parent):

        create_page_heading(
            parent,
            "My Borrowings",
            "View your current and previous borrowings.",
            refresh_current_page
        )

        borrowings = get_student_borrowings(
            user_id
        )

        current_borrowings = [
            book
            for book in borrowings
            if book["Status"] == "Borrowed"
        ]

        previous_borrowings = [
            book
            for book in borrowings
            if book["Status"] == "Returned"
        ]

        create_label(
            parent,
            f"Currently Borrowed ({len(current_borrowings)})",
            size=17,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w", pady=(0, 15))

        if current_borrowings:

            for book in current_borrowings:

                create_borrowing_card(
                    parent,
                    book
                )

        else:

            create_empty_state(
                parent,
                "No Current Borrowings",
                "You have no currently borrowed books."
            )

        create_label(
            parent,
            f"Previous Borrowings ({len(previous_borrowings)})",
            size=17,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w", pady=(30, 15))

        if previous_borrowings:

            for book in previous_borrowings:

                create_borrowing_card(
                    parent,
                    book
                )

        else:

            create_empty_state(
                parent,
                "No Previous Borrowings",
                "Your borrowing history will appear here."
            )

    # ================= RETURN BOOKS PAGE =================

    def show_return_books(parent):

        create_page_heading(
            parent,
            "Return Books",
            "View books that have been returned "
            "to the university library.",
            refresh_current_page
        )

        information_card = create_card(parent)

        create_label(
            information_card,
            "How to Return a Book",
            size=13,
            color=NAVY,
            bold=True
        ).pack(anchor="w")

        create_label(
            information_card,
            "Return the physical book to the university "
            "library. The administrator will confirm "
            "the return and update your borrowing record.",
            color=GRAY
        ).pack(anchor="w", pady=(8, 0))

        borrowings = get_student_borrowings(
            user_id
        )

        returned_books = [
            book
            for book in borrowings
            if book["Status"] == "Returned"
        ]

        create_label(
            parent,
            f"Returned Books ({len(returned_books)})",
            size=17,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w", pady=(20, 15))

        if returned_books:

            for book in returned_books:

                create_borrowing_card(
                    parent,
                    book
                )

        else:

            create_empty_state(
                parent,
                "No Returned Books",
                "You have not returned any books yet."
            )

    # ================= WAITING LIST PAGE =================

    def show_waiting_list(parent):

        create_page_heading(
            parent,
            "Waiting List",
            "View and manage the books you "
            "are waiting for.",
            refresh_current_page
        )

        waiting_books = get_student_waiting_list(
            user_id
        )

        if not waiting_books:

            create_empty_state(
                parent,
                "Your Waiting List Is Empty",
                "Explore unavailable books and "
                "join their waiting lists.",
                "☷"
            )

            return

        create_label(
            parent,
            f"Your Waiting Requests ({len(waiting_books)})",
            size=17,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w", pady=(0, 15))

        for book in waiting_books:

            card = create_card(parent)

            create_label(
                card,
                book["Title"],
                size=13,
                color=NAVY,
                bold=True
            ).pack(anchor="w")

            create_label(
                card,
                f"Author: {book['Author']}",
                color=GRAY
            ).pack(anchor="w", pady=(5, 10))

            create_label(
                card,
                f"Request Date: {book['Request_Date']}",
                size=9
            ).pack(anchor="w", pady=2)

            if book["Status"] == "Waiting":

                create_label(
                    card,
                    f"Queue Position: "
                    f"{book['Queue_Position']}",
                    color=TEAL,
                    bold=True
                ).pack(anchor="w", pady=(7, 2))

                create_label(
                    card,
                    "Status: Waiting",
                    color=ORANGE,
                    bold=True
                ).pack(anchor="w", pady=2)

                create_label(
                    card,
                    "Your queue position will update "
                    "when copies become available.",
                    size=9,
                    color=GRAY
                ).pack(anchor="w", pady=(5, 0))

                button_text = "Leave Waiting List"

            elif book["Status"] == "Ready for Pickup":

                create_label(
                    card,
                    "Status: Ready for Pickup",
                    color=TEAL,
                    bold=True
                ).pack(anchor="w", pady=(7, 2))

                create_label(
                    card,
                    f"Pickup Deadline: "
                    f"{book['Pickup_Deadline']}",
                    size=9,
                    color=RED,
                    bold=True
                ).pack(anchor="w", pady=2)

                create_label(
                    card,
                    "Please visit the university library "
                    "to collect your reserved book "
                    "before the pickup deadline.",
                    color=TEXT
                ).pack(anchor="w", pady=(8, 3))

                create_label(
                    card,
                    "Your reservation is valid for 3 days. "
                    "The administrator will confirm collection, "
                    "and your 7-day borrowing period will begin.",
                    size=9,
                    color=GRAY
                ).pack(anchor="w", pady=(3, 0))

                button_text = "Cancel Reservation"

            else:

                continue

            create_button(
                card,
                button_text,
                lambda b=book: handle_leave_waiting(b),
                primary=False
            ).pack(anchor="w", pady=(15, 0))

    # ================= YOU MAY LIKE PAGE =================

    def show_you_may_like(parent):

        create_page_heading(
            parent,
            "You May Like",
            "Explore up to five of the most borrowed "
            "books available to your account. "
            "Recommendations are based on borrowing records.",
            refresh_current_page
        )

        most_borrowed_books = get_most_borrowed_books(
            user_id
        )

        if not most_borrowed_books:

            create_empty_state(
                parent,
                "No Books to Recommend Yet",
                "Books will appear here once "
                "borrowing records are available.",
                "✦"
            )

            return

        book_state = get_user_book_state()

        for index, book in enumerate(
            most_borrowed_books,
            start=1
        ):

            create_label(
                parent,
                f"Recommendation #{index}",
                size=12,
                color=TEAL,
                background=BACKGROUND,
                bold=True
            ).pack(anchor="w", pady=(10, 0))

            create_book_card(
                parent,
                book,
                book_state=book_state
            )

    # ================= MYSTERY BORROW PAGE =================

    def show_mystery_borrow(parent):

        nonlocal mystery_category
        nonlocal mystery_book_id

        create_page_heading(
            parent,
            "Mystery Borrow",
            "Discover a random available book "
            "from your preferred category."
        )

        category_frame = create_card(parent)

        create_label(
            category_frame,
            "Choose a Book Category",
            size=14,
            color=NAVY,
            bold=True
        ).pack(anchor="w", pady=(0, 12))

        categories = get_book_categories()

        category_map = {
            "All Categories": None
        }

        for category in categories:

            category_map[
                category["Category_Name"]
            ] = category["Category_ID"]

        if mystery_category not in category_map:

            mystery_category = "All Categories"

        selected_category = tk.StringVar(
            value=mystery_category
        )

        category_dropdown = ttk.Combobox(
            category_frame,
            textvariable=selected_category,
            values=list(category_map.keys()),
            state="readonly",
            font=("Arial", 10),
            width=38
        )

        category_dropdown.pack(
            anchor="w",
            pady=(0, 18)
        )

        result_frame = tk.Frame(
            parent,
            bg=BACKGROUND
        )

        result_frame.pack(fill="x")

        def display_mystery_book(book):

            clear_widgets(result_frame)

            create_label(
                result_frame,
                "Your Mystery Book",
                size=17,
                color=TEAL,
                background=BACKGROUND,
                bold=True
            ).pack(anchor="w", pady=(15, 8))

            create_book_card(
                result_frame,
                book
            )

        def reveal_random_book():

            nonlocal mystery_category
            nonlocal mystery_book_id

            if not check_session():
                return

            category_name = selected_category.get()

            if category_name not in category_map:

                messagebox.showwarning(
                    "Select Category",
                    "Please select a valid category.",
                    parent=root
                )

                return

            mystery_category = category_name

            book = get_random_book_by_category(
                category_map[category_name],
                user_id
            )

            clear_widgets(result_frame)

            if book is None:

                mystery_book_id = None

                create_empty_state(
                    result_frame,
                    "No Books Available",
                    "There are no eligible available books "
                    "in this category. Please choose "
                    "another category."
                )

                return

            mystery_book_id = book["Book_ID"]

            display_mystery_book(book)

        def category_changed(event=None):

            nonlocal mystery_category
            nonlocal mystery_book_id

            mystery_category = selected_category.get()
            mystery_book_id = None

            clear_widgets(result_frame)

        category_dropdown.bind(
            "<<ComboboxSelected>>",
            category_changed
        )

        create_button(
            category_frame,
            "Reveal My Mystery Book",
            reveal_random_book
        ).pack(anchor="w")

        if mystery_book_id is not None:

            previous_book = get_book_details(
                mystery_book_id,
                user_id
            )

            borrowed_ids, waiting_statuses = (
                get_user_book_state()
            )

            if (
                previous_book is not None
                and previous_book["Available_Copies"] > 0
                and mystery_book_id not in borrowed_ids
                and mystery_book_id not in waiting_statuses
            ):

                display_mystery_book(previous_book)

            else:

                mystery_book_id = None

                create_empty_state(
                    result_frame,
                    "Discover Another Book",
                    "Select Reveal My Mystery Book "
                    "to discover another available book."
                )

    # ================= EXPLORE BOOKS PAGE =================

    def show_explore_books(parent):

        nonlocal explore_query
        nonlocal explore_job

        create_page_heading(
            parent,
            "Explore Books",
            "Discover and explore the library collection.",
            refresh_current_page
        )

        filter_frame = create_card(parent)

        explore_placeholder = "Search books by title"

        explore_search = tk.Entry(
            filter_frame,
            font=("Arial", 11),
            bg=WHITE,
            fg=TEXT if explore_query else GRAY,
            relief="flat"
        )

        explore_search.pack(
            side="left",
            fill="x",
            expand=True,
            padx=8,
            pady=5
        )

        explore_search.insert(
            0,
            explore_query or explore_placeholder
        )

        def explore_focus_in(event):

            if (
                explore_search.get()
                == explore_placeholder
            ):

                explore_search.delete(0, "end")
                explore_search.config(fg=TEXT)

        def explore_focus_out(event):

            if not explore_search.get().strip():

                explore_search.delete(0, "end")

                explore_search.insert(
                    0,
                    explore_placeholder
                )

                explore_search.config(fg=GRAY)

        explore_search.bind(
            "<FocusIn>",
            explore_focus_in
        )

        explore_search.bind(
            "<FocusOut>",
            explore_focus_out
        )

        books_count_label = create_label(
            parent,
            "",
            size=16,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        )

        books_count_label.pack(
            anchor="w",
            pady=(15, 10)
        )

        books_container = tk.Frame(
            parent,
            bg=BACKGROUND
        )

        books_container.pack(fill="x")

        def display_explore_books(books):

            clear_widgets(books_container)

            books_count_label.config(
                text=f"Library Collection ({len(books)} Books)"
            )

            if not books:

                create_empty_state(
                    books_container,
                    "No Books Found",
                    "Try searching with another book title."
                )

                return

            book_state = get_user_book_state()

            for book in books:

                create_book_card(
                    books_container,
                    book,
                    book_state=book_state
                )

        def filter_explore_books():

            nonlocal explore_query
            nonlocal explore_job

            explore_job = None

            if not check_session():
                return

            if not explore_search.winfo_exists():
                return

            search_text = explore_search.get().strip()

            if search_text == explore_placeholder:

                search_text = ""

            explore_query = search_text

            if not search_text:

                books = get_all_books(
                    user_id
                )

            else:

                books = search_books(
                    search_text,
                    user_id
                )

            display_explore_books(books)

        def schedule_explore_search(event=None):

            nonlocal explore_job

            cancel_explore_job()

            explore_job = root.after(
                350,
                filter_explore_books
            )

        def submit_explore_search(event=None):

            cancel_explore_job()
            filter_explore_books()

        def reset_explore_search():

            nonlocal explore_query

            cancel_explore_job()

            explore_query = ""

            explore_search.delete(0, "end")

            explore_search.insert(
                0,
                explore_placeholder
            )

            explore_search.config(fg=GRAY)

            filter_explore_books()

        create_button(
            filter_frame,
            "Search",
            submit_explore_search
        ).pack(side="left", padx=5)

        create_button(
            filter_frame,
            "Clear",
            reset_explore_search,
            primary=False
        ).pack(side="left")

        explore_search.bind(
            "<KeyRelease>",
            schedule_explore_search
        )

        explore_search.bind(
            "<Return>",
            submit_explore_search
        )

        filter_explore_books()

    # ================= TEST BANKS PAGE =================

    def load_test_bank_books(search_text="", failure_value=None):
        """Return Test Bank book records for the authenticated instructor."""

        connection = None
        cursor = None

        try:
            connection = create_connection()

            if connection is None:
                return [] if failure_value is None else failure_value

            cursor = connection.cursor(dictionary=True)

            cursor.execute(
                "SELECT Role FROM Users WHERE User_ID = %s",
                (user_id,)
            )
            account = cursor.fetchone()

            if account is None or account["Role"] != "Instructor":
                return [] if failure_value is None else failure_value

            query = """
                SELECT
                    B.Book_ID,
                    B.Title,
                    B.Author,
                    B.Description,
                    B.Total_Copies,
                    B.Available_Copies,
                    B.Cover_Image,
                    B.Is_Academic,
                    B.Category_ID,
                    1 AS Is_Test_Bank,
                    C.Category_Name
                FROM Test_Banks AS TB
                INNER JOIN Books AS B
                    ON TB.Book_ID = B.Book_ID
                LEFT JOIN Categories AS C
                    ON B.Category_ID = C.Category_ID
                WHERE B.Title LIKE %s
                ORDER BY B.Title ASC
            """

            cursor.execute(
                query,
                (f"%{search_text.strip()}%",)
            )
            return cursor.fetchall()

        except Exception as error:
            print("Load Test Banks Error:", error)
            return [] if failure_value is None else failure_value

        finally:
            if cursor is not None:
                try:
                    cursor.close()
                except Exception as error:
                    print("Test Banks Cursor Closing Error:", error)

            if connection is not None:
                try:
                    connection.close()
                except Exception as error:
                    print("Test Banks Connection Closing Error:", error)

    def refresh_cover_types():
        nonlocal test_bank_ids
        failure = object()
        records = load_test_bank_books(failure_value=failure)
        test_bank_ids = (
            None if records is failure
            else {record["Book_ID"] for record in records}
        )

    def show_test_banks(parent):
        create_page_heading(
            parent,
            "Test Banks",
            "Browse and borrow test bank books available to instructors.",
            refresh_current_page
        )

        search_frame = create_card(parent)

        test_bank_search = tk.Entry(
            search_frame,
            font=("Arial", 11),
            bg=WHITE,
            fg=TEXT,
            relief="flat"
        )
        test_bank_search.pack(
            side="left",
            fill="x",
            expand=True,
            padx=8,
            pady=6
        )

        test_bank_search.insert(0, "Search Test Banks by title")

        def focus_test_bank_search_in(event):
            if test_bank_search.get() == "Search Test Banks by title":
                test_bank_search.delete(0, "end")
                test_bank_search.config(fg=TEXT)

        def focus_test_bank_search_out(event):
            if not test_bank_search.get().strip():
                test_bank_search.delete(0, "end")
                test_bank_search.insert(0, "Search Test Banks by title")
                test_bank_search.config(fg=GRAY)

        test_bank_search.bind("<FocusIn>", focus_test_bank_search_in)
        test_bank_search.bind("<FocusOut>", focus_test_bank_search_out)

        results_frame = tk.Frame(parent, bg=BACKGROUND)
        results_frame.pack(fill="x")

        count_label = create_label(
            parent,
            "",
            size=16,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        )
        count_label.pack(anchor="w", pady=(15, 10))

        def display_test_banks():
            search_text = test_bank_search.get().strip()

            if search_text == "Search Test Banks by title":
                search_text = ""

            books = load_test_bank_books(search_text)
            clear_widgets(results_frame)

            count_label.config(
                text=f"Test Banks ({len(books)})"
            )

            if not books:
                create_empty_state(
                    results_frame,
                    "No Test Banks Found",
                    "No test bank books match your search."
                )
                return

            book_state = get_user_book_state()

            for book in books:
                create_book_card(
                    results_frame,
                    book,
                    book_state=book_state
                )

        def clear_test_bank_search():
            test_bank_search.delete(0, "end")
            test_bank_search.insert(0, "Search Test Banks by title")
            test_bank_search.config(fg=GRAY)
            display_test_banks()

        create_button(
            search_frame,
            "Search",
            display_test_banks
        ).pack(side="left", padx=5)

        create_button(
            search_frame,
            "Clear",
            clear_test_bank_search,
            primary=False
        ).pack(side="left")

        test_bank_search.bind("<Return>", lambda event: display_test_banks())

        display_test_banks()

    # ================= HOME DASHBOARD =================

    def show_dashboard(parent):

        create_label(
            parent,
            "Your Library, Your Space.",
            size=23,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w", pady=(0, 20))

        # ================= BANNER =================

        banner = tk.Frame(
            parent,
            bg=NAVY,
            height=190
        )

        banner.pack(
            fill="x",
            pady=(0, 30)
        )

        banner.pack_propagate(False)

        create_label(
            banner,
            "A World of Knowledge Awaits",
            size=23,
            color=WHITE,
            background=NAVY,
            bold=True
        ).pack(
            anchor="w",
            padx=30,
            pady=(35, 8)
        )

        create_label(
            banner,
            "Find your next favorite book at MIDAD.",
            size=11,
            color="#D5E0EC",
            background=NAVY
        ).pack(anchor="w", padx=30)

        create_button(
            banner,
            "EXPLORE BOOKS",
            lambda: navigate_page("Explore Books")
        ).pack(
            anchor="w",
            padx=30,
            pady=15
        )

        # ================= YOU MAY LIKE =================

        recommendations_header = tk.Frame(
            parent,
            bg=BACKGROUND
        )

        recommendations_header.pack(
            fill="x",
            pady=(0, 15)
        )

        create_label(
            recommendations_header,
            "You May Like",
            size=17,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(side="left")

        create_button(
            recommendations_header,
            "View All",
            lambda: navigate_page("You May Like"),
            primary=False
        ).pack(side="right")

        books_frame = tk.Frame(
            parent,
            bg=BACKGROUND
        )

        books_frame.pack(
            fill="x",
            pady=(0, 30)
        )

        most_borrowed_books = get_most_borrowed_books(
            user_id
        )

        if most_borrowed_books:

            for index, book in enumerate(
                most_borrowed_books
            ):

                books_frame.columnconfigure(
                    index,
                    weight=1,
                    uniform="recommendation"
                )

                book_card = tk.Frame(
                    books_frame,
                    bg=WHITE,
                    highlightbackground=BORDER,
                    highlightthickness=1,
                    padx=12,
                    pady=15
                )

                book_card.grid(
                    row=0,
                    column=index,
                    sticky="nsew",
                    padx=(0, 8)
                )

                create_label(
                    book_card,
                    "▤",
                    size=30,
                    color=TEAL
                ).pack(anchor="w")

                create_label(
                    book_card,
                    book["Title"],
                    size=11,
                    color=NAVY,
                    bold=True,
                    wraplength=120
                ).pack(anchor="w", pady=(10, 5))

                create_label(
                    book_card,
                    book["Author"],
                    size=9,
                    color=GRAY,
                    wraplength=120
                ).pack(anchor="w")

                create_label(
                    book_card,
                    f"Borrowed "
                    f"{book['Borrowing_Count']} times",
                    size=9,
                    color=TEAL,
                    wraplength=120
                ).pack(anchor="w", pady=(8, 0))

                create_button(
                    book_card,
                    "View Details",
                    lambda b=book: show_book_details(
                        b["Book_ID"]
                    ),
                    primary=False
                ).pack(
                    anchor="w",
                    pady=(12, 0)
                )

        else:

            create_empty_state(
                books_frame,
                "No Recommendations Yet",
                "Books will appear here once "
                "borrowing records are available."
            )

        # ================= QUICK ACCESS =================

        create_label(
            parent,
            "Quick Access",
            size=17,
            color=NAVY,
            background=BACKGROUND,
            bold=True
        ).pack(anchor="w", pady=(0, 15))

        quick_frame = tk.Frame(
            parent,
            bg=BACKGROUND
        )

        quick_frame.pack(fill="x")

        quick_items = [
            ("▤", "My Borrowings"),
            ("♡", "My Favorites"),
            ("☷", "Waiting List"),
            ("✦", "Mystery Borrow")
        ]

        for icon, name in quick_items:

            tk.Button(
                quick_frame,
                text=f"{icon}\n\n{name}",
                font=("Arial", 11, "bold"),
                bg=WHITE,
                fg=NAVY,
                activebackground=LIGHT_TEAL,
                activeforeground=NAVY,
                relief="flat",
                highlightbackground=BORDER,
                highlightthickness=1,
                pady=18,
                cursor="hand2",
                command=lambda page=name: navigate_page(
                    page
                )
            ).pack(
                side="left",
                fill="both",
                expand=True,
                padx=(0, 12)
            )

        # ================= FOOTER =================

        create_label(
            parent,
            "MIDAD | Smart University Library "
            "Management System",
            size=8,
            color=GRAY,
            background=BACKGROUND
        ).pack(pady=(30, 10))

    # ================= PAGE NAVIGATION =================

    navigation_buttons = {}

    def update_navigation():

        for page_name, button in (
            navigation_buttons.items()
        ):

            button.configure(
                bg=(
                    TEAL
                    if page_name == current_page
                    else NAVY
                )
            )

    def navigate_page(
        page_name,
        reset_search=True
    ):

        nonlocal current_page
        nonlocal explore_query
        nonlocal mystery_book_id

        if not check_session():
            return

        pages = {
            "Dashboard": show_dashboard,
            "Explore Books": show_explore_books,
            "My Borrowings": show_my_borrowings,
            "Return Books": show_return_books,
            "Waiting List": show_waiting_list,
            "My Favorites": show_my_favorites,
            "You May Like": show_you_may_like,
            "Mystery Borrow": show_mystery_borrow,
            "Test Banks": show_test_banks
        }

        if page_name not in pages:

            messagebox.showerror(
                "Navigation Error",
                "The requested page is unavailable.",
                parent=root
            )

            return

        cancel_explore_job()
        close_book_details()

        if reset_search:

            clear_search()

            if page_name != current_page:

                if page_name == "Explore Books":
                    explore_query = ""

                if page_name == "Mystery Borrow":
                    mystery_book_id = None

        else:

            hide_search_results()

        current_page = page_name

        clear_widgets(content)

        page_inner = create_scrollable_page(
            content
        )

        refresh_cover_types()
        pages[page_name](page_inner)

        update_navigation()

    # ================= SIDEBAR NAVIGATION =================

    navigation = [
        ("⌂", "Dashboard"),
        ("▤", "Explore Books"),
        ("▤", "My Borrowings"),
        ("↩", "Return Books"),
        ("☷", "Waiting List"),
        ("♡", "My Favorites"),
        ("✦", "You May Like"),
        ("?", "Mystery Borrow"),
        ("▣", "Test Banks")
    ]

    for icon, name in navigation:

        button = tk.Button(
            sidebar,
            text=f"  {icon}     {name}",
            font=("Arial", 11),
            bg=NAVY,
            fg=WHITE,
            activebackground=TEAL,
            activeforeground=WHITE,
            relief="flat",
            anchor="w",
            padx=20,
            pady=11,
            cursor="hand2",
            command=lambda page=name: navigate_page(
                page
            )
        )

        button.pack(
            fill="x",
            padx=12,
            pady=3
        )

        navigation_buttons[name] = button

    # ================= LOGOUT =================

    def logout():

        nonlocal session_active
        nonlocal logout_requested

        confirmed = messagebox.askyesno(
            "Confirm Logout",
            "Are you sure you want to log out?",
            parent=root
        )

        if not confirmed:
            return

        session_active = False
        logout_requested = True

        cancel_search_job()
        cancel_explore_job()
        close_book_details()

        root.destroy()

    def close_application():

        nonlocal session_active

        confirmed = messagebox.askyesno(
            "Exit MIDAD",
            "Are you sure you want to exit MIDAD?",
            parent=root
        )

        if not confirmed:
            return

        session_active = False

        cancel_search_job()
        cancel_explore_job()
        close_book_details()

        root.destroy()

    tk.Button(
        sidebar,
        text="  Logout",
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
    ).pack(
        side="bottom",
        fill="x",
        padx=12,
        pady=20
    )

    root.protocol(
        "WM_DELETE_WINDOW",
        close_application
    )

    # ================= UNEXPECTED UI ERRORS =================

    def handle_callback_exception(
        exception_type,
        exception_value,
        traceback_object
    ):

        import traceback

        traceback.print_exception(
            exception_type,
            exception_value,
            traceback_object
        )

        if session_active:

            messagebox.showerror(
                "System Error",
                "An unexpected error occurred. "
                "Please try again.",
                parent=root
            )

    root.report_callback_exception = (
        handle_callback_exception
    )

    # ================= INITIAL PAGE =================

    navigate_page("Dashboard")

    root.mainloop()

    # ================= END SESSION =================

    session_active = False

    if logout_requested:

        from gui.login_window import open_login_window

        open_login_window()


# ================= APPLICATION ENTRY POINT =================

if __name__ == "__main__":

    from gui.login_window import open_login_window

    open_login_window()
    