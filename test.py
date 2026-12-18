import os
import tkinter as tk
from tkinter import messagebox, ttk
import pandas as pd
import structure


class KitchenAppGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kitchen & Recipe App")
        self.geometry("480x450")
        self.resizable(False, False)

        self.container = tk.Frame(self, padx=20, pady=20)
        self.container.pack(fill="both", expand=True)

        self.previous_screen = "signup"
        self.show_signup()

    def clear_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def _load_ingredient_names(self):
        csv_path = "ingredients.csv"
        if not os.path.exists(csv_path):
            return []
        try:
            df = pd.read_csv(csv_path, encoding="utf-8-sig")
            col = "name" if "name" in df.columns else ("ing_name" if "ing_name" in df.columns else None)
            if not col:
                return []
            names = df[col].dropna().astype(str).str.strip().unique().tolist()
            return sorted(names)
        except Exception:
            return []

    # =========================================================
    # مسیردهی خودکار بعد از تکمیل اکشن در پنل Retry
    # =========================================================
    def route_after_retry(self, result):
        if result in ("SUCCESS_SIGN_UP", "SUCCESS", "SUCCESSFULL_DOWNLOAD"):
            messagebox.showinfo("موفق", f"عملیات با موفقیت انجام شد ({result}).")
            self.show_csv_check_screen()
            return True

        if result == "SUCCESSFULL_BUY":
            messagebox.showinfo("موفق", "خرید اشتراک با موفقیت انجام شد.")
            self.show_main_menu()
            return True

        if result == "SUB_ERROR":
            messagebox.showwarning("اشتراک", "اشتراک شما فعال نیست. لطفاً اشتراک تهیه کنید.")
            self.show_buy_subscription(return_to="main")
            return True

        if result in ("SUCCESSFULL_RECIPES_DOWNLOAD", "ALREADY_EXISTING"):
            messagebox.showinfo("آماده", "فایل‌های CSV آماده هستند.")
            if structure._current_user:
                self.show_main_menu()
            else:
                self.show_login()
            return True

        if result == "CONNECTED":
            messagebox.showinfo("اتصال برقرار شد", "اینترنت متصل است و کار معلق خاصی وجود ندارد.")
            if structure._current_user:
                self.show_main_menu()
            elif self.previous_screen == "login":
                self.show_login()
            else:
                self.show_signup()
            return True

        messagebox.showerror("تلاش ناموفق", f"نتیجه: {result}\nاتصال یا عملیات هنوز کامل نشده است.")
        return False

    # =========================================================
    # 1. صفحه Sign Up
    # =========================================================
    def show_signup(self):
        self.clear_container()
        self.previous_screen = "signup"

        tk.Label(self.container, text="ثبت‌نام (Sign Up)", font=("Arial", 16, "bold")).pack(pady=(0, 15))

        tk.Label(self.container, text="نام کاربری:").pack(anchor="w")
        user_entry = tk.Entry(self.container, width=35)
        user_entry.pack(pady=(0, 10))

        tk.Label(self.container, text="رمز عبور:").pack(anchor="w")
        pass_entry = tk.Entry(self.container, width=35, show="*")
        pass_entry.pack(pady=(0, 15))

        status_label = tk.Label(self.container, text="", fg="red")
        status_label.pack(pady=(0, 10))

        def on_signup():
            user = user_entry.get().strip()
            password = pass_entry.get().strip()
            if not user or not password:
                status_label.config(text="نام کاربری و رمز عبور را وارد کنید.", fg="red")
                return
            try:
                res = structure.sign_up(user, password)
                if res == "SUCCESS_SIGN_UP":
                    messagebox.showinfo("ثبت‌نام موفق", "ثبت‌نام انجام شد (اشتراک آزمایشی فعال شد).")
                    self.show_csv_check_screen()
                elif res in ("INTERNET_ERROR", "INTERNET ERROR"):
                    status_label.config(text="عدم اتصال به اینترنت؛ درخواست در صف انتظار قرار گرفت.", fg="orange")
                    self.show_retry(return_to="signup")
                else:
                    status_label.config(text=f"وضعیت: {res}", fg="red")
            except Exception as e:
                status_label.config(text=f"خطا در ثبت‌نام: {e}", fg="red")

        tk.Button(self.container, text="ثبت‌نام", width=25, command=on_signup).pack(pady=5)
        tk.Button(self.container, text="Already have an account (Login)", width=25, command=self.show_login).pack(pady=5)
        tk.Button(self.container, text="صفحه Retry", width=25, command=lambda: self.show_retry("signup")).pack(pady=5)

    # =========================================================
    # 2. صفحه Login
    # =========================================================
    def show_login(self):
        self.clear_container()
        self.previous_screen = "login"

        tk.Label(self.container, text="ورود (Login)", font=("Arial", 16, "bold")).pack(pady=(0, 15))

        tk.Label(self.container, text="نام کاربری:").pack(anchor="w")
        user_entry = tk.Entry(self.container, width=35)
        user_entry.pack(pady=(0, 10))

        tk.Label(self.container, text="رمز عبور:").pack(anchor="w")
        pass_entry = tk.Entry(self.container, width=35, show="*")
        pass_entry.pack(pady=(0, 15))

        status_label = tk.Label(self.container, text="", fg="red")
        status_label.pack(pady=(0, 10))

        def on_login():
            user = user_entry.get().strip()
            password = pass_entry.get().strip()
            if not user or not password:
                status_label.config(text="نام کاربری و رمز عبور را وارد کنید.", fg="red")
                return

            status = structure.login_process(user, password)
            if status in ("SUCCESS", "SUCCESSFULL_DOWNLOAD"):
                self.show_csv_check_screen()
            elif status == "SUB_ERROR":
                status_label.config(text="اشتراک شما فعال نیست.", fg="red")
                self.show_buy_subscription(return_to="login")
            elif status in ("INTERNET_ERROR", "INTERNET ERROR"):
                status_label.config(text="خطای اتصال به اینترنت.", fg="red")
                self.show_retry(return_to="login")
            elif status == "INVALID_LOGIN":
                status_label.config(text="نام کاربری یا رمز عبور اشتباه است.", fg="red")
            else:
                status_label.config(text=f"نتیجه ورود: {status}", fg="red")

        tk.Button(self.container, text="ورود", width=25, command=on_login).pack(pady=5)
        tk.Button(self.container, text="بازگشت به Sign Up", width=25, command=self.show_signup).pack(pady=5)
        tk.Button(self.container, text="خرید اشتراک", width=25, command=lambda: self.show_buy_subscription("login")).pack(pady=5)
        tk.Button(self.container, text="صفحه Retry", width=25, command=lambda: self.show_retry("login")).pack(pady=5)

    # =========================================================
    # 2.5 پنجره بررسی وجود فایل‌های CSV قبل از ورود به پنل اصلی
    # =========================================================
    def show_csv_check_screen(self):
        self.clear_container()
        self.previous_screen = "csv_check"

        tk.Label(self.container, text="بررسی وجود فایل‌های csv", font=("Arial", 15, "bold")).pack(pady=(10, 15))
        tk.Label(
            self.container,
            text="برای جست‌وجوی مواد اولیه و نمایش موجودی، ابتدا وجود فایل‌های CSV بررسی می‌شود.",
            wraplength=380,
            fg="gray",
        ).pack(pady=(0, 20))

        result_label = tk.Label(self.container, text="", fg="blue", wraplength=380)
        result_label.pack(pady=(0, 15))

        def on_check_csv():
            res = structure.download_recipes()
            if res in ("ALREADY_EXISTING", "SUCCESSFULL_RECIPES_DOWNLOAD"):
                result_label.config(text=f"وضعیت: {res}", fg="green")
                self.show_main_menu()
            elif res in ("INTERNET_ERROR", "INTERNET ERROR"):
                result_label.config(text="عدم اتصال به اینترنت برای دریافت فایل‌های CSV.", fg="red")
                self.show_retry(return_to="csv_check")
            else:
                result_label.config(text=f"نتیجه بررسی: {res}", fg="red")

        tk.Button(self.container, text="بررسی", width=25, command=on_check_csv).pack(pady=5)
        tk.Button(self.container, text="خروج به صفحه Login", width=25, command=self.show_login).pack(pady=(15, 0))

    # =========================================================
    # 3. صفحه اصلی (Main Menu)
    # =========================================================
    def show_main_menu(self):
        self.clear_container()
        self.previous_screen = "main"

        tk.Label(self.container, text="صفحه اصلی", font=("Arial", 16, "bold")).pack(pady=(0, 5))
        tk.Label(self.container, text=f"کاربر فعال: {structure._current_user}", fg="blue").pack(pady=(0, 12))

        tk.Button(self.container, text="نمایش موجودی", width=25, command=self.open_inventory_table).pack(pady=4)
        tk.Button(self.container, text="حذف دستی", width=25, command=self.open_manual_delete_dialog).pack(pady=4)
        tk.Button(self.container, text="اضافه دستی", width=25, command=self.open_manual_add_dialog).pack(pady=4)
        tk.Button(self.container, text="چی بپزم", width=25, command=self.open_what_to_cook_panel).pack(pady=4)
        tk.Button(self.container, text="خرید اشتراک", width=25, command=lambda: self.show_buy_subscription("main")).pack(pady=4)
        tk.Button(self.container, text="صفحه Retry", width=25, command=lambda: self.show_retry("main")).pack(pady=4)
        tk.Button(self.container, text="خروج به صفحه Login", width=25, command=self.show_login).pack(pady=(12, 0))

    def open_inventory_table(self):
        if not structure._current_user:
            messagebox.showwarning("خطا", "ابتدا وارد حساب کاربری شوید.")
            return

        try:
            records = structure.show_inventory()
        except Exception as e:
            messagebox.showerror("خطا در نمایش موجودی", f"امکان خواندن موجودی وجود ندارد:\n{e}")
            return

        win = tk.Toplevel(self)
        win.title("موجودی آشپزخانه")
        win.geometry("460x300")

        tk.Label(win, text=f"موجودی یخچال ({structure._current_user})", font=("Arial", 13, "bold")).pack(pady=(10, 8))

        columns = ("name", "quantity", "unit")
        tree = ttk.Treeview(win, columns=columns, show="headings", height=9)
        tree.heading("name", text="نام ماده اولیه")
        tree.heading("quantity", text="مقدار")
        tree.heading("unit", text="واحد")

        tree.column("name", width=220, anchor="w")
        tree.column("quantity", width=110, anchor="center")
        tree.column("unit", width=90, anchor="center")

        for row in records:
            tree.insert(
                "",
                "end",
                values=(
                    row.get("name", ""),
                    row.get("quantity", ""),
                    row.get("unit", ""),
                ),
            )

        tree.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        tk.Button(win, text="بستن", width=14, command=win.destroy).pack(pady=(0, 10))

    def _open_manual_dialog(self, mode: str):
        if not structure._current_user:
            messagebox.showwarning("خطا", "ابتدا وارد حساب کاربری شوید.")
            return

        all_names = self._load_ingredient_names()

        win = tk.Toplevel(self)
        win.title("حذف دستی" if mode == "delete" else "اضافه دستی")
        win.geometry("360x320")

        tk.Label(win, text="جست‌وجوی نام ماده اولیه:").pack(pady=(12, 2))
        search_entry = tk.Entry(win, width=35)
        search_entry.pack()

        tk.Label(win, text="پیشنهادها (روی گزینه کلیک کنید):").pack(pady=(8, 2))
        suggest_listbox = tk.Listbox(win, width=35, height=6)
        suggest_listbox.pack()

        def update_suggestions(event=None):
            query = search_entry.get().strip().lower()
            suggest_listbox.delete(0, tk.END)
            if not query:
                matches = all_names[:20]
            else:
                matches = [name for name in all_names if query in name.lower()]
            for item in matches:
                suggest_listbox.insert(tk.END, item)

        def on_select_suggestion(event=None):
            selection = suggest_listbox.curselection()
            if selection:
                chosen = suggest_listbox.get(selection[0])
                search_entry.delete(0, tk.END)
                search_entry.insert(0, chosen)

        search_entry.bind("<KeyRelease>", update_suggestions)
        suggest_listbox.bind("<<ListboxSelect>>", on_select_suggestion)
        update_suggestions()

        tk.Label(win, text="مقدار (quantity):").pack(pady=(10, 2))
        qty_entry = tk.Entry(win, width=25)
        qty_entry.pack()

        def submit():
            ing_name = search_entry.get().strip()
            if not ing_name:
                messagebox.showerror("خطای ورودی", "نام ماده اولیه را انتخاب یا وارد کنید.")
                return
            try:
                qty = float(qty_entry.get().strip())
                if mode == "delete":
                    structure.manual_delete(ing_name, qty)
                else:
                    structure.manual_add(ing_name, qty)

                messagebox.showinfo("ثبت شد", f"عملیات برای «{ing_name}» با مقدار {qty} انجام شد.")
                win.destroy()
            except ValueError:
                messagebox.showerror("خطای ورودی", "لطفاً مقدار عددی معتبر وارد کنید.")

        tk.Button(win, text="تایید", width=15, command=submit).pack(pady=12)

    def open_manual_delete_dialog(self):
        self._open_manual_dialog("delete")

    def open_manual_add_dialog(self):
        self._open_manual_dialog("add")

    def open_what_to_cook_panel(self):
        win = tk.Toplevel(self)
        win.title("چی بپزم")
        win.geometry("260x140")
        tk.Label(win, text="soon", font=("Arial", 18, "bold")).pack(expand=True)
        tk.Button(win, text="بستن", command=win.destroy).pack(pady=(0, 12))

    # =========================================================
    # 4. پنل خرید اشتراک
    # =========================================================
    def show_buy_subscription(self, return_to="main"):
        self.clear_container()

        tk.Label(self.container, text="خرید اشتراک", font=("Arial", 16, "bold")).pack(pady=(0, 15))
        tk.Label(self.container, text="کد ووچر را وارد کنید:").pack(anchor="w")

        voucher_entry = tk.Entry(self.container, width=35)
        voucher_entry.pack(pady=(0, 10))

        msg_label = tk.Label(self.container, text="", fg="red")
        msg_label.pack(pady=(0, 10))

        def on_buy():
            voucher = voucher_entry.get().strip()
            res = structure.buy_subscription(voucher)
            if res == "SUCCESSFULL_BUY":
                messagebox.showinfo("اشتراک فعال شد", "خرید اشتراک با موفقیت انجام شد.")
                self.show_main_menu()
            elif res in ("INTERNET_ERROR", "INTERNET ERROR"):
                msg_label.config(text="خطای اینترنت؛ می‌توانید به صفحه Retry بروید.", fg="red")
                self.show_retry(return_to=return_to)
            else:
                msg_label.config(text=f"نتیجه خرید: {res}", fg="red")

        def on_back():
            if return_to == "login":
                self.show_login()
            elif return_to == "signup":
                self.show_signup()
            elif return_to == "csv_check":
                self.show_csv_check_screen()
            else:
                self.show_main_menu()

        tk.Button(self.container, text="ثبت ووچر و خرید", width=25, command=on_buy).pack(pady=5)
        tk.Button(self.container, text="صفحه Retry", width=25, command=lambda: self.show_retry(return_to)).pack(pady=5)
        tk.Button(self.container, text="بازگشت", width=25, command=on_back).pack(pady=5)

    # =========================================================
    # 5. صفحه Retry
    # =========================================================
    def show_retry(self, return_to="signup"):
        self.clear_container()

        tk.Label(self.container, text="صفحه Retry", font=("Arial", 16, "bold")).pack(pady=(0, 10))
        tk.Label(
            self.container,
            text=f"اکشن در انتظار: {structure._pending_action}",
            fg="gray",
        ).pack(pady=(0, 15))

        info_label = tk.Label(self.container, text="", fg="blue", wraplength=380)
        info_label.pack(pady=(0, 10))

        def on_retry():
            result = structure.check_internet_connection()
            info_label.config(text=f"خروجی دریافتی: {result}")
            self.route_after_retry(result)

        def on_back():
            if return_to == "login":
                self.show_login()
            elif return_to == "main":
                self.show_main_menu()
            elif return_to == "csv_check":
                self.show_csv_check_screen()
            else:
                self.show_signup()

        tk.Button(self.container, text="تلاش مجدد (Retry)", width=25, command=on_retry).pack(pady=5)
        tk.Button(self.container, text="بازگشت", width=25, command=on_back).pack(pady=5)


if __name__ == "__main__":
    app = KitchenAppGUI()
    app.mainloop()