import mysql.connector as sql
import os
from dotenv import load_dotenv
import bcrypt

load_dotenv()


def get_connection():
    return sql.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        port=int(os.getenv("DB_PORT", 3306)),
        charset="utf8mb4",
    )

def hash_password(plain_password: str) -> str:
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")

def verify_password(plain_password: str, stored_hash: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        stored_hash.encode("utf-8"),
    )

def add_user(info):
    # فرض: info = (username, password, sub)
    username, plain_password, sub = info
    password_hash = hash_password(plain_password)
    try:
        with get_connection() as mydb:
            with mydb.cursor() as mycursor:
                sql_str = "INSERT INTO users (username, password, sub) VALUES (%s, %s, %s)"
                mycursor.execute(sql_str, (username, password_hash, sub))
                mydb.commit()
    except sql.Error as err:
        raise err

def check_user(info):
    # فرض: info = (username, password)
    username, plain_password = info
    try:
        with get_connection() as mydb:
            with mydb.cursor() as mycursor:
                sql_str = "SELECT password FROM users WHERE username = %s"
                mycursor.execute(sql_str, (username,))
                row = mycursor.fetchone()
                if row is None:
                    return False
                stored_hash = row[0]
                return verify_password(plain_password, stored_hash)
    except sql.Error as err:
        raise err


def sync_inventory_to_mysql(last_user_id, local_items):
    """
    سینک کردن دیتابیس محلی با MySQL به روش ساده و امن (Upsert)
    local_items شامل لیستی از توپل‌هاست: [(ing_id, quantity), ...]
    """
    if not local_items:
        return True
    try:
        with get_connection() as mydb:
            with mydb.cursor() as mycursor:
                # فرض بر این است که جدولی به نام central_inventory با ستون‌های (username, ing_id, quantity) داریم
                sql_str = """
                    INSERT INTO central_inventory (user_id, ing_id, quantity)
                    VALUES (%s, %s, %s)
                    ON DUPLICATE KEY UPDATE quantity = VALUES(quantity)
                """
                # اضافه کردن username به هر رکورد برای تفکیک در سرور مرکزی
                data_to_insert = [(last_user_id, item[0], item[1]) for item in local_items]

                mycursor.executemany(sql_str, data_to_insert)
                mydb.commit()
                return True
    except sql.Error as err:
        print(f"erorr: {err}")
        return False

def get_sub(user):
    try:
        with get_connection() as mydb:
            with mydb.cursor() as mycursor:
                sql_str = "SELECT sub FROM users WHERE username = %s"
                mycursor.execute(sql_str, (user,))
                result = mycursor.fetchone()

                if result is None:
                    return None

                return result[0]

    except sql.Error as err:
        print(f"error: {err}")
        return None

def get_user_central_inventory(user_id):
  """دریافت تمام اقلام یخچال یک کاربر از جدول مرکزی central_inventory در MySQL"""
  try:
    with get_connection() as mydb:
      with mydb.cursor() as mycursor:
        sql_str = (
            "SELECT ing_id, quantity FROM central_inventory WHERE user_id = %s"
        )
        mycursor.execute(sql_str, (user_id,))
        rows = mycursor.fetchall()
        return rows
  except sql.Error as err:
    print(f"{err}")
    return None

def add_sub(days, username):
  try:
    with get_connection() as mydb:
      with mydb.cursor() as mycursor:
        # اگر اشتراک کاربر قبلاً تمام شده باشد، از زمان حال (NOW()) حساب می‌کند؛
        # در غیر این صورت، روزها را به تاریخ انقضای فعلی (sub) اضافه می‌کند.
        sql_str = """
                    UPDATE users
                    SET sub = DATE_ADD(GREATEST(sub, NOW()), INTERVAL %s DAY)
                    WHERE username = %s
                """
        mycursor.execute(sql_str, (days, username))
        mydb.commit()
        return mycursor.rowcount > 0
  except sql.Error as err:
    print(f"{username}: {err}")
    return False

def download_recipe_database(table_name):
  try:
    with get_connection() as mydb:
      with mydb.cursor() as mycursor:
        mycursor.execute(f"SELECT * FROM {table_name}")
        rows = mycursor.fetchall()
        cols = [desc[0] for desc in mycursor.description]
        return rows, cols
  except sql.Error as err:
    print(f"{table_name}: {err}")
    return [], []

def get_user_id(username):
  try:
    with get_connection() as mydb:
      with mydb.cursor() as mycursor:
        sql_str = "SELECT user_id FROM users WHERE username = %s"
        mycursor.execute(sql_str, (username,))
        row = mycursor.fetchone()
        return row[0] if row is not None else None
  except sql.Error as err:
    raise err