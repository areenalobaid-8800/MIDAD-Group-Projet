import tkinter as tk
from tkinter import messagebox
from importlib import import_module

from modules.user_model import authenticate_user


# =========================
# COLORS
# =========================

NAVY = "#142F43"
DARK_NAVY = "#102637"
TEAL = "#258C8C"
LIGHT_TEAL = "#E8F4F3"
BACKGROUND = "#F5F7F9"
WHITE = "#FFFFFF"
TEXT = "#243746"
GRAY = "#84919D"
BORDER = "#E5EAEE"


# =========================
# MAIN WINDOW VARIABLES
# =========================

root = None
selected_role = None

email_entry = None
password_entry = None

show_button = None
sign_in_button = None

show_password = False
login_in_progress = False


# =========================
# VALID ROLES
# =========================

VALID_ROLES = (
    "Student",
    "Instructor",
    "Administrator"
)


# =========================
# DASHBOARD CONFIGURATION
# =========================

DASHBOARDS = {
    "Student": (
        "gui.student_dashboard",
        "open_student_dashboard"
    ),

    "Instructor": (
        "gui.instructor_dashboard",
        "open_instructor_dashboard"
    ),

    "Administrator": (
        "gui.admin_dashboard",
        "open_admin_dashboard"
    )
}


# =========================
# CLEAR WINDOW
# =========================

def clear_window():

    root.unbind("<Return>")

    for widget in root.winfo_children():
        widget.destroy()


# =========================
# ROLE SELECTION PAGE
# =========================

def open_role_selection():

    global selected_role
    global email_entry, password_entry
    global show_button, sign_in_button
    global show_password, login_in_progress

    selected_role = None

    email_entry = None
    password_entry = None

    show_button = None
    sign_in_button = None

    show_password = False
    login_in_progress = False

    clear_window()

    root.title("MIDAD | Welcome")
    root.geometry("1100x700")
    root.minsize(900, 650)
    root.configure(bg=BACKGROUND)

    # Main container

    main_frame = tk.Frame(
        root,
        bg=BACKGROUND
    )

    main_frame.pack(
        fill="both",
        expand=True
    )

    # Left branding section

    left_frame = tk.Frame(
        main_frame,
        bg=NAVY,
        width=400
    )

    left_frame.pack(
        side="left",
        fill="both"
    )

    left_frame.pack_propagate(False)

    tk.Label(
        left_frame,
        text="MIDAD",
        font=("Arial", 38, "bold"),
        fg=WHITE,
        bg=NAVY
    ).pack(pady=(190, 10))

    tk.Label(
        left_frame,
        text="SMART UNIVERSITY LIBRARY",
        font=("Arial", 11, "bold"),
        fg="#B8D5D8",
        bg=NAVY
    ).pack()

    tk.Frame(
        left_frame,
        bg=TEAL,
        height=3,
        width=70
    ).pack(pady=25)

    tk.Label(
        left_frame,
        text="A World of Knowledge\nAwaits You.",
        font=("Arial", 19),
        fg=WHITE,
        bg=NAVY,
        justify="center"
    ).pack()

    # Right section

    right_frame = tk.Frame(
        main_frame,
        bg=BACKGROUND
    )

    right_frame.pack(
        side="right",
        fill="both",
        expand=True
    )

    tk.Label(
        right_frame,
        text="Welcome to MIDAD",
        font=("Arial", 25, "bold"),
        fg=NAVY,
        bg=BACKGROUND
    ).pack(pady=(100, 10))

    tk.Label(
        right_frame,
        text="Please select your account type to continue",
        font=("Arial", 11),
        fg=GRAY,
        bg=BACKGROUND
    ).pack(pady=(0, 35))

    # Role cards

    roles = [
        (
            "ADMIN",
            "Manage the library system",
            "Administrator"
        ),

        (
            "STUDENT",
            "Explore and borrow books",
            "Student"
        ),

        (
            "INSTRUCTOR",
            "Access instructor services",
            "Instructor"
        )
    ]

    for title, description, role in roles:

        card = tk.Frame(
            right_frame,
            bg=WHITE,
            highlightbackground=BORDER,
            highlightthickness=1,
            cursor="hand2"
        )

        card.pack(
            fill="x",
            padx=75,
            pady=9,
            ipady=12
        )

        title_label = tk.Label(
            card,
            text=f"LOGIN AS {title}",
            font=("Arial", 12, "bold"),
            fg=NAVY,
            bg=WHITE,
            cursor="hand2"
        )

        title_label.pack(
            anchor="w",
            padx=20,
            pady=(8, 3)
        )

        description_label = tk.Label(
            card,
            text=description,
            font=("Arial", 10),
            fg=GRAY,
            bg=WHITE,
            cursor="hand2"
        )

        description_label.pack(
            anchor="w",
            padx=20,
            pady=(0, 8)
        )

        card.bind(
            "<Button-1>",
            lambda event, r=role: open_login_page(r)
        )

        title_label.bind(
            "<Button-1>",
            lambda event, r=role: open_login_page(r)
        )

        description_label.bind(
            "<Button-1>",
            lambda event, r=role: open_login_page(r)
        )

        # Hover effects

        def on_enter(event, c=card):

            c.configure(
                highlightbackground=TEAL,
                highlightthickness=2
            )

        def on_leave(event, c=card):

            c.configure(
                highlightbackground=BORDER,
                highlightthickness=1
            )

        card.bind("<Enter>", on_enter)
        card.bind("<Leave>", on_leave)

    # Footer

    tk.Label(
        right_frame,
        text="© MIDAD - Smart University Library",
        font=("Arial", 9),
        fg=GRAY,
        bg=BACKGROUND
    ).pack(
        side="bottom",
        pady=25
    )


# =========================
# LOGIN PAGE
# =========================

def open_login_page(role):

    global selected_role
    global email_entry, password_entry
    global show_button, sign_in_button
    global show_password, login_in_progress

    # Validate selected role

    if role not in VALID_ROLES:

        messagebox.showerror(
            "Invalid Account Type",
            "Please select a valid account type.",
            parent=root
        )

        return

    selected_role = role
    show_password = False
    login_in_progress = False

    clear_window()

    root.title("MIDAD | Login")
    root.geometry("1100x700")
    root.configure(bg=BACKGROUND)

    # Main container

    main_frame = tk.Frame(
        root,
        bg=BACKGROUND
    )

    main_frame.pack(
        fill="both",
        expand=True
    )

    # Branding section

    left_frame = tk.Frame(
        main_frame,
        bg=NAVY,
        width=400
    )

    left_frame.pack(
        side="left",
        fill="both"
    )

    left_frame.pack_propagate(False)

    tk.Label(
        left_frame,
        text="MIDAD",
        font=("Arial", 38, "bold"),
        fg=WHITE,
        bg=NAVY
    ).pack(pady=(190, 10))

    tk.Label(
        left_frame,
        text="SMART UNIVERSITY LIBRARY",
        font=("Arial", 11, "bold"),
        fg="#B8D5D8",
        bg=NAVY
    ).pack()

    tk.Frame(
        left_frame,
        bg=TEAL,
        height=3,
        width=70
    ).pack(pady=25)

    tk.Label(
        left_frame,
        text="Your Library,\nYour Space.",
        font=("Arial", 19),
        fg=WHITE,
        bg=NAVY,
        justify="center"
    ).pack()

    # Right section

    right_frame = tk.Frame(
        main_frame,
        bg=BACKGROUND
    )

    right_frame.pack(
        side="right",
        fill="both",
        expand=True
    )

    tk.Label(
        right_frame,
        text="Welcome Back!",
        font=("Arial", 27, "bold"),
        fg=NAVY,
        bg=BACKGROUND
    ).pack(pady=(125, 8))

    tk.Label(
        right_frame,
        text=f"Sign in to your {selected_role.lower()} account",
        font=("Arial", 11),
        fg=GRAY,
        bg=BACKGROUND
    ).pack(pady=(0, 35))

    # Login form

    form_frame = tk.Frame(
        right_frame,
        bg=BACKGROUND,
        width=380
    )

    form_frame.pack()

    # Email label

    tk.Label(
        form_frame,
        text="Email Address",
        font=("Arial", 10, "bold"),
        fg=TEXT,
        bg=BACKGROUND
    ).pack(
        anchor="w",
        pady=(0, 8)
    )

    # Email entry

    email_entry = tk.Entry(
        form_frame,
        font=("Arial", 12),
        bg=WHITE,
        fg=TEXT,
        relief="flat",
        highlightthickness=1,
        highlightbackground=BORDER,
        highlightcolor=TEAL,
        width=38
    )

    email_entry.pack(
        ipady=12,
        pady=(0, 22)
    )

    # Password label

    tk.Label(
        form_frame,
        text="Password",
        font=("Arial", 10, "bold"),
        fg=TEXT,
        bg=BACKGROUND
    ).pack(
        anchor="w",
        pady=(0, 8)
    )

    # Password container

    password_frame = tk.Frame(
        form_frame,
        bg=WHITE,
        highlightbackground=BORDER,
        highlightthickness=1
    )

    password_frame.pack(
        fill="x",
        pady=(0, 10)
    )

    # Password entry

    password_entry = tk.Entry(
        password_frame,
        font=("Arial", 12),
        bg=WHITE,
        fg=TEXT,
        relief="flat",
        show="*"
    )

    password_entry.pack(
        side="left",
        fill="x",
        expand=True,
        padx=10,
        ipady=10
    )

    # Show / Hide password button

    show_button = tk.Button(
        password_frame,
        text="Show",
        font=("Arial", 9),
        fg=TEAL,
        bg=WHITE,
        activebackground=WHITE,
        relief="flat",
        cursor="hand2",
        command=toggle_password
    )

    show_button.pack(
        side="right",
        padx=10
    )

    # Sign In button

    sign_in_button = tk.Button(
        form_frame,
        text="SIGN IN",
        font=("Arial", 11, "bold"),
        fg=WHITE,
        bg=TEAL,
        activebackground=NAVY,
        activeforeground=WHITE,
        relief="flat",
        cursor="hand2",
        command=login
    )

    sign_in_button.pack(
        fill="x",
        ipady=12,
        pady=(20, 15)
    )

    # Back button

    back_button = tk.Button(
        right_frame,
        text="Back to account selection",
        font=("Arial", 10),
        fg=TEAL,
        bg=BACKGROUND,
        activebackground=BACKGROUND,
        relief="flat",
        cursor="hand2",
        command=open_role_selection
    )

    back_button.pack(pady=10)

    # Footer

    tk.Label(
        right_frame,
        text="© MIDAD - Smart University Library",
        font=("Arial", 9),
        fg=GRAY,
        bg=BACKGROUND
    ).pack(
        side="bottom",
        pady=20
    )

    # Focus on email field

    email_entry.focus_set()

    # Press Enter to login

    root.bind(
        "<Return>",
        lambda event: login()
    )


# =========================
# SHOW / HIDE PASSWORD
# =========================

def toggle_password():

    global show_password

    if password_entry is None or show_button is None:
        return

    show_password = not show_password

    if show_password:

        password_entry.config(show="")

        show_button.config(
            text="Hide"
        )

    else:

        password_entry.config(show="*")

        show_button.config(
            text="Show"
        )


# =========================
# LOAD DASHBOARD
# =========================

def load_dashboard(role):

    if role not in DASHBOARDS:

        raise ValueError(
            "Invalid dashboard role."
        )

    module_name, function_name = DASHBOARDS[role]

    dashboard_module = import_module(
        module_name
    )

    dashboard_function = getattr(
        dashboard_module,
        function_name
    )

    if not callable(dashboard_function):

        raise TypeError(
            "Dashboard function is not callable."
        )

    return dashboard_function


# =========================
# LOGIN FUNCTION
# =========================

def login():

    global login_in_progress
    global root

    # Prevent repeated login attempts

    if login_in_progress:
        return

    # Validate selected role

    if selected_role not in VALID_ROLES:

        messagebox.showerror(
            "Invalid Account Type",
            "Please select a valid account type.",
            parent=root
        )

        open_role_selection()

        return

    # Validate login fields

    if email_entry is None or password_entry is None:
        return

    email = email_entry.get().strip()

    password = password_entry.get()

    # Check empty fields

    if not email or not password.strip():

        messagebox.showwarning(
            "Missing Information",
            "Please enter your email address and password.",
            parent=root
        )

        if not email:
            email_entry.focus_set()

        else:
            password_entry.focus_set()

        return

    # Validate email length

    if len(email) > 100:

        messagebox.showwarning(
            "Invalid Email",
            "Email address is too long.",
            parent=root
        )

        email_entry.focus_set()

        return

    # Validate password length

    if len(password.encode("utf-8")) > 72:

        messagebox.showwarning(
            "Invalid Password",
            "Password is too long.",
            parent=root
        )

        password_entry.focus_set()

        return

    # Disable repeated login attempts

    login_in_progress = True

    login_root = root
    login_button = sign_in_button

    if login_button is not None:

        login_button.config(
            state="disabled",
            text="SIGNING IN..."
        )

    login_root.update_idletasks()

    try:

        # Authenticate user

        user = authenticate_user(
            email,
            password
        )

        # Invalid credentials

        if user is None:

            messagebox.showerror(
                "Login Failed",
                "Unable to sign in. Please check your "
                "credentials and try again.",
                parent=login_root
            )

            password_entry.delete(0, tk.END)

            password_entry.focus_set()

            return

        # Validate returned user information

        required_fields = (
            "User_ID",
            "Name",
            "Email",
            "Role"
        )

        if not isinstance(user, dict) or not all(
            field in user for field in required_fields
        ):

            messagebox.showerror(
                "Login Error",
                "Invalid account information.",
                parent=login_root
            )

            return

        # Validate database role

        if user["Role"] not in VALID_ROLES:

            messagebox.showerror(
                "Access Denied",
                "Your account has an invalid role.",
                parent=login_root
            )

            return

        # Verify selected role against database role

        if user["Role"] != selected_role:

            messagebox.showerror(
                "Access Denied",
                f"This account is not registered as "
                f"{selected_role}.",
                parent=login_root
            )

            password_entry.delete(0, tk.END)

            password_entry.focus_set()

            return

        # Load the appropriate dashboard

        try:

            dashboard_function = load_dashboard(
                user["Role"]
            )

        except (ImportError, AttributeError, TypeError) as e:

            print("Dashboard loading error:", e)

            messagebox.showerror(
                "Dashboard Unavailable",
                "The requested dashboard is currently "
                "unavailable.",
                parent=login_root
            )

            return

        # Successful login

        messagebox.showinfo(
            "Login Successful",
            f"Welcome, {user['Name']}!",
            parent=login_root
        )

        # Clear password before leaving login page

        password_entry.delete(0, tk.END)

        # Remove Enter key binding

        login_root.unbind("<Return>")

        # Close login window

        login_root.destroy()

        root = None

        # Open the appropriate dashboard

        try:

            dashboard_function(user)

        except Exception as e:

            print("Dashboard opening error:", e)

            # Restore login window if dashboard fails

            if root is None:

                root = tk.Tk()

                root.geometry("1100x700")

                root.minsize(900, 650)

                open_role_selection()

                messagebox.showerror(
                    "Dashboard Error",
                    "Unable to open the dashboard. "
                    "Please try again.",
                    parent=root
                )

                root.mainloop()

    except Exception as e:

        print("Unexpected login error:", e)

        try:

            if login_root.winfo_exists():

                messagebox.showerror(
                    "System Error",
                    "An unexpected error occurred. "
                    "Please try again.",
                    parent=login_root
                )

        except tk.TclError:
            pass

    finally:

        login_in_progress = False

        # Restore Sign In button if login window still exists

        try:

            if (
                login_button is not None
                and login_button.winfo_exists()
            ):

                login_button.config(
                    state="normal",
                    text="SIGN IN"
                )

        except tk.TclError:
            pass


# =========================
# RUN APPLICATION
# =========================

def open_login_window():

    global root

    root = tk.Tk()

    root.title("MIDAD | Welcome")

    root.geometry("1100x700")

    root.minsize(900, 650)

    root.configure(bg=BACKGROUND)

    open_role_selection()

    root.mainloop()


if __name__ == "__main__":

    open_login_window()