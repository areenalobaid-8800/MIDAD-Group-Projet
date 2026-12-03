import tkinter as tk
from tkinter import messagebox, ttk
from modules.book_model import (
    add_to_favorites,
    borrow_book,
    get_all_books,
    get_book_categories,
    get_most_borrowed_books,
    get_random_book_by_category,
    get_student_favorites,
    remove_from_favorites,
)
from modules.test_bank_model import (
    can_access_test_banks,
    can_publish_test_banks,
    get_academic_test_banks,
    open_test_bank_file,
    publish_test_bank,
)


class InstructorServicesWindow:
    def __init__(self, parent, user):
        self.parent = parent
        self.user = user or {}
        self.user_id = self.user.get("User_ID")
        self.role = self.user.get("Role")

        if not self.user_id or self.role != "Instructor":
            messagebox.showerror(
                "Access Denied",
                "Only logged-in instructors can access Instructor Services."
            )
            return

        self.published_ids = set()
        self.current_mystery_book = None

        self.window = tk.Toplevel(parent)
        self.window.title("MIDAD - Instructor Services")
        self.window.geometry("960x580")
        self.window.minsize(820, 480)

        self.bg_main = "#F4F6F9"
        self.bg_card = "#FFFFFF"
        self.primary = "#1E3A5F"
        self.accent = "#2B6CB0"
        self.text_dark = "#1A202C"
        self.text_muted = "#4A5568"

        self.window.configure(bg=self.bg_main)
        self._setup_styles()
        self._build_layout()

    def _setup_styles(self):
        style = ttk.Style(self.window)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TNotebook", background=self.bg_main, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background="#E2E8F0",
            foreground=self.text_dark,
            font=("Segoe UI", 10, "bold"),
            padding=(14, 8)
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", self.primary)],
            foreground=[("selected", "#FFFFFF")]
        )
        style.configure(
            "Primary.TButton",
            background=self.primary,
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            padding=(10, 6)
        )
        style.map("Primary.TButton", background=[("active", self.accent)])
        style.configure(
            "Secondary.TButton",
            background="#E2E8F0",
            foreground=self.text_dark,
            font=("Segoe UI", 10),
            padding=(10, 6)
        )

    def _build_layout(self):
        top_bar = tk.Frame(self.window, bg=self.primary, padx=16, pady=10)
        top_bar.pack(fill=tk.X)

        tk.Label(
            top_bar,
            text="Instructor Additional Services",
            bg=self.primary,
            fg="#FFFFFF",
            font=("Segoe UI", 14, "bold")
        ).pack(side=tk.LEFT)

        tk.Label(
            top_bar,
            text=f"{self.user.get('Name', 'Instructor')} ({self.role})",
            bg=self.primary,
            fg="#E2E8F0",
            font=("Segoe UI", 10)
        ).pack(side=tk.RIGHT)

        notebook = ttk.Notebook(self.window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)

        self.fav_tab = tk.Frame(notebook, bg=self.bg_main, padx=12, pady=12)
        self.rec_tab = tk.Frame(notebook, bg=self.bg_main, padx=12, pady=12)
        self.mystery_tab = tk.Frame(notebook, bg=self.bg_main, padx=12, pady=12)
        self.tb_tab = tk.Frame(notebook, bg=self.bg_main, padx=12, pady=12)

        notebook.add(self.fav_tab, text="My Favorites")
        notebook.add(self.rec_tab, text="You May Also Like")
        notebook.add(self.mystery_tab, text="Mystery Borrow")
        notebook.add(self.tb_tab, text="Test Banks")

        self._build_favorites_tab()
        self._build_recommendations_tab()
        self._build_mystery_tab()
        self._build_test_banks_tab()

    # ---------------- 1. MY FAVORITES ----------------

    def _build_favorites_tab(self):
        add_frame = tk.Frame(self.fav_tab, bg=self.bg_main)
        add_frame.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            add_frame,
            text="Add Book to Favorites:",
            bg=self.bg_main,
            fg=self.text_dark,
            font=("Segoe UI", 10, "bold")
        ).pack(side=tk.LEFT, padx=(0, 8))

        self.all_books = get_all_books()
        self.book_map = {
            f"{b['Book_ID']} - {b['Title']} ({b['Author']})": b["Book_ID"]
            for b in self.all_books
        }

        self.fav_combo = ttk.Combobox(
            add_frame,
            values=list(self.book_map.keys()),
            state="readonly",
            width=52
        )
        self.fav_combo.pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            add_frame,
            text="Add Favorite",
            style="Primary.TButton",
            command=self._handle_add_favorite
        ).pack(side=tk.LEFT)

        self.fav_tree = ttk.Treeview(
            self.fav_tab,
            columns=("id", "title", "author", "category"),
            show="headings",
            height=13
        )
        for col, text, w in [
            ("id", "ID", 60),
            ("title", "Title", 320),
            ("author", "Author", 220),
            ("category", "Category", 200),
        ]:
            self.fav_tree.heading(col, text=text)
            self.fav_tree.column(col, width=w)
        self.fav_tree.pack(fill=tk.BOTH, expand=True)

        bottom = tk.Frame(self.fav_tab, bg=self.bg_main)
        bottom.pack(fill=tk.X, pady=(8, 0))

        ttk.Button(
            bottom,
            text="Remove Selected",
            style="Secondary.TButton",
            command=self._handle_remove_favorite
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            bottom,
            text="Refresh",
            style="Secondary.TButton",
            command=self._refresh_favorites
        ).pack(side=tk.LEFT)

        self._refresh_favorites()

    def _refresh_favorites(self):
        for row in self.fav_tree.get_children():
            self.fav_tree.delete(row)

        favorites = get_student_favorites(self.user_id)
        for book in favorites:
            self.fav_tree.insert(
                "",
                tk.END,
                values=(
                    book.get("Book_ID"),
                    book.get("Title"),
                    book.get("Author"),
                    book.get("Category_Name") or "General",
                )
            )

    def _handle_add_favorite(self):
        selected_label = self.fav_combo.get()
        book_id = self.book_map.get(selected_label)
        if not book_id:
            messagebox.showwarning("Selection Required", "Please choose a book first.")
            return

        status = add_to_favorites(self.user_id, book_id)
        if status == "added":
            messagebox.showinfo("Success", "Book added to your favorites.")
            self._refresh_favorites()
        elif status == "exists":
            messagebox.showinfo("Already Added", "This book is already in your favorites.")
        else:
            messagebox.showerror("Error", "Could not add book to favorites.")

    def _handle_remove_favorite(self):
        selected = self.fav_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Select a favorite book to remove.")
            return

        book_id = self.fav_tree.item(selected[0], "values")[0]
        status = remove_from_favorites(self.user_id, book_id)
        if status == "removed":
            messagebox.showinfo("Removed", "Book removed from favorites.")
            self._refresh_favorites()
        else:
            messagebox.showerror("Error", "Could not remove selected book.")

    # ---------------- 2. YOU MAY ALSO LIKE ----------------

    def _build_recommendations_tab(self):
        top = tk.Frame(self.rec_tab, bg=self.bg_main)
        top.pack(fill=tk.X, pady=(0, 8))

        tk.Label(
            top,
            text="Recommended Based on Most Borrowed Books",
            bg=self.bg_main,
            fg=self.text_dark,
            font=("Segoe UI", 11, "bold")
        ).pack(side=tk.LEFT)

        ttk.Button(
            top,
            text="Refresh Recommendations",
            style="Secondary.TButton",
            command=self._refresh_recommendations
        ).pack(side=tk.RIGHT)

        self.rec_tree = ttk.Treeview(
            self.rec_tab,
            columns=("id", "title", "author", "borrows"),
            show="headings",
            height=14
        )
        for col, text, w in [
            ("id", "ID", 60),
            ("title", "Title", 360),
            ("author", "Author", 240),
            ("borrows", "Borrow Count", 140),
        ]:
            self.rec_tree.heading(col, text=text)
            self.rec_tree.column(col, width=w)
        self.rec_tree.pack(fill=tk.BOTH, expand=True)

        self.rec_empty_lbl = tk.Label(
            self.rec_tab,
            text="",
            bg=self.bg_main,
            fg=self.text_muted,
            font=("Segoe UI", 10, "italic")
        )
        self.rec_empty_lbl.pack(pady=(6, 0))

        self._refresh_recommendations()

    def _refresh_recommendations(self):
        for row in self.rec_tree.get_children():
            self.rec_tree.delete(row)

        books = get_most_borrowed_books()
        if not books:
            self.rec_empty_lbl.config(text="No borrowing records available yet.")
            return

        self.rec_empty_lbl.config(text="")
        for book in books:
            self.rec_tree.insert(
                "",
                tk.END,
                values=(
                    book.get("Book_ID"),
                    book.get("Title"),
                    book.get("Author"),
                    book.get("Borrowing_Count", 0),
                )
            )

    # ---------------- 3. MYSTERY BORROW ----------------

    def _build_mystery_tab(self):
        cat_frame = tk.Frame(self.mystery_tab, bg=self.bg_main)
        cat_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            cat_frame,
            text="Select Category:",
            bg=self.bg_main,
            fg=self.text_dark,
            font=("Segoe UI", 10, "bold")
        ).pack(side=tk.LEFT, padx=(0, 8))

        categories = get_book_categories()
        self.cat_map = {c["Category_Name"]: c["Category_ID"] for c in categories}
        cat_names = list(self.cat_map.keys())

        self.cat_combo = ttk.Combobox(
            cat_frame,
            values=cat_names,
            state="readonly",
            width=35
        )
        if cat_names:
            self.cat_combo.current(0)
        self.cat_combo.pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            cat_frame,
            text="Suggest Random Book",
            style="Primary.TButton",
            command=self._suggest_mystery_book
        ).pack(side=tk.LEFT)

        card = tk.Frame(self.mystery_tab, bg=self.bg_card, bd=1, relief=tk.SOLID, padx=16, pady=16)
        card.pack(fill=tk.BOTH, expand=True)

        self.mystery_info_var = tk.StringVar(
            value="Choose a category and click 'Suggest Random Book' to get an available book."
        )
        tk.Label(
            card,
            textvariable=self.mystery_info_var,
            bg=self.bg_card,
            fg=self.text_dark,
            font=("Segoe UI", 10),
            wraplength=820,
            justify=tk.LEFT
        ).pack(anchor=tk.W)

        actions = tk.Frame(self.mystery_tab, bg=self.bg_main)
        actions.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(
            actions,
            text="Confirm & Borrow",
            style="Primary.TButton",
            command=self._confirm_mystery_borrow
        ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            actions,
            text="Decline & Try Another",
            style="Secondary.TButton",
            command=self._suggest_mystery_book
        ).pack(side=tk.LEFT)

    def _suggest_mystery_book(self):
        cat_id = self.cat_map.get(self.cat_combo.get())
        if not cat_id:
            messagebox.showwarning("Category Required", "Please select a valid category.")
            return

        book = get_random_book_by_category(cat_id)
        if not book:
            self.current_mystery_book = None
            self.mystery_info_var.set("No available books found in this category right now.")
            return

        self.current_mystery_book = book
        self.mystery_info_var.set(
            f"Suggested Book: {book.get('Title')}\n"
            f"Author: {book.get('Author')}\n"
            f"Category: {book.get('Category_Name')}\n"
            f"Available Copies: {book.get('Available_Copies')}\n"
            f"Description: {book.get('Description') or 'No description available.'}"
        )

    def _confirm_mystery_borrow(self):
        if not self.current_mystery_book:
            messagebox.showwarning("No Suggestion", "Please request a book suggestion first.")
            return

        book_id = self.current_mystery_book.get("Book_ID")
        result = borrow_book(self.user_id, book_id)
        if result == "success":
            messagebox.showinfo("Borrowed", "Book borrowed successfully.")
            self.current_mystery_book = None
            self.mystery_info_var.set("Borrowing completed. Request another suggestion anytime.")
        elif result == "already_borrowed":
            messagebox.showwarning("Already Borrowed", "You already have an active borrow for this book.")
        elif result == "unavailable":
            messagebox.showwarning("Unavailable", "This book is no longer available.")
            self._suggest_mystery_book()
        else:
            messagebox.showerror("Error", "Could not complete borrowing.")

    # ---------------- 4. TEST BANKS ----------------

    def _build_test_banks_tab(self):
        if not can_access_test_banks(self.user):
            tk.Label(
                self.tb_tab,
                text="Access Denied: Test Banks are not available for your role.",
                bg=self.bg_main,
                fg="#C53030",
                font=("Segoe UI", 11, "bold")
            ).pack(pady=30)
            return

        self.tb_records = {}
        self.tb_tree = ttk.Treeview(
            self.tb_tab,
            columns=("id", "book", "file_name", "status", "upload_date"),
            show="headings",
            height=13
        )
        for col, text, w in [
            ("id", "ID", 60),
            ("book", "Academic Book", 280),
            ("file_name", "File Name", 240),
            ("status", "Publish Status", 130),
            ("upload_date", "Upload Date", 160),
        ]:
            self.tb_tree.heading(col, text=text)
            self.tb_tree.column(col, width=w)
        self.tb_tree.pack(fill=tk.BOTH, expand=True)

        self.tb_desc_var = tk.StringVar(value="Select a Test Bank row to view details.")
        tk.Label(
            self.tb_tab,
            textvariable=self.tb_desc_var,
            bg=self.bg_main,
            fg=self.text_dark,
            font=("Segoe UI", 9),
            wraplength=880,
            justify=tk.LEFT
        ).pack(anchor=tk.W, pady=(8, 4))

        self.tb_empty_lbl = tk.Label(
            self.tb_tab,
            text="",
            bg=self.bg_main,
            fg=self.text_muted,
            font=("Segoe UI", 10, "italic")
        )
        self.tb_empty_lbl.pack()

        btns = tk.Frame(self.tb_tab, bg=self.bg_main)
        btns.pack(fill=tk.X, pady=(6, 0))

        ttk.Button(
            btns,
            text="Open Test Bank File",
            style="Primary.TButton",
            command=self._handle_open_tb_file
        ).pack(side=tk.LEFT, padx=(0, 8))

        if can_publish_test_banks(self.user):
            ttk.Button(
                btns,
                text="Publish Selected",
                style="Secondary.TButton",
                command=self._handle_publish_tb
            ).pack(side=tk.LEFT, padx=(0, 8))

        ttk.Button(
            btns,
            text="Refresh",
            style="Secondary.TButton",
            command=self._refresh_test_banks
        ).pack(side=tk.LEFT)

        self.tb_tree.bind("<<TreeviewSelect>>", self._on_tb_select)
        self._refresh_test_banks()

    def _on_tb_select(self, _event=None):
        selected = self.tb_tree.selection()
        if not selected:
            return
        rec = self.tb_records.get(selected[0])
        if rec:
            self.tb_desc_var.set(
                f"Description: {rec.get('Description') or 'No description'}  |  "
                f"Path: {rec.get('File_Path') or 'Missing'}"
            )

    def _refresh_test_banks(self):
        for row in self.tb_tree.get_children():
            self.tb_tree.delete(row)
        self.tb_records.clear()

        rows, err = get_academic_test_banks(self.user)
        if err:
            self.tb_empty_lbl.config(text=err, fg="#C53030")
            messagebox.showerror("Test Banks", err)
            return

        if not rows:
            self.tb_empty_lbl.config(
                text="No academic Test Banks found in the database.",
                fg=self.text_muted
            )
            return

        self.tb_empty_lbl.config(text="")
        for rec in rows:
            tb_id = rec.get("Test_Bank_ID")
            status = "Published" if rec.get("Is_Published") else "Unpublished"
            iid = self.tb_tree.insert(
                "",
                tk.END,
                values=(
                    tb_id,
                    rec.get("Book_Title"),
                    rec.get("File_Name"),
                    status,
                    str(rec.get("Upload_Date") or ""),
                )
            )
            self.tb_records[iid] = rec

    def _handle_open_tb_file(self):
        selected = self.tb_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select a Test Bank first.")
            return
        rec = self.tb_records.get(selected[0])
        ok, msg = open_test_bank_file(self.user, rec.get("File_Path"))
        if ok:
            messagebox.showinfo("File Opened", msg)
        else:
            messagebox.showwarning("File Unavailable", msg)

    def _handle_publish_tb(self):
        selected = self.tb_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select a Test Bank to publish.")
            return
        rec = self.tb_records.get(selected[0])
        tb_id = rec.get("Test_Bank_ID")
        ok, msg = publish_test_bank(self.user, tb_id)
        if ok:
            self._refresh_test_banks()
            messagebox.showinfo("Published", msg)
        else:
            messagebox.showerror("Publish Denied", msg)

def open_instructor_services(parent, user):
    """Helper entry point for connecting to Instructor Dashboard."""
    return InstructorServicesWindow(parent, user)