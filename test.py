import tkinter as tk
from tkinter import messagebox
import structure


class FlowTestApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Login & Subscription Flow Test")
        self.root.geometry("350x240")

        self.retry_window: tk.Toplevel | None = None

        tk.Label(root, text="Username:").pack(pady=(15, 2))
        self.username_entry = tk.Entry(root)
        self.username_entry.pack()

        tk.Label(root, text="Password:").pack(pady=(8, 2))
        self.password_entry = tk.Entry(root, show="*")
        self.password_entry.pack()

        self.login_btn = tk.Button(
            root,
            text="Login",
            command=self.on_login_click,
        )
        self.login_btn.pack(pady=14)

        self.status_label = tk.Label(root, text="Ready", fg="blue", wraplength=310)
        self.status_label.pack(pady=(4, 0))

    def on_login_click(self) -> None:
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        status = backend_flow.login_process(username, password)
        self.handle_status(status)

    def open_retry_panel(self) -> None:
        if self.retry_window is not None and self.retry_window.winfo_exists():
            self.retry_window.lift()
            return

        self.retry_window = tk.Toplevel(self.root)
        self.retry_window.title("Internet Error - Retry")
        self.retry_window.geometry("280x140")
        self.retry_window.transient(self.root)
        self.retry_window.grab_set()

        tk.Label(
            self.retry_window,
            text="No internet connection.\nClick Retry to continue pending action.",
            wraplength=250,
        ).pack(pady=(16, 12))

        retry_btn = tk.Button(
            self.retry_window,
            text="Retry",
            command=self.on_retry_click,
        )
        retry_btn.pack()

    def close_retry_panel(self) -> None:
        if self.retry_window is not None and self.retry_window.winfo_exists():
            self.retry_window.grab_release()
            self.retry_window.destroy()
        self.retry_window = None

    def on_retry_click(self) -> None:
        # مستقیماً چک اینترنت را صدا می‌زند تا pending_action اجرا و نتیجه برگشت داده شود
        result = backend_flow.check_internet_connection()
        self.handle_status(result)

    def open_subscription_panel(self) -> None:
        messagebox.showwarning(
            "Subscription Expired",
            "Your subscription has expired. Redirecting to subscription panel...",
        )

    def handle_status(self, status: str | None) -> None:
        if status == "INVALID_LOGIN":
            self.status_label.config(text="Invalid username or password.", fg="red")

        elif status == "INTERNET_ERROR" or status == "NO_CONNECTION":
            self.status_label.config(
                text="Internet error! Waiting for Retry...",
                fg="dark orange",
            )
            self.open_retry_panel()

        elif status == "SUB_ERROR":
            self.close_retry_panel()
            self.status_label.config(text="Subscription expired or invalid.", fg="red")
            self.open_subscription_panel()

        elif status == "SUCCESS":
            self.close_retry_panel()
            current = getattr(backend_flow, "_current_user", None)
            self.status_label.config(
                text=f"SUCCESS! Current user: {current}",
                fg="green",
            )
            messagebox.showinfo("Success", f"Login completed for user: {current}")

        elif status == "CONNECTED":
            # اگر اینترنت وصل شد ولی هیچ pending_action فعالی نبود
            self.close_retry_panel()
            self.status_label.config(text="Internet connected.", fg="green")

        else:
            self.status_label.config(text=f"Status: {status}", fg="gray")


if __name__ == "__main__":
    root = tk.Tk()
    app = FlowTestApp(root)
    root.mainloop()