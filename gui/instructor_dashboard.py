import tkinter as tk
from tkinter import messagebox
from gui.instructor_services import open_instructor_services
from gui.student_dashboard import open_student_dashboard


def open_instructor_dashboard(user):
    if not isinstance(user, dict) or user.get("Role") != "Instructor":
        messagebox.showerror(
            "Access Denied",
            "Only instructors can access this dashboard."
        )
        return

    open_student_dashboard(user)

    default_root = tk._default_root
    if default_root is not None:
        open_instructor_services(default_root, user)