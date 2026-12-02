import os
import socket
from datetime import date, timedelta, datetime
import  pandas as pd
import db
import kitchen_db

SESSION_FILE = "current_session_user.txt"
_current_user = None
_pending_user = None
_pending_action = None
_pending_sub = None

VOUCHER1 = "ABC10"
VOUCHER2 = "XYZ10"
#-------------------------------------------------------------------------------

def check_internet_connection():
    try:
        socket.create_connection(("8.8.8.8", 53), timeout=3)
        action_result = pending_action_handler()
        if action_result is not None:
            return action_result  # مثلاً "SUB_ERROR" یا "SUCCESS" را به فرانت بفرست
        return "CONNECTED"
    except OSError:
        return "NO_CONNECTION"

#-------------------------------------------------------------------------------
#Sign-up & Log-in process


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

#called by FRONTEND
def buy_subscription(voucher):
    global VOUCHER1
    global VOUCHER2
    global _current_user
    global _pending_action
    global _pending_sub
    internet_connection = check_internet_connection()

    if internet_connection == "CONNECTED":
        if (voucher == VOUCHER2) or (voucher == VOUCHER1) :
            db.add_sub(30, _current_user)
            set_current_user()
            download_status = download_local_database()
            if download_status == "SUCCESSFULL_DOWNLOAD":
                return "SUCCESSFULL_BUY"
            else:
                return "INTERNET_ERROR"
        else:
            return "UNSUCCESSFULL_BUY"
    else:
        _pending_sub = 30
        _pending_action = "buy_subscription"
        return "INTERNET_ERROR"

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
            download_status = download_local_database()
            if download_status == "SUCCESSFULL_DOWNLOAD":
                return "SUCCESSFULL_DOWNLOAD"
            else:
                return "INTERNET_ERROR"
        else:
            return "SUB_ERROR"


def pending_action_handler():
    global _pending_action
    global _pending_sub
    action = _pending_action
    _pending_action = None

    match action:
        case "switch_user":
            return switch_user()

        case "download_local_database":
            return download_local_database()

        case "buy_subscription":
            sub = _pending_sub
            _pending_sub = None
            return buy_subscription(sub)
        case "download_recipes":

            return download_recipes()

        case _:
            pass
    if action is None:
        return None

def subscription_check():
    today = date.today()

    with open("current_session_user.txt", "r") as file:
        data = file.read()

    sub = data.split(",")[1].strip()
    sub = datetime.strptime(sub.strip(), "%Y-%m-%d").date()

    return sub >= today

def sync_set():
    last_user = get_last_user() # کاربر قبل لاگین الان
    if last_user is not None:
        items = kitchen_db.get_inventory(last_user)
        db.sync_inventory_to_mysql(last_user, items)
        kitchen_db.delete_local_db(last_user)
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

    if _pending_user is None :
        sub = db.get_sub(_current_user)
        with open(SESSION_FILE, "w") as file:
            file.write(f"{_current_user}, {sub}")
    else:
        sub = db.get_sub(_pending_user)

        with open(SESSION_FILE, "w") as file:
            file.write(f"{_pending_user}, {sub}")
        _current_user = _pending_user
        _pending_user = None


def download_local_database():
    global _pending_action
    global _current_user
    internet_status = check_internet_connection()
    if internet_status == "NO_CONNECTION":
        _pending_action = "download_local_database"
        return "INTERNET_ERROR"
    else:
        datas = kitchen_db.init_db(_current_user)
        kitchen_db.load_local_database(_current_user, datas)
        return "SUCCESSFULL_DOWNLOAD"


#---------------------------------------------------------------------------------
# Manual Kitchen Update


# called by FRONTEND
def manual_delete(ing_id, quantity):
    kitchen_db.add_item(_current_user, ing_id, quantity)

# called by FRONTEND
def manual_add(ing_id, quantity):
    kitchen_db.delete_item(_current_user, ing_id, quantity)

#---------------------------------------------------------------------------------
#preparing for food suggestion

#called by FRONTEND
def download_recipes():
    global _pending_action
    if os.path.exists("recipes.csv"):
        return "ALREADY_EXISTING"
    else:
        internet_status = check_internet_connection()
        if internet_status == "CONNECTIED":
            table_lists = ["recipes", "ing_needed", "ingredients"]
            for table in table_lists:
                rows, cols = db.download_recipe_database(table)
                pd.DataFrame(rows, columns=cols).to_csv(
                    f"{table}.csv", index=False, encoding="utf-8-sig"
                )
            return "SUCCESSFULL_RECIPES_DOWNLOAD"
        else:
            _pending_action = "download_recipes"
            return "INTERNET_ERROR"