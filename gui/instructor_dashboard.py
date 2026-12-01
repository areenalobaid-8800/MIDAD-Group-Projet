from tkinter import messagebox
from gui.student_dashboard import open_student_dashboard


def open_instructor_dashboard(user):

    if user.get("Role") != "Instructor":
        messagebox.showerror(
            "Access Denied",
            "Only instructors can access this dashboard."
        )
        return

    open_student_dashboard(user)