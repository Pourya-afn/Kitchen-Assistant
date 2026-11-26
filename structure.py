import os
import socket
from datetime import date, timedelta, datetime

import db
import kitchen_db

SESSION_FILE = "current_session_user.txt"
_current_user = None
_pending_user = None
_pending_action = None

# called by FRONTEND
def sign_up(user, password):
    sub = date.today() + timedelta(days=7) # Free-Trial
    info = (user, password, sub)
    db.add_user(info)

# called by FRONTEND
def login_process(user, password):
    global _pending_user
    global _current_user
    if not check_login_info(user, password):
        return "INVALID_LOGIN"

    if check_last_user(user):
        _current_user = user
        if subscription_check():
            return "SUCCESS"
        else:
            return "SUB_ERROR"
    else:
        _pending_user = user
        return switch_user()

def check_login_info(user, password):
    return db.check_user((user, password))

def check_last_user(user):
    with open("current_session_user.txt", "r") as file:
        data = file.read()
    if not data.strip():
        return False
    last_user = data.split(",")[0].strip()
    return last_user == user

def switch_user():
    global _pending_action
    global _pending_user
    internet_status = check_internet_connection()
    if internet_status == "NO_CONNECTION":
        _pending_action = "switch_user"
        return "INTERNET_ERROR"
    else:
        sync_set()
        if subscription_check():
            return "SUCCESS"
        else:
            return "SUB_ERROR"

def pending_action_handler():
    global _pending_action
    action = _pending_action
    _pending_action = None

    match action:
        case "switch_user":
            return switch_user()

        # case "expired":
        #     print("Subscription expired")
        #
        # case "blocked":
        #     print("User is blocked")

        case _:
            pass
    if action is None:
        return

def subscription_check():
    global _current_user
    today = date.today()

    with open("current_session_user.txt", "r") as file:
        data = file.read()

    sub = data.split(",")[1].strip()
    sub = datetime.strptime(sub.strip(), "%Y-%m-%d").date()

    return sub >= today

def sync_set():
    last_user = get_last_user() # کاربر قبل لاگین الان
    items = None # لیست اقلام داخل لوکال
    if last_user is not None:
        db.sync_inventory_to_mysql(last_user, items)
        #delete last user db here
    set_current_user()

def get_last_user():
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, "r") as f:
            data = f.read().strip()
            return data.split(",")[0].strip() if data else None
    return None


def set_current_user():
    global _current_user
    global _pending_user
    sub = db.get_sub(_pending_user)

    with open(SESSION_FILE, "w") as file:
        file.write(f"{_pending_user}, {sub}")
    _current_user = _pending_user
    _pending_user = None


def check_internet_connection():
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        action_result = pending_action_handler()
        if action_result is not None:
            return action_result  # مثلاً "SUB_ERROR" یا "SUCCESS" را به فرانت بفرست
        return "CONNECTED"
    except OSError:
        return "NO_CONNECTION"

# ۲. اگر کاربر جدیدی است که با کاربر قبلی فرق دارد
# if last_user and last_user != user:
#     # بررسی اتصال به اینترنت برای جلوگیری از دست رفتن داده‌های کاربر قبلی
#     if not check_internet_connection():
#         return False,
#
#     # استخراج داده‌های کاربر قبلی از دیتابیس محلی‌اش
#     old_user_items = kitchen_db.get_inventory(last_user)
#
#     # سینک کردن داده‌های کاربر قبلی به سرور مرکزی (با متد ساده‌ی شما)
#     sync_success = db.sync_inventory_to_mysql(last_user, old_user_items)
#
#     if sync_success:
#         # بعد از سینک موفق، فایل دیتابیس یوزر قبلی را پاک می‌کنیم
#         kitchen_db.delete_local_db(last_user)
#     else:
#         return False
#
# # ۳. آماده‌سازی دیتابیس محلی برای کاربرِ جدید (اگر وجود نداشته باشد ساخته می‌شود)
# kitchen_db.init_db(user)
#
# # ۴. آپدیت کردن فایل نشستِ آخرین کاربر
# set_last_user(user)
#
# return True