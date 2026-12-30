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
_pending_password = None
_pending_voucher = None

VOUCHER1 = "ABC10"
VOUCHER2 = "XYZ10"
#-------------------------------------------------------------------------------

def check_internet_connection():
    print("in check_internet_connection")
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
        global _current_user
        global _pending_action
        global _pending_user
        global _pending_password
        print("in sign up")

        status = check_internet_connection()
        if status == "CONNECTED":
            sub = date.today() + timedelta(days=1)  # Free-Trial
            info = (user, password, sub)
            db.add_user(info)
            _current_user = user
            _pending_password = None #کاربرد موقعیه که نت یبار قطع بود
            _pending_user = None
            sync_set()
            kitchen_db.init_db(_current_user)
            return "SUCCESS_SIGN_UP"
        else:
            _pending_password = password
            _pending_user = user
            _pending_action = "sign_up"
            return "INTERNET_ERROR"

# called by FRONTEND
def login_process(user, password):
    global _pending_user
    global _current_user
    print("in login_process")
    if not check_login_info(user, password):
        return "INVALID_LOGIN"

    if check_last_user(user):
        _current_user = user
        if check_subscription():
            return "SUCCESS"
        else:
            return "SUB_ERROR"
    else:
        _pending_user = user
        return switch_user()

#called by FRONTEND
def buy_subscription(voucher):
    global VOUCHER1, VOUCHER2, _current_user, _pending_action, _pending_voucher
    print("in buy subscription")

    internet_connection = check_internet_connection()
    if internet_connection != "CONNECTED":
        _pending_voucher = voucher
        _pending_action = "buy_subscription"
        return "INTERNET_ERROR"

    if voucher not in (VOUCHER1, VOUCHER2):
        return "UNSUCCESSFULL_BUY"

    db.add_sub(30, _current_user)
    set_current_user()

    db_path = kitchen_db.get_db_path(_current_user)
    if os.path.exists(db_path):
        # کاربر همین کاربر فعلی بوده و دیتابیس محلی از قبل وجود دارد؛ دوباره بازنویسی نمی‌شود
        return "SUCCESSFULL_BUY"

    download_status = download_local_database()
    if download_status == "SUCCESSFULL_DOWNLOAD":
        return "SUCCESSFULL_BUY"
    return "INTERNET_ERROR"

def check_login_info(user, password):
    print("in check_login_info")
    return db.check_user((user, password))

def check_last_user(user):
    print("in_check_last_user")
    if not os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, "w", encoding="utf-8"):
            pass
        return False

    with open(SESSION_FILE, "r", encoding="utf-8") as file:
        data = file.read().strip()

    if not data:
        return False

    last_user = data.split(",")[0].strip()
    return last_user == user

def switch_user():
    global _pending_action
    global _pending_user
    print("in switch_user")
    internet_status = check_internet_connection()
    if internet_status == "NO_CONNECTION":
        _pending_action = "switch_user"
        return "INTERNET_ERROR"
    else:
        sync_set()
        if check_subscription():
            download_status = download_local_database()
            if download_status == "SUCCESSFULL_DOWNLOAD":
                return "SUCCESSFULL_DOWNLOAD"
            else:
                return "INTERNET_ERROR"
        else:
            return "SUB_ERROR"

def pending_action_handler():
    global _pending_action
    global _pending_voucher
    action = _pending_action
    _pending_action = None
    print("in pending_action_handler")

    match action:
        case "switch_user":
            return switch_user()

        case "download_local_database":
            return download_local_database()

        case "buy_subscription":
            voucher = _pending_voucher
            _pending_voucher = None
            return buy_subscription(voucher)

        case "download_recipes":
            return download_recipes()

        case "sign_up":
            return sign_up(_pending_user, _pending_password)

        case _:
            pass
    if action is None:
        return None

def check_subscription():
    print("in check_subscription")
    today = date.today()

    with open(SESSION_FILE, "r", encoding="utf-8") as file:
        data = file.read().strip()

    sub_raw = data.split(",")[1].strip()

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            sub = datetime.strptime(sub_raw, fmt).date()
            break
        except ValueError:
            continue
    else:
        sub = datetime.fromisoformat(sub_raw).date()

    return sub >= today

def sync_set():
    print("in sync_set")
    last_user = get_last_user() # کاربر قبل لاگین الان
    if last_user is not None:
        last_user_id = db.get_user_id(last_user)
        items = kitchen_db.get_inventory(last_user)
        db.sync_inventory_to_mysql(last_user_id, items)
        kitchen_db.delete_local_db(last_user)
    set_current_user()

def get_last_user():
    print("in get_last_user")
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, "r", encoding="utf-8") as f:
            data = f.read().strip()
            return data.split(",")[0].strip() if data else None
    else: # اگر فایل وجود نداشت فایل جدید میسازه و خالی برمیگردونه
        with open(SESSION_FILE, "w", encoding="utf-8") as f:
            pass
        return None

def set_current_user():
    global _current_user
    global _pending_user
    print("in set_current_user")
    if _pending_user is None : # در حالت ثبت نام یا خرید اشتراک
        sub = db.get_sub(_current_user)
        with open(SESSION_FILE, "w") as file:
            file.write(f"{_current_user}, {sub}")
    else: # تو لاگین
        sub = db.get_sub(_pending_user)

        with open(SESSION_FILE, "w") as file:
            file.write(f"{_pending_user}, {sub}")
        _current_user = _pending_user
        _pending_user = None

def download_local_database():
    global _pending_action
    global _current_user
    print("in download_local_database")
    internet_status = check_internet_connection()
    if internet_status == "NO_CONNECTION":
        _pending_action = "download_local_database"
        return "INTERNET_ERROR"
    else:
        kitchen_db.init_db(_current_user)
        user_id = db.get_user_id(_current_user)
        datas = db.get_user_central_inventory(user_id)
        kitchen_db.load_local_database(_current_user, datas)
        return "SUCCESSFULL_DOWNLOAD"


#---------------------------------------------------------------------------------
# Manual Kitchen Update

INGREDIENTS_CSV = "ingredients.csv"

def _get_ing_id_by_name(ing_name):
  df = pd.read_csv(INGREDIENTS_CSV, encoding="utf-8-sig")
  # نام ستون‌ها را در صورت نیاز با فایل ingredients.csv هماهنگ کن
  name_col = "ing_name" if "ing_name" in df.columns else "name"
  id_col = "ing_id" if "ing_id" in df.columns else "id"

  matched = df[df[name_col].astype(str).str.strip() == str(ing_name).strip()]
  if matched.empty:
    return None
  return int(matched.iloc[0][id_col])

# called by FRONTEND
def manual_delete(ing_name, quantity):
  print("manual_delete")
  ing_id = _get_ing_id_by_name(ing_name)
  if ing_id is not None:
    kitchen_db.delete_item(_current_user, ing_id, quantity)

# called by FRONTEND
def manual_add(ing_name, quantity):
  print("in manual_add")
  ing_id = _get_ing_id_by_name(ing_name)
  if ing_id is not None:
    kitchen_db.add_item(_current_user, ing_id, quantity)

#---------------------------------------------------------------------------------
#preparing for food suggestion

# called by FRONTEND
def download_recipes():
    print("in download_recipes")
    global _pending_action
    if os.path.exists("recipes.csv"):
        return "ALREADY_EXISTING"
    else:
        internet_status = check_internet_connection()
        if internet_status == "CONNECTED":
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

#---------------------------------------------------------------------------------
#Showing inventory

# called by FRONTEND
def show_inventory():
    items =  kitchen_db.get_inventory(_current_user)
    df_inventory = pd.DataFrame(items, columns=["ing_id", "quantity"])
    df_ingredients = pd.read_csv("ingredients.csv")
    df_merge = pd.merge(df_inventory, df_ingredients, on="ing_id", how="left")
    return df_merge[["name", "quantity", "unit"]].to_dict(orient="records")